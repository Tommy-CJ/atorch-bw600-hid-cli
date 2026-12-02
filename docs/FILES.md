# 文件清单

```text
.
├─ bw_hid_adapter/
│  ├─ __init__.py
│  ├─ __main__.py
│  ├─ protocol.py
│  ├─ device.py
│  └─ cli.py
├─ tests/
│  └─ test_protocol.py
├─ docs/
│  ├─ CLI.md
│  ├─ PROTOCOL.md
│  ├─ API.md
│  ├─ EXAMPLES.md
│  ├─ TROUBLESHOOTING.md
│  ├─ DEVELOPMENT.md
│  ├─ CROSS_CHECK.md
│  └─ FILES.md
├─ .github/workflows/ci.yml
├─ .gitattributes
├─ .gitignore
├─ build.sh
├─ launcher.py
├─ pyproject.toml
├─ requirements.txt
├─ README.md
├─ RELEASE.md
└─ SHA256SUMS.txt
```

## 本地构建产物

```text
dist/BW_HID_Adapter.exe
```

构建产物不进入 Git 仓库，通过 GitHub Release 分发。
