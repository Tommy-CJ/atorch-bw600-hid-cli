from __future__ import annotations

import struct
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Any

VID = 0x0483
PID = 0x5750
REPORT_SIZE = 64
HEADER = bytes((0xAA, 0x05))
WRITE_HEADER = bytes((0x55, 0x05))
TERMINATOR = bytes((0xEE, 0xFF))

CMD_SETPOINT = 0x21
CMD_EXIT_MODE = 0x45
CMD_START_STOP = 0x25
CMD_MODE_CC = 0x47
CMD_MODE_CV = 0x48
CMD_MODE_CR = 0x49
CMD_MODE_CP = 0x4A
CMD_DISCHARGE_STOP_VOLTAGE = 0x29
CMD_CHARGE_STOP_VOLTAGE = 0x2A
CMD_CHARGE_STOP_CURRENT = 0x2B
CMD_OVER_CURRENT = 0x2C
CMD_OVER_POWER = 0x2D
CMD_PROBE_OVER_TEMP = 0x2E
CMD_MOS_OVER_TEMP = 0x2F

SETTING_COMMANDS = {
    "discharge_stop_voltage": CMD_DISCHARGE_STOP_VOLTAGE,
    "charge_stop_voltage": CMD_CHARGE_STOP_VOLTAGE,
    "charge_stop_current": CMD_CHARGE_STOP_CURRENT,
    "over_current": CMD_OVER_CURRENT,
    "over_power": CMD_OVER_POWER,
    "probe_over_temp": CMD_PROBE_OVER_TEMP,
    "mos_over_temp": CMD_MOS_OVER_TEMP,
}
VERIFIED_COMMANDS = {CMD_START_STOP, CMD_DISCHARGE_STOP_VOLTAGE, CMD_CHARGE_STOP_VOLTAGE, CMD_MODE_CC, CMD_MODE_CV, CMD_MODE_CR, CMD_MODE_CP}
MODE_COMMANDS = {"cc": CMD_MODE_CC, "cv": CMD_MODE_CV, "cr": CMD_MODE_CR, "cp": CMD_MODE_CP}


class ProtocolError(ValueError):
    pass


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="milliseconds")


