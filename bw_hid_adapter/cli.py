from __future__ import annotations

import argparse
import csv
import json
import socket
import socketserver
import sys
import time
import threading
from typing import Any

from . import __version__
from .device import DeviceError, HidAdapter, enumerate_devices
from .protocol import MODE_COMMANDS, SETTING_COMMANDS, SettingsFrame, TelemetryFrame, command_frame


def _device_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--device-index", type=int, default=0)
    parser.add_argument("--any-atorch", action="store_true")


def _open(args: argparse.Namespace, auto_poll: bool = True) -> HidAdapter:
    adapter = HidAdapter(args.device_index, args.any_atorch, auto_poll=auto_poll)
    info = adapter.open(retries=3)
    print(f"connected: {info.vid_pid} {info.product} serial={info.serial}", file=sys.stderr)
    return adapter


def _telemetry_line(frame: TelemetryFrame) -> str:
    return (
        f"{frame.timestamp} | V={frame.voltage_v:8.3f} I={frame.current_a:8.3f} "
        f"P={frame.power_w:8.3f} R={frame.resistance_ohm:9.3f} "
        f"E={frame.energy_wh:8.3f} C={frame.capacity_mah:8.3f} "
        f"CPU={frame.cpu_c:6.2f} NTC={frame.ntc_c:6.2f} "
        f"MOS={frame.mos_c:6.2f} FAN={frame.fan_speed_pct:6.1f}%"
    
    )


def cmd_list(args: argparse.Namespace) -> int:
    devices = enumerate_devices(args.any_atorch)
    if not devices:
        print("no matching HID device")
        return 1
    for i, info in enumerate(devices):
        print(f"[{i}] {info.vid_pid} {info.product} serial={info.serial} usage={info.usage_page:04X}:{info.usage:04X}")
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.start()
    print("start command sent")
    return 0


