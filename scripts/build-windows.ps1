param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
if (-not $IsWindows -and $env:OS -ne 'Windows_NT') { throw 'Build this installer on Windows x64.' }
function Check-Exit([string]$Step) { if ($LASTEXITCODE -ne 0) { throw "$Step failed ($LASTEXITCODE)" } }
if (-not (Test-Path '.build-venv\Scripts\python.exe')) {
    py -3.12 -m venv .build-venv
    Check-Exit 'Create Python 3.12 build environment'
}
$python = Join-Path (Get-Location) '.build-venv\Scripts\python.exe'
& $python -m pip install -r packaging/requirements-windows.txt
Check-Exit 'Install build dependencies'
if (-not $SkipTests) {
    $env:QT_QPA_PLATFORM = 'offscreen'
    & $python -m pytest -q
    Check-Exit 'Automated tests'
    Remove-Item Env:QT_QPA_PLATFORM
}
& $python scripts/make_icon.py
Check-Exit 'Generate icon'
& $python -m PyInstaller --noconfirm --clean packaging/windows.spec
Check-Exit 'Freeze executable'
& "$PSScriptRoot\verify-windows.ps1" -Executable (Join-Path (Get-Location) 'dist\TelegramRotator\TelegramRotator.exe')
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
$iscc = if ($compiler) { $compiler.Source } else { "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $iscc)) { throw 'Install Inno Setup 6, then run this script again. https://jrsoftware.org/isdl.php' }
& $iscc /DAppVersion=1.0.0 packaging/installer.iss
Check-Exit 'Compile installer'
$setup = Join-Path (Get-Location) 'release\TelegramRotator-Setup-1.0.0-win64.exe'
& "$PSScriptRoot\verify-installer.ps1" -Installer $setup
Get-FileHash $setup -Algorithm SHA256 | Format-List
Write-Host "READY: $setup"