def _u32le(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def _scaled(raw: int, flags: int, bit: int = 0) -> float:
    value = raw / 1000.0
    return -value if bit and flags & bit else value


def _f32be(data: bytes, offset: int) -> float:
    return struct.unpack_from(">f", data, offset)[0]


@dataclass(slots=True)
class TelemetryFrame:
    timestamp: str
    voltage_v: float
    current_a: float
    power_w: float
    resistance_ohm: float
    energy_wh: float
    capacity_mah: float
    cpu_c: float
    ntc_c: float
    mos_c: float
    fan_speed_pct: float
    flags: int
    raw: bytes = field(repr=False)
    kind: str = "telemetry"
    load_on: bool = False

    @property
    def unknown_36_c(self) -> float:
        return self.ntc_c

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["unknown_36_c"] = self.unknown_36_c
        result["raw_hex"] = self.raw.hex(" ")
        result.pop("raw", None)
        return result


@dataclass(slots=True)
class SettingsFrame:
    timestamp: str
    values: list[float]
    raw: bytes = field(repr=False)
    kind: str = "settings"
    active_setpoint: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["raw_hex"] = self.raw.hex(" ")
        result["control_hex"] = self.raw[48:56].hex(" ")
        result.pop("raw", None)
        return result


@dataclass(slots=True)
class RawFrame:
    timestamp: str
    frame_type: int
    raw: bytes = field(repr=False)
    kind: str = "raw"

    def to_dict(self) -> dict[str, Any]:
        return {"timestamp": self.timestamp, "kind": self.kind,
                "frame_type": self.frame_type, "raw_hex": self.raw.hex(" ")}


def parse_frame(data: bytes | bytearray | list[int], timestamp: str | None = None):
    packet = bytes(data)
    if len(packet) != REPORT_SIZE:
        raise ProtocolError(f"expected {REPORT_SIZE} bytes, got {len(packet)}")
    if packet[:2] != HEADER:
        raise ProtocolError(f"invalid header: {packet[:2].hex(' ')}")
    ts = timestamp or _now()
    frame_type = packet[3]
    if frame_type == 0x05:
        if packet[62:64] != TERMINATOR:
            raise ProtocolError("invalid telemetry terminator")
        flags = packet[60]
        return TelemetryFrame(
            timestamp=ts,
            voltage_v=_scaled(_u32le(packet, 8), flags),
            current_a=_scaled(_u32le(packet, 12), flags, 0x01),
            power_w=_scaled(_u32le(packet, 16), flags),
            resistance_ohm=_scaled(_u32le(packet, 20), flags),
            energy_wh=_scaled(_u32le(packet, 24), flags),
            capacity_mah=_scaled(_u32le(packet, 28), flags),
            cpu_c=_scaled(_u32le(packet, 32), flags, 0x40),
            ntc_c=_scaled(_u32le(packet, 36), flags, 0x20),
            mos_c=_scaled(_u32le(packet, 40), flags, 0x10),
            fan_speed_pct=_scaled(_u32le(packet, 44), flags),
            flags=flags,
            raw=packet,
            load_on=_scaled(_u32le(packet, 12), flags, 0x01) > 0.05,
        )
    if frame_type == 0x03:
        if packet[62:64] != TERMINATOR:
            raise ProtocolError("invalid settings terminator")
        values = [_f32be(packet, offset) for offset in range(4, 48, 4)]
        frame = SettingsFrame(timestamp=ts, values=values, raw=packet)
        frame.active_setpoint = values[0]
        return frame
    return RawFrame(timestamp=ts, frame_type=frame_type, raw=packet)


def _blank_write_frame(address: int, command: int) -> bytearray:
    frame = bytearray(REPORT_SIZE)
    frame[0:4] = WRITE_HEADER + bytes((address, command))
    return frame


def start_stop_frame(start: bool, address: int = 1) -> bytes:
    frame = _blank_write_frame(address, CMD_START_STOP)
    frame[4] = 1 if start else 0
    frame[8:10] = TERMINATOR
    return bytes(frame)


def command_frame(command: int, address: int = 1) -> bytes:
    frame = _blank_write_frame(address, command)
    frame[8:10] = TERMINATOR
    return bytes(frame)


def setpoint_frame(value: float, address: int = 1) -> bytes:
    return setting_frame(CMD_SETPOINT, value, address)


def exit_mode_frame(address: int = 1) -> bytes:
    return command_frame(CMD_EXIT_MODE, address)


def mode_frame(mode: str, address: int = 1) -> bytes:
    try:
        command = MODE_COMMANDS[mode.lower()]
    except KeyError as exc:
        raise KeyError(f"unknown mode {mode!r}") from exc
    return command_frame(command, address)


def setting_frame(command: int, value: float, address: int = 0) -> bytes:
    if not 0 <= command <= 0xFF:
        raise ValueError("command must fit in one byte")
    frame = _blank_write_frame(address, command)
    frame[4:8] = struct.pack(">f", float(value))
    frame[8:10] = TERMINATOR
    return bytes(frame)


def setting_frame_by_name(name: str, value: float) -> bytes:
    try:
        command = SETTING_COMMANDS[name]
    except KeyError as exc:
        raise KeyError(f"unknown setting {name!r}") from exc
    return setting_frame(command, value)


def poll_frame(frame_type: int, address: int = 1) -> bytes:
    frame = _blank_write_frame(address, frame_type)
    frame[4:9] = bytes((0x0B, 0x00, 0x8C, 0xEE, 0xFF))
    return bytes(frame)


def parse_hex(text: str) -> bytes:
    cleaned = text.replace("0x", " ").replace(",", " ").replace("-", " ")
    return bytes.fromhex(cleaned)