def cmd_stop(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.stop()
    print("stop command sent")
    return 0


def cmd_mode(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.set_mode(args.mode)
    print(f"mode set to {args.mode} (command=0x{MODE_COMMANDS[args.mode]:02X})")
    return 0


def cmd_setpoint(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.set_setpoint(args.value)
    print(f"setpoint set to {args.value:g} (command=0x21, address=1)")
    return 0


def cmd_exit_mode(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.exit_mode()
    print("exit mode command sent (0x45)")
    return 0


def cmd_set(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.set_parameter(args.name, args.value)
    cmd = SETTING_COMMANDS[args.name]
    state = "verified" if cmd in (0x29, 0x2A) else "inferred"
    print(f"set {args.name}={args.value:g} command=0x{cmd:02X} ({state})")
    return 0


def cmd_set_raw(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.set_parameter_raw(args.command, args.value, args.address)
    print(f"raw setting command=0x{args.command:02X} value={args.value:g}")
    return 0


def cmd_poll(args: argparse.Namespace) -> int:
    frame_type = {"live": 0x05, "config": 0x03}[args.kind]
    with _open(args, auto_poll=False) as adapter:
        for _ in range(args.retries + 1):
            adapter.poll(frame_type, args.address)
            frame = adapter.read_frame(args.timeout)
            if frame is not None:
                print(json.dumps(frame.to_dict(), ensure_ascii=False) if args.json else frame.to_dict())
                return 0
            time.sleep(0.2)
    print("no HID response", file=sys.stderr)
    return 1


def cmd_read(args: argparse.Namespace) -> int:
    with _open(args, auto_poll=False) as adapter:
        frame = adapter.read_frame(args.timeout)
    if frame is None:
        print("no HID response", file=sys.stderr)
        return 1
    print(json.dumps(frame.to_dict(), ensure_ascii=False))
    return 0


def cmd_command(args: argparse.Namespace) -> int:
    with _open(args, auto_poll=False) as adapter:
        adapter.write(command_frame(args.command, args.address))
    print(f"command sent: 0x{args.command:02X}, address={args.address}")
    return 0


def cmd_settings(args: argparse.Namespace) -> int:
    with _open(args, auto_poll=False) as adapter:
        for _ in range(args.retries + 1):
            adapter.poll(0x03, args.address)
            frame = adapter.read_frame(args.timeout)
            if isinstance(frame, SettingsFrame):
                if args.json:
                    print(json.dumps(frame.to_dict(), ensure_ascii=False))
                else:
                    print(f"active_setpoint={frame.active_setpoint:g} values={' '.join(f'{v:g}' for v in frame.values)}")
                return 0
            time.sleep(0.2)
    print("no config response", file=sys.stderr)
    return 1


def cmd_raw(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        adapter.write_hex(args.hex)
    print("raw frame sent")
    return 0


def cmd_monitor(args: argparse.Namespace) -> int:
    with _open(args) as adapter:
        count = 0
        while args.count == 0 or count < args.count:
            frame = adapter.read_frame(args.timeout)
            if isinstance(frame, TelemetryFrame):
                print(json.dumps(frame.to_dict(), ensure_ascii=False) if args.json else _telemetry_line(frame), flush=True)
                count += 1
            elif args.settings and isinstance(frame, SettingsFrame):
                if args.json:
                    print(json.dumps(frame.to_dict(), ensure_ascii=False), flush=True)
                else:
                    values = " ".join(f"{i}={v:g}" for i, v in enumerate(frame.values))
                    print(f"{frame.timestamp} | SETTINGS {values}", flush=True)
    return 0

def cmd_csv(args: argparse.Namespace) -> int:
    fields = ["timestamp", "voltage_v", "current_a", "power_w", "resistance_ohm",
              "energy_wh", "capacity_mah", "cpu_c", "ntc_c", "mos_c", "fan_speed_pct", "flags"]
    out = open(args.output, "w", newline="", encoding="utf-8") if args.output else sys.stdout
    writer = csv.DictWriter(out, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    try:
        with _open(args) as adapter:
            count = 0
            while args.count == 0 or count < args.count:
                frame = adapter.read_frame(args.timeout)
                if isinstance(frame, TelemetryFrame):
                    writer.writerow(frame.to_dict())
                    out.flush()
                    count += 1
    finally:
        if args.output:
            out.close()
    return 0


class JsonServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, address, include_settings=False):
        self.clients = set()
        self.lock = threading.Lock()
        self.last_payload = None
        self.include_settings = include_settings
        super().__init__(address, JsonHandler)

    def broadcast(self, payload: dict[str, Any]) -> None:
        line = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        self.last_payload = line
        with self.lock:
            dead = []
            for client in self.clients:
                try:
                    client.sendall(line)
                except OSError:
                    dead.append(client)
            for client in dead:
                self.clients.discard(client)
                try:
                    client.close()
                except OSError:
                    pass


class JsonHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        server: JsonServer = self.server
        sock = self.request
        sock.settimeout(1.0)
        with server.lock:
            server.clients.add(sock)
            if server.last_payload:
                try:
                    sock.sendall(server.last_payload)
                except OSError:
                    pass
        try:
            while True:
                try:
                    if sock.recv(1) == b"":
                        break
                except OSError:
                    continue
                except socket.timeout:
                    continue
        finally:
            with server.lock:
                server.clients.discard(sock)


def cmd_serve(args: argparse.Namespace) -> int:
    adapter = _open(args)
    server = JsonServer((args.host, args.port), args.settings)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"JSON Lines server listening on {args.host}:{args.port}", file=sys.stderr)
    try:
        while True:
            frame = adapter.read_frame(args.timeout)
            if isinstance(frame, TelemetryFrame) or (args.settings and isinstance(frame, SettingsFrame)):
                server.broadcast(frame.to_dict())
    except KeyboardInterrupt:
        return 0
    finally:
        server.shutdown()
        server.server_close()
        adapter.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bw-hid-adapter")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("list"); _device_args(p); p.set_defaults(func=cmd_list)
    p = sub.add_parser("monitor"); _device_args(p)
    p.add_argument("--count", type=int, default=0)
    p.add_argument("--timeout", type=int, default=2000)
    p.add_argument("--json", action="store_true")
    p.add_argument("--settings", action="store_true")
    p.set_defaults(func=cmd_monitor)
    for name, func in (("start", cmd_start), ("stop", cmd_stop)):
        p = sub.add_parser(name); _device_args(p); p.set_defaults(func=func)
    p = sub.add_parser("mode"); _device_args(p)
    p.add_argument("mode", choices=tuple(MODE_COMMANDS))
    p.set_defaults(func=cmd_mode)
    p = sub.add_parser("setpoint"); _device_args(p)
    p.add_argument("value", type=float)
    p.set_defaults(func=cmd_setpoint)
    p = sub.add_parser("exit-mode"); _device_args(p)
    p.set_defaults(func=cmd_exit_mode)
    p = sub.add_parser("poll"); _device_args(p)
    p.add_argument("kind", choices=("live", "config"))
    p.add_argument("--address", type=lambda x: int(x, 0), default=1)
    p.add_argument("--timeout", type=int, default=1500)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_poll)
    p = sub.add_parser("read"); _device_args(p)
    p.add_argument("--timeout", type=int, default=1500)
    p.set_defaults(func=cmd_read)
    p = sub.add_parser("command"); _device_args(p)
    p.add_argument("command", type=lambda x: int(x, 0))
    p.add_argument("--address", type=lambda x: int(x, 0), default=1)
    p.set_defaults(func=cmd_command)
    p = sub.add_parser("settings"); _device_args(p)
    p.add_argument("--address", type=lambda x: int(x, 0), default=1)
    p.add_argument("--timeout", type=int, default=1500)
    p.add_argument("--retries", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_settings)
    p = sub.add_parser("set"); _device_args(p)
    p.add_argument("name", choices=tuple(SETTING_COMMANDS))
    p.add_argument("value", type=float)
    p.set_defaults(func=cmd_set)
    p = sub.add_parser("set-raw"); _device_args(p)
    p.add_argument("command", type=lambda x: int(x, 0))
    p.add_argument("value", type=float)
    p.add_argument("--address", type=lambda x: int(x, 0), default=0)
    p.set_defaults(func=cmd_set_raw)
    p = sub.add_parser("raw"); _device_args(p)
    p.add_argument("hex"); p.set_defaults(func=cmd_raw)
    p = sub.add_parser("csv"); _device_args(p)
    p.add_argument("--output"); p.add_argument("--count", type=int, default=0)
    p.add_argument("--timeout", type=int, default=2000)
    p.set_defaults(func=cmd_csv)
    p = sub.add_parser("serve"); _device_args(p)
    p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=54321)
    p.add_argument("--timeout", type=int, default=2000); p.add_argument("--settings", action="store_true")
    p.set_defaults(func=cmd_serve)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except (DeviceError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
