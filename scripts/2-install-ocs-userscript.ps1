#requires -Version 5.1
# Route A / step 3 -- fetch the OCS userscript to disk and open it so Tampermonkey intercepts the install.
# Why not install straight from greasyfork? Tampermonkey's background fetch ignores the system proxy,
# so the "install from URL" path fails behind a proxy/DNS-restricted network. Local file always works,
# provided Tampermonkey has "Allow access to file URLs" enabled.

$ErrorActionPreference = 'Stop'
$cdn = 'https://cdn.ocsjs.com/ocs.user.js'
$dst = Join-Path $env:USERPROFILE 'Downloads\ocs.user.js'

# Prefer the copy shipped in this kit (offline-safe, hash-pinned).
$local = Join-Path $PSScriptRoot '..\files\ocs.user.js'
if (Test-Path $local) {
    Copy-Item $local $dst -Force
    Write-Host "[COPY] Used bundled copy: $local"
} else {
    Write-Host "[GET ] $cdn"
    Invoke-WebRequest -Uri $cdn -OutFile $dst -UseBasicParsing
}

$len  = (Get-Item $dst).Length
$hash = (Get-FileHash $dst -Algorithm SHA256).Hash.ToLower()
Write-Host "[OK  ] $dst  ($len bytes)"
Write-Host "       sha256 = $hash"
if ($len -lt 500000) {
    Write-Warning "File looks too small for OCS (expected ~985 KB). Download probably failed."
}

$ver = (Select-String -Path $dst -Pattern '@version' | Select-Object -First 1).Line
Write-Host "       $($ver.Trim())"

# Hand off to the browser. Tampermonkey will show its install confirmation page -> click Install.
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
if (-not (Test-Path $edge)) { $edge = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe" }
if (Test-Path $edge) {
    Start-Process $edge -ArgumentList ("file:///" + ($dst -replace '\\','/'))
    Write-Host "[OPEN] Opened the file in the browser. Click 'Install' on the Tampermonkey page."
} else {
    Write-Host "[TODO] Open this URL manually in the browser:"
    Write-Host "       file:///" + ($dst -replace '\\','/')
}

Write-Host ""
Write-Host "Prerequisite: edge://extensions -> Tampermonkey -> 'Allow access to file URLs' = ON"
Write-Host "Verify afterwards: Tampermonkey dashboard -> Installed scripts -> 'OCS' 5.4.0 enabled."
