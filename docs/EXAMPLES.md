# 使用示例

## 恒流测试

```bash
atorch-bw600 mode cc
atorch-bw600 setpoint 1.0
atorch-bw600 start
atorch-bw600 monitor --count 5
atorch-bw600 stop
atorch-bw600 exit-mode
```

## 恒压测试

```bash
atorch-bw600 mode cv
atorch-bw600 setpoint 5.0
atorch-bw600 start
atorch-bw600 monitor --count 5
atorch-bw600 stop
```

## 恒阻测试

```bash
atorch-bw600 mode cr
atorch-bw600 setpoint 100
atorch-bw600 start
atorch-bw600 monitor --count 5
atorch-bw600 stop
```

## 恒功测试

```bash
atorch-bw600 mode cp
atorch-bw600 setpoint 10
atorch-bw600 start
atorch-bw600 monitor --count 5
atorch-bw600 stop
```

## 记录 CSV

```bash
atorch-bw600 csv --output telemetry.csv --count 300
```

## TCP JSON 接入

终端 1：

```bash
atorch-bw600 serve --host 127.0.0.1 --port 54321
```

终端 2：

```bash
python - <<'PY'
import json, socket

with socket.create_connection(("127.0.0.1", 54321)) as sock:
    stream = sock.makefile("r", encoding="utf-8")
    for _ in range(5):
        data = json.loads(stream.readline())
        print(data["voltage_v"], data["current_a"], data["power_w"])
PY
```

## 主动查询

```bash
atorch-bw600 poll live --json --retries 3
atorch-bw600 settings --json --retries 3
```

## 安全停机

```bash
atorch-bw600 stop
atorch-bw600 exit-mode
```
