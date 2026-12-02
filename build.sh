#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python}"
"$PYTHON" -m PyInstaller --noconfirm --clean --onefile --name BW_HID_Adapter --collect-all hid launcher.py
