#requires -Version 5.1
# Read-only health check for the OCS setup. Prints PASS / FAIL / SKIP for each item.
# Safe to run anytime; changes nothing.

$ErrorActionPreference = 'Continue'
$result = @()

function Add-Row($item, $state, $detail) {
    $script:result += [pscustomobject]@{ Item = $item; State = $state; Detail = $detail }
}

# 1) Tampermonkey extension
$extId  = 'iikmkjmpaadaobahmlepeloendndfphd'
$extDir = Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data\Default\Extensions\$extId"
if (Test-Path $extDir) {
    $v = (Get-ChildItem $extDir -Directory | Select-Object -First 1).Name
    Add-Row 'Tampermonkey (Edge)' 'PASS' "installed, version $v"
} else {
    Add-Row 'Tampermonkey (Edge)' 'FAIL' 'not found under Edge Default profile'
}

# 1b) Master enable switch — Edge silently disables extensions after some updates.
#     state 0 = disabled, absent = enabled.
$securePref = Join-Path $env:LOCALAPPDATA 'Microsoft\Edge\User Data\Default\Secure Preferences'
if (Test-Path $securePref) {
    try {
        $sp = Get-Content $securePref -Raw -Encoding UTF8 | ConvertFrom-Json
        $s  = $sp.extensions.settings.$extId
        if ($null -ne $s) {
            $st = $s.state
            if ($null -eq $st) { $st = 1 }
            if ([int]$st -eq 0) {
                Add-Row 'Tampermonkey enabled?' 'FAIL' 'EXTENSION IS DISABLED - toggle it on at edge://extensions'
            } else {
                Add-Row 'Tampermonkey enabled?' 'PASS' "state=$st"
            }
        } else {
            Add-Row 'Tampermonkey enabled?' 'WARN' 'not present in Secure Preferences yet (open edge://extensions once)'
        }
    } catch {
        Add-Row 'Tampermonkey enabled?' 'WARN' "cannot parse Secure Preferences: $($_.Exception.Message)"
    }
} else {
    Add-Row 'Tampermonkey enabled?' 'SKIP' 'Secure Preferences not found'
}

# 2) Tampermonkey script storage (leveldb exists => at least one script was ever saved)
$tmDb = Join-Path $env:LOCALAPPDATA "Microsoft\Edge\User Data\Default\Local Extension Settings\$extId"
if (Test-Path $tmDb) {
    $kb = [math]::Round(((Get-ChildItem $tmDb -File | Measure-Object Length -Sum).Sum / 1KB), 1)
    Add-Row 'TM script storage' 'INFO' "$kb KB - open the TM dashboard to confirm 'OCS 5.4.0' is enabled"
} else {
    Add-Row 'TM script storage' 'FAIL' 'no storage yet - script probably not installed'
}

# 3) Bundled userscript integrity
$local = Join-Path $PSScriptRoot '..\files\ocs.user.js'
if (Test-Path $local) {
    $len = (Get-Item $local).Length
    $h   = (Get-FileHash $local -Algorithm SHA256).Hash.ToLower()
    $ok  = ($h -eq '3aa9cf73a557647302ba04ac4715969c464cba83d9f85294e1e1421e6bcbf810')
    Add-Row 'userscript (bundled)' $(if ($ok) {'PASS'} else {'WARN'}) "$len bytes, sha256 $($h.Substring(0,16))..."
} else {
    Add-Row 'userscript (bundled)' 'WARN' 'files\ocs.user.js missing from kit'
}

# 4) OCS Desktop
$exe = Join-Path $env:LOCALAPPDATA 'Programs\OCS Desktop\OCS Desktop.exe'
if (Test-Path $exe) {
    $ver = (Get-Item $exe).VersionInfo.ProductVersion
    Add-Row 'OCS Desktop' 'PASS' "installed, product version $ver"
} else {
    Add-Row 'OCS Desktop' 'SKIP' 'not installed - only required for zhihuishu / icourse163'
}

# 5) OCS Desktop data + managed browser
$dataDir = Join-Path $env:APPDATA 'OCS Desktop'
$cfg     = Join-Path $dataDir 'config.json'
if (Test-Path $cfg) {
    $cfgObj = Get-Content $cfg -Raw | ConvertFrom-Json
    Add-Row 'OCS Desktop config' 'PASS' "version $($cfgObj.version), port $($cfgObj.server.port)"
    $chrome = Join-Path $dataDir 'bin\chrome'
    Add-Row 'managed Chrome' $(if (Test-Path $chrome) {'PASS'} else {'WARN'}) $(if (Test-Path $chrome) {'core present'} else {'core not downloaded yet - launch a browser in the app'})
    $profiles = @(Get-ChildItem (Join-Path $dataDir 'userDataDirs') -Directory -ErrorAction SilentlyContinue)
    Add-Row 'browser profiles' $(if ($profiles.Count -gt 0) {'PASS'} else {'WARN'}) "$($profiles.Count) profile(s)"
} else {
    Add-Row 'OCS Desktop config' 'SKIP' 'never launched'
}

# 6) Edge force-install policy (cleanup reminder)
$key = 'HKCU:\SOFTWARE\Policies\Microsoft\Edge\ExtensionInstallForcelist'
if (Test-Path $key) {
    Add-Row 'Edge policy' 'INFO' 'force-install policy active - run 9-remove-edge-policy.ps1 when done'
} else {
    Add-Row 'Edge policy' 'PASS' 'none'
}

$result | Format-Table -AutoSize
Write-Host ""
Write-Host "Final manual check: open the platform video page, OCS panel must appear in the right side"
Write-Host "and must NOT show a red 'OCS desktop required' banner."
