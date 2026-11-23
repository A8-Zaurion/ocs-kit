#requires -Version 5.1
# Optional cleanup: remove the Edge force-install policy added by 1-install-tampermonkey.ps1.
# Tampermonkey itself stays installed; Edge stops showing "managed by your organization".

$ErrorActionPreference = 'Continue'
$key = 'HKCU:\SOFTWARE\Policies\Microsoft\Edge\ExtensionInstallForcelist'

if (Test-Path $key) {
    Remove-Item -Path $key -Recurse -Force
    Write-Host "[DEL] removed $key"
} else {
    Write-Host "[OK ] policy key not present"
}

# Also drop the parent Edge policy key if it is now empty
$parent = 'HKCU:\SOFTWARE\Policies\Microsoft\Edge'
if (Test-Path $parent) {
    $children = @(Get-ChildItem $parent -ErrorAction SilentlyContinue)
    $props    = @(Get-Item $parent).Property
    if ($children.Count -eq 0 -and $props.Count -eq 0) {
        Remove-Item -Path $parent -Force
        Write-Host "[DEL] removed empty parent $parent"
    }
}

Write-Host "Restart Edge for the change to apply."
