param([Parameter(Mandatory=$true)][string]$Installer)
$ErrorActionPreference='Stop'
$existing = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{73F4999B-C793-4DD0-8C3C-FF5F4AD0CD13}_is1'
if (Test-Path $existing) { throw 'An installed copy exists. Run installer verification in a clean Windows user/VM to avoid changing its registration.' }
$installDir=Join-Path ([IO.Path]::GetTempPath()) ('TelegramRotator-install-'+[guid]::NewGuid())
try {
    $install=Start-Process -FilePath $Installer -ArgumentList @('/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART',"/DIR=`"$installDir`"") -Wait -PassThru
    if ($install.ExitCode -ne 0) { throw "Installer failed: $($install.ExitCode)" }
    & "$PSScriptRoot\verify-windows.ps1" -Executable (Join-Path $installDir 'TelegramRotator.exe')
    $uninstall=Start-Process -FilePath (Join-Path $installDir 'unins000.exe') -ArgumentList '/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART' -Wait -PassThru
    if ($uninstall.ExitCode -ne 0) { throw "Uninstaller failed: $($uninstall.ExitCode)" }
    Write-Host 'PASS: silent installation, installed executable launch and uninstallation'
} finally {
    if (Test-Path $installDir) { Remove-Item $installDir -Recurse -Force }
}
