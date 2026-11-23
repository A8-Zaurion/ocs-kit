#requires -Version 5.1
# Route B / step 1 -- download and silently install OCS Desktop 3.9.1 (Windows x64, ~111 MB).
# Needed for zhihuishu.com and icourse163.org; harmless for other platforms.
param([switch]$Launch)

$ErrorActionPreference = 'Stop'
$url = 'https://cdn.ocsjs.com/app/electron-updater/ocs-3.9.1-setup-win-x64.exe'
$out = Join-Path $env:USERPROFILE 'Downloads\ocs-desktop-setup.exe'
$exe = Join-Path $env:LOCALAPPDATA 'Programs\OCS Desktop\OCS Desktop.exe'

if (Test-Path $exe) {
    Write-Host "[OK] OCS Desktop already installed: $exe" -ForegroundColor Green
} else {
    if (-not (Test-Path $out) -or (Get-Item $out).Length -lt 100MB) {
        Write-Host "[GET ] $url"
        Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing
    }
    Write-Host "[RUN ] silent install ( /S )"
    Start-Process -FilePath $out -ArgumentList '/S' -Wait
    Start-Sleep -Seconds 5
    if (-not (Test-Path $exe)) { throw "Install failed: $exe not found" }
    Write-Host "[OK] Installed: $exe" -ForegroundColor Green
}

Write-Host ""
Write-Host "Now do this in the app (UI, cannot be scripted safely):"
Write-Host "  1) Launch: $exe"
Write-Host "  2) Welcome dialog -> click 'Start'"
Write-Host "  3) Click 'New browser' (creates a browser card)"
Write-Host "  4) Click 'Launch' on the card -- it auto-provisions Chrome for Testing + ScriptCat + OCS script (10-60s)"
Write-Host "  5) In the managed browser: open the course platform, LOG IN AGAIN (separate profile), enter the video page"
Write-Host "  6) Zoom the page to 50-75% on zhihuishu so elements do not overlap"
Write-Host ""
Write-Host "Data dir: $env:APPDATA\OCS Desktop   (config.json, bin\chrome, userDataDirs)"
Write-Host "Local port: 15319"

$answer = $Launch
if ($answer) { Start-Process $exe; Write-Host "[RUN ] launched OCS Desktop" }
