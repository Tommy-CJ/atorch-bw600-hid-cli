# 开发与发布

## 环境

- Python 3.9+
- `hid>=1.0.6`
- 可选：PyInstaller 6+

## 安装开发依赖

```bash
python -m pip install -e ".[build]"
```

## 运行测试

```bash
python -m unittest discover -s tests -v
```

测试覆盖：

- 实时遥测解析
- 配置帧解析
- 启停帧
- 设定值帧
- 模式命令

## 构建单文件程序

```bash
./build.sh
```

输出：

```text
dist/BW_HID_Adapter.exe
```

## 发布流程

1. 更新版本号：`bw_hid_adapter/__init__.py` 和 `pyproject.toml`
2. 运行测试
3. 构建 EXE
4. 生成校验值：

```bash
sha256sum dist/BW_HID_Adapter.exe > SHA256SUMS.txt
```

5. 提交并推送
6. 创建版本标签和 Release
7. 上传 Windows EXE 和校验文件

## CI

GitHub Actions 工作流位于：

```text
.github/workflows/ci.yml
```

每次推送和拉取请求会运行协议单元测试。

## 代码结构

| 文件 | 作用 |
|---|---|
| `protocol.py` | 帧构造、解析、协议常量 |
| `device.py` | HIDAPI 访问、轮询、重连 |
| `cli.py` | 命令行解析与输出 |
| `tests/test_protocol.py` | 协议测试 |
