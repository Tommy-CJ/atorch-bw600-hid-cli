# Python API

## 枚举设备

```python
from bw_hid_adapter import enumerate_devices

for info in enumerate_devices():
    print(info.vid_pid, info.product, info.serial)
```

## 打开设备

```python
from bw_hid_adapter import HidAdapter

with HidAdapter() as dev:
    print(dev.info)
```

构造参数：

| 参数 | 说明 |
|---|---|
| `device_index` | 匹配设备索引 |
| `any_atorch` | 是否接受任意 ATORCH HID 设备 |
| `reconnect` | 读失败时是否自动重连 |
| `auto_poll` | `read_frame()` 前是否自动轮询 |

## 读取遥测

```python
from bw_hid_adapter import HidAdapter, TelemetryFrame

with HidAdapter() as dev:
    while True:
        frame = dev.read_frame(timeout_ms=1500)
        if isinstance(frame, TelemetryFrame):
            print(frame.voltage_v, frame.current_a, frame.power_w)
            break
```

`TelemetryFrame` 主要字段：

```text
voltage_v
current_a
power_w
resistance_ohm
energy_wh
capacity_mah
cpu_c
ntc_c
mos_c
fan_speed_pct
flags
load_on
```

## 读取配置

```python
from bw_hid_adapter import HidAdapter, SettingsFrame

with HidAdapter(auto_poll=False) as dev:
    for _ in range(4):
        dev.poll(0x03, address=1)
        frame = dev.read_frame(timeout_ms=1500)
        if isinstance(frame, SettingsFrame):
            print(frame.active_setpoint)
            print(frame.values)
            break
```

## 控制模式

```python
with HidAdapter(auto_poll=False) as dev:
    dev.set_mode("cc")
    dev.set_setpoint(1.0)
    dev.start()
    # ...
    dev.stop()
    dev.exit_mode()
```

| 调用 | 命令 |
|---|---:|
| `set_mode("cc")` | `0x47` |
| `set_mode("cv")` | `0x48` |
| `set_mode("cr")` | `0x49` |
| `set_mode("cp")` | `0x4A` |
| `set_setpoint(value)` | `0x21` |
| `start()` | `0x25` + on |
| `stop()` | `0x25` + off |
| `exit_mode()` | `0x45` |

## 参数页

```python
with HidAdapter(auto_poll=False) as dev:
    dev.set_parameter("discharge_stop_voltage", 3.1)
    dev.set_parameter_raw(0x2C, 25.0, address=0)
```

## 原始帧

```python
from bw_hid_adapter.protocol import parse_hex, setting_frame

with HidAdapter(auto_poll=False) as dev:
    dev.write(setting_frame(0x21, 1.0, address=1))
    dev.write(parse_hex("55 05 01 45 00 00 00 00 EE FF 00 ..."))
```

## 帧对象转字典

```python
frame = dev.read_frame()
print(frame.to_dict())
```

所有帧对象都提供 `to_dict()`，便于 JSON 序列化。
