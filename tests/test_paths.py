from pathlib import Path
import sys
from app.paths import data_directory

def test_frozen_windows_uses_local_appdata(monkeypatch,tmp_path):
    monkeypatch.delenv('ROTATOR_DATA',raising=False)
    monkeypatch.setenv('LOCALAPPDATA',str(tmp_path/'用户数据'))
    monkeypatch.setattr(sys,'frozen',True,raising=False)
    monkeypatch.setattr(sys,'platform','win32')
    assert data_directory()==tmp_path/'用户数据'/'TelegramRotator'/'data'

def test_explicit_data_override(monkeypatch,tmp_path):
    monkeypatch.setenv('ROTATOR_DATA',str(tmp_path/'测试'))
    assert data_directory()==tmp_path/'测试'

def test_source_keeps_existing_data(monkeypatch):
    monkeypatch.delenv('ROTATOR_DATA',raising=False)
    monkeypatch.delattr(sys,'frozen',raising=False)
    assert data_directory()==Path(__file__).resolve().parent.parent/'data'
