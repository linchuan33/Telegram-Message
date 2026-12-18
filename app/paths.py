"""Installed application data lives outside the program installation directory."""
import os
import sys
from pathlib import Path

APP_NAME = 'TelegramRotator'
VERSION = '1.0.0'

def data_directory():
    override = os.environ.get('ROTATOR_DATA')
    if override:
        return Path(override).expanduser().resolve()
    if getattr(sys, 'frozen', False):
        if sys.platform == 'win32':
            return Path(os.environ.get('LOCALAPPDATA', str(Path.home()/'AppData'/'Local')))/APP_NAME/'data'
        if sys.platform == 'darwin':
            return Path.home()/'Library'/'Application Support'/APP_NAME/'data'
        return Path.home()/'.local'/'share'/APP_NAME/'data'
    return Path(__file__).resolve().parent.parent/'data'
