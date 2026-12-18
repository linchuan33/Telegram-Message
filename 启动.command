#!/bin/bash
cd "$(dirname "$0")"
if [ ! -d .venv ]; then python3 -m venv .venv; fi
.venv/bin/python -c "import PySide6, telethon, qasync, python_socks" 2>/dev/null || .venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py
