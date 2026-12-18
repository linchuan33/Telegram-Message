param([Parameter(Mandatory=$true)][string]$Executable)
$ErrorActionPreference='Stop'
$previousData=$env:ROTATOR_DATA
$previousQt=$env:QT_QPA_PLATFORM
$tempRoot=Join-Path ([IO.Path]::GetTempPath()) ('TelegramRotator-测试-'+[guid]::NewGuid())
try {
    $env:ROTATOR_DATA=$tempRoot
    $env:QT_QPA_PLATFORM='offscreen'
    $process=Start-Process -FilePath $Executable -ArgumentList '--smoke-test' -PassThru
    if (-not $process.WaitForExit(60000)) { $process.Kill(); throw 'Frozen app did not exit within 60 seconds' }
    if ($process.ExitCode -ne 0) { throw "Frozen app exited with $($process.ExitCode)" }
    $result=Get-Content (Join-Path $tempRoot 'smoke-test.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $result.ok -or $result.pages -ne 6) { throw 'Frozen app smoke test failed' }
    Write-Host "PASS: frozen app initializes six pages, SQLite and Unicode data path. $Executable"
} finally {
    $env:ROTATOR_DATA=$previousData; $env:QT_QPA_PLATFORM=$previousQt
    if (Test-Path $tempRoot) { Remove-Item $tempRoot -Recurse -Force }
}
