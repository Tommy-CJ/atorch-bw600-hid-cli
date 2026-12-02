# 故障排查

## 找不到设备

检查：

- USB 线是否支持数据传输。
- 设备管理器是否出现 `0483:5750`。
- 是否被原厂上位机独占。
- 尝试：

```bash
atorch-bw600 list
atorch-bw600 list --any-atorch
```

## 可以枚举但读取超时

优先使用主动轮询：

```bash
atorch-bw600 poll live --retries 3
atorch-bw600 poll config --retries 3
```

空闲设备可能不会主动持续上报。

## 写命令返回长度 65

Windows HIDAPI 将报告 ID 和 64 字节逻辑帧一起写入，返回 65 是正常现象。本项目不要求返回值恰好为 64。

## 原厂软件和本 CLI 同时运行

两者可能争用同一 HID 设备。建议只保留一个程序访问设备。

## 模式已切换但负载未启动

确认顺序：

```bash
atorch-bw600 mode cc
atorch-bw600 setpoint 1.0
atorch-bw600 start
atorch-bw600 poll live --json
```

若 `load_on` 仍为 `false`，检查：

- 设定值是否超出硬件允许范围；
- 外部电源和负载接线；
- 设备是否处于其他模式；
- 原厂软件是否同时连接。

## 设定值回读与预期不同

`settings` 返回的 `active_setpoint` 单位取决于当前模式。其余 `values` 是配置/静态字段，不是实时测量值。

## 显示相关设置

`0x26/0x27/0x28` 与显示/待机配置相关，安全映射尚未完整确认。不要把它们当作负载 setpoint，也不要在未确认前批量写入。

## 固件升级

本 CLI 不提供固件升级。不要用控制命令替代固件恢复流程。硬件版本和固件版本必须匹配。
