# CLI 完整说明

命令行入口：

```bash
atorch-bw600
```

构建后的 Windows 程序：

```text
dist/BW_HID_Adapter.exe
```

## 全局选项

```text
--version    显示版本
-h, --help   显示帮助
```

设备相关子命令支持：

```text
--device-index N   选择第 N 个匹配设备，默认 0
--any-atorch       接受任意产品名包含 ATORCH 的 HID 设备
```

## list

枚举匹配设备。

```bash
atorch-bw600 list
atorch-bw600 list --any-atorch
```

输出字段：

- VID/PID
- 产品字符串
- 序列号
- Usage Page/Usage

## monitor

持续读取遥测。

```bash
atorch-bw600 monitor
atorch-bw600 monitor --count 10
atorch-bw600 monitor --json
atorch-bw600 monitor --settings
atorch-bw600 monitor --timeout 2000
```

| 选项 | 说明 |
|---|---|
| `--count N` | 读到 N 条实时遥测后退出，0 表示无限 |
| `--json` | 每行输出一个 JSON 对象 |
| `--settings` | 同时显示配置帧 |
| `--timeout MS` | 单次 HID 读取超时 |

适配器会交替轮询 `0x05` 和 `0x03`。`0x05` 是实时数据，`0x03` 是当前设定值和静态配置值。

## poll

主动发送一次轮询并读取响应。

```bash
atorch-bw600 poll live
atorch-bw600 poll config
atorch-bw600 poll live --json
atorch-bw600 poll config --json
atorch-bw600 poll live --address 1 --timeout 1500 --retries 3
```

| 参数 | 说明 |
|---|---|
| `live` | 发送 `0x05`，读取遥测 |
| `config` | 发送 `0x03`，读取设定值/配置 |
| `--address` | 帧内设备地址，默认 1 |
| `--timeout` | 读取超时毫秒数 |
| `--retries` | 无响应时重试次数 |
| `--json` | JSON 输出 |

## read

不主动发送命令，直接读取一帧。

```bash
atorch-bw600 read
atorch-bw600 read --timeout 1500
```

部分设备在空闲时只回应轮询；如果 `read` 超时，优先使用 `poll` 或 `monitor`。

## settings

主动读取配置帧并输出当前设定值。

```bash
atorch-bw600 settings
atorch-bw600 settings --json
atorch-bw600 settings --address 1 --retries 3
```

JSON 字段：

```json
{
  "kind": "settings",
  "active_setpoint": 1.0,
  "values": [1.0, 1.0, 3.0, 60.0, 3.15, 4.4, 0.05, 30.0, 150.0, 75.0, 120.0],
  "control_hex": "00 01 09 09 00 00 00 3c"
}
```

`active_setpoint` 的物理单位取决于当前模式。

## mode

切换工作模式。

```bash
atorch-bw600 mode cc
atorch-bw600 mode cv
atorch-bw600 mode cr
atorch-bw600 mode cp
```

| 模式 | 命令 | 设定值单位 |
|---|---:|---|
| CC | `0x47` | A |
| CV | `0x48` | V |
| CR | `0x49` | Ω |
| CP | `0x4A` | W |

## setpoint

设置当前模式的设定值。

```bash
atorch-bw600 setpoint 1.0    # CC: 1 A
atorch-bw600 setpoint 5.0    # CV: 5 V
atorch-bw600 setpoint 100    # CR: 100 Ω
atorch-bw600 setpoint 10     # CP: 10 W
```

协议命令为 `0x21`，数据为 float32 BE。

## start / stop

```bash
atorch-bw600 start
atorch-bw600 stop
```

发送 `0x25`：

- `start`：MID 首字节 `01`
- `stop`：MID 首字节 `00`

## exit-mode

退出当前负载模式。

```bash
atorch-bw600 exit-mode
```

发送 `0x45`。建议在完成测试、切换接线或停止使用时执行。

## command

发送无浮点数据的单字节命令。

```bash
atorch-bw600 command 0x45
atorch-bw600 command 0x47 --address 1
```

适合发送模式、退出、启停等命令，不适合需要 `float32` MID 的设定值命令。

## set

用名称设置参数页值。

```bash
atorch-bw600 set discharge_stop_voltage 3.1
atorch-bw600 set charge_stop_voltage 4.4
atorch-bw600 set charge_stop_current 0.05
atorch-bw600 set over_current 30
atorch-bw600 set over_power 150
atorch-bw600 set probe_over_temp 75
atorch-bw600 set mos_over_temp 120
```

当前参数名称：

| 名称 | 命令 |
|---|---:|
| `discharge_stop_voltage` | `0x29` |
| `charge_stop_voltage` | `0x2A` |
| `charge_stop_current` | `0x2B` |
| `over_current` | `0x2C` |
| `over_power` | `0x2D` |
| `probe_over_temp` | `0x2E` |
| `mos_over_temp` | `0x2F` |

## set-raw

发送“命令 + float32 BE”原始参数帧。

```bash
atorch-bw600 set-raw 0x2c 25.0 --address 0
atorch-bw600 set-raw 0x21 1.0 --address 1
```

默认地址为 0。负载模式和设定值通常使用地址 1，参数页命令通常使用地址 0。

> `0x26/0x27/0x28` 与显示和待机相关。不要把它们当作负载 setpoint。

## raw

发送完整的 64 字节逻辑帧。

```bash
atorch-bw600 raw "55 05 01 05 0B 00 8C EE FF 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00"
```

输入必须解析为 64 字节。程序会在 Windows HID 写入时自动增加报告 ID 包装。

## csv

```bash
atorch-bw600 csv --output telemetry.csv
atorch-bw600 csv --output telemetry.csv --count 100
```

CSV 列：

```text
timestamp, voltage_v, current_a, power_w, resistance_ohm,
energy_wh, capacity_mah, cpu_c, ntc_c, mos_c, fan_speed_pct, flags
```

## serve

启动 TCP JSON Lines 服务。

```bash
atorch-bw600 serve
atorch-bw600 serve --host 127.0.0.1 --port 54321
atorch-bw600 serve --settings
```

每个客户端每行接收一个 JSON 对象。新客户端连接后会先收到最近一帧。

## 退出码

| 退出码 | 含义 |
|---:|---|
| 0 | 成功 |
| 1 | 设备未找到、读写失败或无响应 |
| 2 | 参数/命令校验失败 |

## 常见注意事项

- 原厂上位机与适配器同时访问同一设备时，可能出现设备占用或无响应。
- Windows 下 Python `hid` 写入需要报告 ID 包装；本项目已处理。
- 控制命令之间建议间隔至少 300 ms。
- 首次硬件测试应使用限流电源。
