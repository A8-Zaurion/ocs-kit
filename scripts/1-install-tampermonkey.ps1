#requires -Version 5.1
# Route A / step 1 -- force-install Tampermonkey into Microsoft Edge via policy registry.
# No admin rights needed (HKCU). Reversible: run 9-remove-edge-policy.ps1
# Side effect: Edge will show "managed by your organization" while the policy exists.

$ErrorActionPreference = 'Stop'
$extId  = 'iikmkjmpaadaobahmlepeloendndfphd'
$crxUrl = 'https://edge.microsoft.com/extensionwebstorebase/v1/crx'
$key    = 'HKCU:\SOFTWARE\Policies\Microsoft\Edge\ExtensionInstallForcelist'

# already installed? then nothing to do
$extDir = Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data\Default\Extensions\$extId"
if (Test-Path $extDir) {
    Write-Host "[OK] Tampermonkey already present: $extDir" -ForegroundColor Green
    Write-Host "     Skip the policy step; go open edge://extensions and enable the 3 switches."
    exit 0
}

New-Item -Path $key -Force | Out-Null
New-ItemProperty -Path $key -Name '1' -Value "$extId;$crxUrl" -PropertyType String -Force | Out-Null
Write-Host "[SET] Policy written: $key -> $extId"

Write-Host ""
Write-Host "Next steps (manual, required):" -ForegroundColor Yellow
Write-Host "  1) Fully quit Edge (check task manager for msedge.exe), then reopen it."
Write-Host "  2) Open edge://extensions and verify Tampermonkey is installed."
Write-Host "  3) Turn ON: Developer mode (bottom-left)"
Write-Host "     Turn ON: Tampermonkey -> 'Allow user scripts'"
Write-Host "     Turn ON: Tampermonkey -> 'Allow access to file URLs'"
Write-Host ""
Write-Host "If the policy does not take effect, install manually from:"
Write-Host "  https://microsoftedge.microsoft.com/addons/detail/$extId"
