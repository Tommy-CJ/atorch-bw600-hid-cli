from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

try:
    import hid
except ImportError as exc:
    hid = None
    _HID_ERROR = exc
else:
    _HID_ERROR = None

from .protocol import (
    CMD_EXIT_MODE, PID, REPORT_SIZE, SETTING_COMMANDS, VID, exit_mode_frame, mode_frame, parse_frame, parse_hex,
    poll_frame, setting_frame, setting_frame_by_name, setpoint_frame, start_stop_frame,
)


class DeviceError(RuntimeError):
    pass


@dataclass(slots=True)
class DeviceInfo:
    path: bytes
    vendor_id: int
    product_id: int
    product: str
    manufacturer: str
    serial: str
    usage_page: int
    usage: int
    interface_number: int

    @property
    def vid_pid(self) -> str:
        return f"{self.vendor_id:04X}:{self.product_id:04X}"


def _text(value: Any) -> str:
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else str(value or "")


def enumerate_devices(any_atorch: bool = False) -> list[DeviceInfo]:
    if hid is None:
        raise DeviceError(f"hid package unavailable: {_HID_ERROR}")
    result = []
    for raw in hid.enumerate():
        vid = int(raw.get("vendor_id", 0))
        pid = int(raw.get("product_id", 0))
        product = _text(raw.get("product_string"))
        if not ((vid == VID and pid == PID) or (any_atorch and "ATORCH" in product.upper())):
            continue
        result.append(DeviceInfo(
            path=raw["path"], vendor_id=vid, product_id=pid, product=product,
            manufacturer=_text(raw.get("manufacturer_string")),
            serial=_text(raw.get("serial_number")),
            usage_page=int(raw.get("usage_page", 0)),
            usage=int(raw.get("usage", 0)),
            interface_number=int(raw.get("interface_number", -1)),
        ))
    result.sort(key=lambda x: (x.vendor_id != VID, x.product_id != PID, x.path))
    return result


class HidAdapter:
    def __init__(self, device_index: int = 0, any_atorch: bool = False, reconnect: bool = True, auto_poll: bool = True):
        self.device_index = device_index
        self.any_atorch = any_atorch
        self.reconnect = reconnect
        self.auto_poll = auto_poll
        self._poll_toggle = 0x05
        self._device = None
        self.info: DeviceInfo | None = None

    def __enter__(self):
        self.open()
        return self

    def __exit__(self, *_):
        self.close()

    def open(self, retries: int = 0, retry_delay: float = 0.5) -> DeviceInfo:
        last_error = None
        for attempt in range(max(1, retries + 1)):
            devices = enumerate_devices(self.any_atorch)
            if devices:
                if not 0 <= self.device_index < len(devices):
                    raise DeviceError(f"device index out of range: {self.device_index}")
                info = devices[self.device_index]
                dev = hid.device()
                try:
                    dev.open_path(info.path)
                    dev.set_nonblocking(0)
                except Exception as exc:
                    last_error = exc
                    try:
                        dev.close()
                    except Exception:
                        pass
                else:
                    self._device = dev
                    self.info = info
                    return info
            else:
                last_error = DeviceError("ATORCH BW150/BW600 HID device not found")
            if attempt < retries:
                time.sleep(retry_delay)
        raise DeviceError(str(last_error or "unable to open HID device"))

    def close(self) -> None:
        if self._device is not None:
            try:
                self._device.close()
            finally:
                self._device = None

    def _ensure_open(self) -> None:
        if self._device is None:
            self.open(retries=3 if self.reconnect else 0)

    def read_raw(self, timeout_ms: int = 2000) -> bytes | None:
        self._ensure_open()
        try:
            data = self._device.read(REPORT_SIZE, timeout_ms)
        except Exception as exc:
            self.close()
            if not self.reconnect:
                raise DeviceError(f"read failed: {exc}") from exc
            self.open(retries=3)
            return None
        if not data or len(data) < REPORT_SIZE:
            return None
        return bytes(data[:REPORT_SIZE])

    def read_frame(self, timeout_ms: int = 2000):
        if self.auto_poll:
            try:
                self.poll(self._poll_toggle, address=1)
                self._poll_toggle = 0x03 if self._poll_toggle == 0x05 else 0x05
            except DeviceError:
                pass
        packet = self.read_raw(timeout_ms)
        return parse_frame(packet) if packet else None

    def write(self, frame: bytes) -> int:
        if len(frame) != REPORT_SIZE:
            raise ValueError(f"write frame must be {REPORT_SIZE} bytes")
        self._ensure_open()
        try:
            written = self._device.write([0x55] + list(frame))
        except Exception as exc:
            self.close()
            raise DeviceError(f"write failed: {exc}") from exc
        if written <= 0:
            raise DeviceError(f"HID write failed: {written}")
        return written

    def start(self) -> int:
        return self.write(start_stop_frame(True))

    def stop(self) -> int:
        return self.write(start_stop_frame(False))

    def poll(self, frame_type: int = 0x05, address: int = 1) -> int:
        return self.write(poll_frame(frame_type, address))

    def set_mode(self, mode: str) -> int:
        return self.write(mode_frame(mode))

    def set_setpoint(self, value: float) -> int:
        return self.write(setpoint_frame(value))

    def exit_mode(self) -> int:
        return self.write(exit_mode_frame())

    def set_parameter(self, name: str, value: float) -> int:
        return self.write(setting_frame_by_name(name, value))

    def set_parameter_raw(self, command: int, value: float, address: int = 0) -> int:
        return self.write(setting_frame(command, value, address))

    def write_hex(self, text: str) -> int:
        return self.write(parse_hex(text))

    @property
    def setting_names(self) -> tuple[str, ...]:
        return tuple(SETTING_COMMANDS)
