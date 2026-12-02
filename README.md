# ATORCH BW150/BW600 HID CLI

独立 HID 适配器，不依赖原厂上位机，可直接读取遥测、切换工作模式、设置负载参数和启停输出。

## 特性

- 设备发现与自动重连
- 实时遥测：电压、电流、功率、电阻、能量、容量、温度和风扇百分比
- CC、CV、CR、CP 四种工作模式
- 模式设定值写入
- 负载启动、停止和退出模式
- 主动轮询实时数据和配置数据
- JSON Lines、CSV 记录和 TCP JSON 服务
- 原始 64 字节 HID 帧和单字节命令发送
- Python API 与命令行两种使用方式

## 设备

| 项目 | 值 |
|---|---|
| USB VID/PID | `0483:5750` |
| HID Usage Page/Usage | `FF02:0002` |
| OUT 报告 ID | `0x55` |
| IN 报告 ID | `0xAA` |
| 逻辑帧长度 | 64 字节 |

## 下载

Windows 单文件程序：[BW_HID_Adapter.exe](../../releases/download/v1.0.0/BW_HID_Adapter.exe)

发布页：[v1.0.0](../../releases/tag/v1.0.0)

## 安装

```bash
python -m pip install -e .
atorch-bw600 --help
```

构建 Windows 单文件程序：

```bash
python -m pip install -e ".[build]"
./build.sh
```

输出：

```text
dist/BW_HID_Adapter.exe
```

## 快速开始

```bash
# 查看设备
atorch-bw600 list

# 实时显示
atorch-bw600 monitor

# 恒流 1 A
atorch-bw600 mode cc
atorch-bw600 setpoint 1.0
atorch-bw600 start
atorch-bw600 stop
atorch-bw600 exit-mode
```

> 恒压、恒阻、恒功的设定值单位分别为 V、Ω、W。

## 安全

- 首次运行应使用限流电源和低功率设定值。
- 启动负载前先确认模式、设定值和接线。
- `stop` 只关闭负载，`exit-mode` 会退出当前工作模式。
- 不要依据未经确认的命令修改显示、校准或固件相关设置。
- 本项目不包含固件刷写流程。

## 文档

- [CLI 完整说明](docs/CLI.md)
- [HID 协议](docs/PROTOCOL.md)
- [使用示例](docs/EXAMPLES.md)
- [Python API](docs/API.md)
- [故障排查](docs/TROUBLESHOOTING.md)
- [开发与发布](docs/DEVELOPMENT.md)
- [交叉确认](docs/CROSS_CHECK.md)
- [文件清单](docs/FILES.md)

## 项目结构

```text
bw_hid_adapter/       Python 包
docs/                 文档
tests/                协议测试
launcher.py           PyInstaller 入口
pyproject.toml        包元数据与 CLI 入口
build.sh              单文件构建脚本
```

## 验证

```bash
python -m unittest discover -s tests -v
```

GitHub Actions 会在每次推送和拉取请求时运行同一组测试。

## 协议来源

协议来自对公开上位机通信的静态分析、HID 报文测试，以及与公开参考实现的交叉确认。详见 `docs/CROSS_CHECK.md`。
