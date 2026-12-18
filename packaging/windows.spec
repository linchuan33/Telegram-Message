# Run from the repository root: python -m PyInstaller packaging/windows.spec
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules
root = Path(SPECPATH).parent
analysis = Analysis(
    [str(root / 'run.py')], pathex=[str(root)],
    binaries=[], datas=[],
    hiddenimports=collect_submodules('telethon') + collect_submodules('python_socks.async_.asyncio'),
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=['tkinter'],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
exe = EXE(pyz, analysis.scripts, [], exclude_binaries=True,
    name='TelegramRotator', debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    icon=str(root/'packaging'/'app.ico'),
    version=str(root/'packaging'/'version.txt'),
)
coll = COLLECT(exe, analysis.binaries, analysis.datas,
    strip=False, upx=False, name='TelegramRotator')
