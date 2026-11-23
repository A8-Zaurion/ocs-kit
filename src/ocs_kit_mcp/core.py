"""Core operations for the OCS deployment kit.

No third-party dependencies. Windows-first (uses winreg / PowerShell / subprocess).
Everything here is idempotent and safe to re-run.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent / "data"
DOCS_DIR = DATA_DIR / "docs"
FILES_DIR = DATA_DIR / "files"

# ---------------------------------------------------------------- constants

EXT_ID = "iikmkjmpaadaobahmlepeloendndfphd"
EXT_STORE = f"https://microsoftedge.microsoft.com/addons/detail/{EXT_ID}"

USERSCRIPT_URL = "https://cdn.ocsjs.com/ocs.user.js"
USERSCRIPT_SHA256 = "3aa9cf73a557647302ba04ac4715969c464cba83d9f85294e1e1421e6bcbf810"
USERSCRIPT_BYTES = 985417

DESKTOP_URL = "https://cdn.ocsjs.com/app/electron-updater/ocs-3.9.1-setup-win-x64.exe"
DESKTOP_BYTES = 111509660
DESKTOP_EXE = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "OCS Desktop" / "OCS Desktop.exe"
DESKTOP_DATA = Path(os.environ.get("APPDATA", "")) / "OCS Desktop"

POLICY_KEY = r"SOFTWARE\Policies\Microsoft\Edge\ExtensionInstallForcelist"
POLICY_VALUE = f"{EXT_ID};https://edge.microsoft.com/extensionwebstorebase/v1/crx"

LOCALAPPDATA = Path(os.environ.get("LOCALAPPDATA", ""))
APPDATA = Path(os.environ.get("APPDATA", ""))
EDGE_DEFAULT = LOCALAPPDATA / "Microsoft" / "Edge" / "User Data" / "Default"


# ---------------------------------------------------------------- helpers


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _run(cmd: list[str], timeout: int = 120) -> tuple[int, str, str]:
    """Run a command, never raise on non-zero exit."""
    try:
        p = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s: {' '.join(cmd)}"


def _powershell(script: str, timeout: int = 120) -> tuple[int, str, str]:
    return _run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
        timeout=timeout,
    )


def _download(url: str, dest: Path, expect_bytes: int | None = None) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "ocs-kit-mcp/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as fh:
        shutil.copyfileobj(resp, fh)
    size = dest.stat().st_size
    out = {
        "path": str(dest),
        "bytes": size,
        "sha256": _sha256(dest),
        "url": url,
        "size_ok": (expect_bytes is None or abs(size - expect_bytes) < 4096),
    }
    return out


# ---------------------------------------------------------------- checks


def preflight_check() -> dict[str, Any]:
    """Read-only health check. Never modifies the machine."""
    checks: list[dict[str, Any]] = []

    def add(name: str, state: str, detail: str) -> None:
        checks.append({"item": name, "state": state, "detail": detail})

    # 1. Tampermonkey installed?
    ext_dir = EDGE_DEFAULT / "Extensions" / EXT_ID
    if ext_dir.is_dir():
        versions = sorted(p.name for p in ext_dir.iterdir() if p.is_dir())
        add("tampermonkey_installed", "PASS", f"version {versions[0] if versions else 'unknown'}")
    else:
        add("tampermonkey_installed", "FAIL", "not found under Edge Default profile")

    # 2. Master enable switch (Edge silently disables extensions after updates)
    secure = EDGE_DEFAULT / "Secure Preferences"
    if secure.is_file():
        try:
            settings = json.loads(secure.read_text(encoding="utf-8", errors="ignore"))
            node = settings.get("extensions", {}).get("settings", {}).get(EXT_ID)
            if node is None:
                add("tampermonkey_enabled", "WARN", "not in Secure Preferences yet; open edge://extensions once")
            else:
                state = node.get("state", 1)
                if int(state) == 0:
                    add(
                        "tampermonkey_enabled",
                        "FAIL",
                        "EXTENSION IS DISABLED - toggle it on at edge://extensions",
                    )
                else:
                    add("tampermonkey_enabled", "PASS", f"state={state}")
        except Exception as exc:  # noqa: BLE001
            add("tampermonkey_enabled", "WARN", f"cannot parse Secure Preferences: {exc}")
    else:
        add("tampermonkey_enabled", "SKIP", "Secure Preferences not found (Edge may be unused)")

    # 3. Userscript source integrity (bundled copy)
    bundled = FILES_DIR / "ocs.user.js"
    if bundled.is_file():
        digest = _sha256(bundled)
        ok = digest == USERSCRIPT_SHA256
        add("userscript_bundled", "PASS" if ok else "WARN", f"{bundled.stat().st_size} bytes, sha256 {digest[:16]}...")
    else:
        add("userscript_bundled", "WARN", "files/ocs.user.js missing from package")

    # 4. Desktop app
    if DESKTOP_EXE.is_file():
        add("ocs_desktop", "PASS", f"installed at {DESKTOP_EXE}")
    else:
        add("ocs_desktop", "SKIP", "not installed - only needed for zhihuishu / icourse163")

    # 5. Desktop data + managed browser core
    cfg = DESKTOP_DATA / "config.json"
    if cfg.is_file():
        try:
            data = json.loads(cfg.read_text(encoding="utf-8", errors="ignore"))
            add("ocs_desktop_config", "PASS", f"version {data.get('version')}, port {data.get('server', {}).get('port')}")
        except Exception:  # noqa: BLE001
            add("ocs_desktop_config", "WARN", "config.json exists but is unreadable")
        chrome = DESKTOP_DATA / "bin" / "chrome"
        add(
            "managed_chrome_core",
            "PASS" if chrome.is_dir() else "WARN",
            "core present" if chrome.is_dir() else "not downloaded - click Launch in the app",
        )
        profiles = DESKTOP_DATA / "userDataDirs"
        count = len([p for p in profiles.iterdir() if p.is_dir()]) if profiles.is_dir() else 0
        add("browser_profiles", "PASS" if count else "WARN", f"{count} profile(s)")
    else:
        add("ocs_desktop_config", "SKIP", "desktop app never launched")
        add("managed_chrome_core", "SKIP", "desktop app never launched")
        add("browser_profiles", "SKIP", "desktop app never launched")

    # 6. Edge policy leftover
    ps = (
        "try { (Get-ItemProperty -Path 'HKCU:\\"
        + POLICY_KEY
        + "' -ErrorAction Stop).'1' } catch { '' }"
    )
    code, out, _ = _powershell(ps)
    if "iikmkjmpaadaobahmlepeloendndfphd" in out:
        add("edge_policy", "INFO", "force-install policy active - run remove_edge_policy when done")
    else:
        add("edge_policy", "PASS", "none")

    # 7. Mouse control capability
    code, out, _ = _run([sys.executable, "-c", "import pyautogui;print(pyautogui.size())"], timeout=60)
    if code == 0 and "Size" in out:
        add("mouse_control", "PASS", f"pyautogui available, screen {out}")
    else:
        add(
            "mouse_control",
            "SKIP",
            "pyautogui not installed - install it, or use your built-in computer-use tooling",
        )

    failed = [c for c in checks if c["state"] == "FAIL"]
    return {
        "ok": not failed,
        "summary": f"{len(checks)} checks, {len(failed)} failed",
        "checks": checks,
        "next": _next_step(checks),
    }


def _next_step(checks: list[dict[str, Any]]) -> str:
    by = {c["item"]: c for c in checks}
    if by.get("tampermonkey_enabled", {}).get("state") == "FAIL":
        return "Enable the extension master switch at edge://extensions, then reload the course page."
    if by.get("tampermonkey_installed", {}).get("state") == "FAIL":
        return "Install Tampermonkey from the Edge store (see tool install_tampermonkey_policy for unattended path)."
    if not by.get("userscript_bundled") or by["userscript_bundled"]["state"] != "PASS":
        return "Bundled userscript is missing or corrupted; call download_artifacts(component='userscript')."
    if by.get("ocs_desktop", {}).get("state") != "PASS":
        return "If the target platform is zhihuishu or icourse163, install the desktop app next."
    return "Environment looks ready. Stage the userscript, then verify the panel appears on a course page."


# ---------------------------------------------------------------- artifacts


def download_artifacts(component: str = "userscript", dest_dir: str | None = None) -> dict[str, Any]:
    """Download the userscript or the desktop installer, with integrity reporting."""
    target_dir = Path(dest_dir) if dest_dir else Path(os.environ.get("USERPROFILE", tempfile.gettempdir())) / "Downloads"
    if component == "userscript":
        dest = target_dir / "ocs.user.js"
        # Prefer the bundled copy: offline-safe and hash-pinned.
        bundled = FILES_DIR / "ocs.user.js"
        if bundled.is_file():
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(bundled, dest)
            digest = _sha256(dest)
            return {
                "component": "userscript",
                "source": "bundled",
                "path": str(dest),
                "file_uri": dest.as_uri(),
                "bytes": dest.stat().st_size,
                "sha256": digest,
                "hash_ok": digest == USERSCRIPT_SHA256,
                "note": "Open this file:// URI in the browser so Tampermonkey intercepts it.",
            }
        info = _download(USERSCRIPT_URL, dest, USERSCRIPT_BYTES)
        info.update({"component": "userscript", "source": "cdn", "hash_ok": info["sha256"] == USERSCRIPT_SHA256})
        info["file_uri"] = dest.as_uri()
        return info

    if component == "desktop":
        dest = target_dir / "ocs-desktop-setup.exe"
        if dest.is_file() and dest.stat().st_size > 100 * 1024 * 1024:
            return {
                "component": "desktop",
                "source": "cache",
                "path": str(dest),
                "bytes": dest.stat().st_size,
                "sha256": _sha256(dest),
                "size_ok": True,
            }
        info = _download(DESKTOP_URL, dest, DESKTOP_BYTES)
        info.update({"component": "desktop"})
        return info

    raise ValueError("component must be 'userscript' or 'desktop'")


def stage_userscript() -> dict[str, Any]:
    """Copy the userscript to Downloads and return the file:// URI to open."""
    info = download_artifacts("userscript")
    info["next"] = (
        "Open the file_uri in Edge (needs 'Allow access to file URLs'). "
        "Tampermonkey shows an install page - click Install. "
        "If it says 'reinstall', click Cancel: that would wipe existing settings."
    )
    return info


# ---------------------------------------------------------------- installs


def install_tampermonkey_policy() -> dict[str, Any]:
    """Force-install Tampermonkey via HKCU policy (no admin). Reversible."""
    if (EDGE_DEFAULT / "Extensions" / EXT_ID).is_dir():
        return {
            "changed": False,
            "reason": "Tampermonkey is already installed",
            "manual_step": "Open edge://extensions and enable: Developer mode, Allow user scripts, Allow access to file URLs",
        }
    script = (
        f"$k='HKCU:\\{POLICY_KEY}';"
        f"New-Item -Path $k -Force | Out-Null;"
        f"New-ItemProperty -Path $k -Name '1' -Value '{POLICY_VALUE}' -PropertyType String -Force | Out-Null;"
        f"'written'"
    )
    code, out, err = _powershell(script)
    return {
        "changed": code == 0 and "written" in out,
        "policy": f"HKCU:\\{POLICY_KEY}",
        "value": POLICY_VALUE,
        "stderr": err,
        "next": "Fully quit Edge (check msedge.exe in Task Manager) and reopen; the extension installs on start.",
        "rollback": "Call remove_edge_policy when you are done to avoid the 'managed by your organization' banner.",
    }


def remove_edge_policy() -> dict[str, Any]:
    script = (
        f"$k='HKCU:\\{POLICY_KEY}';"
        f"if (Test-Path $k) {{ Remove-Item -Path $k -Recurse -Force; 'removed' }} else {{ 'absent' }}"
    )
    code, out, err = _powershell(script)
    return {"removed": "removed" in out, "state": out.strip(), "stderr": err}


def install_ocs_desktop(launch: bool = False) -> dict[str, Any]:
    """Silently install the desktop app (per-user, no admin), optionally launch it."""
    if DESKTOP_EXE.is_file():
        result = {"installed": True, "changed": False, "exe": str(DESKTOP_EXE)}
    else:
        art = download_artifacts("desktop")
        if not art.get("size_ok"):
            return {"installed": False, "error": "installer download incomplete", "artifact": art}
        proc = subprocess.Popen([art["path"], "/S"])
        try:
            proc.wait(timeout=600)
        except subprocess.TimeoutExpired:
            return {"installed": False, "error": "installer timed out after 600s"}
        installed = DESKTOP_EXE.is_file()
        result = {"installed": installed, "changed": installed, "exe": str(DESKTOP_EXE)}
        if not installed:
            return {**result, "error": "installer finished but exe not found"}

    if launch:
        subprocess.Popen([str(DESKTOP_EXE)])
        result["launched"] = True
    result["next"] = (
        "In the app: Start -> New browser -> Launch. Wait 10-60s for the managed browser. "
        "Then log in THERE (separate profile) and zoom to 50-75% on zhihuishu."
    )
    return result


def launch_ocs_desktop() -> dict[str, Any]:
    if not DESKTOP_EXE.is_file():
        return {"launched": False, "error": "desktop app not installed", "exe": str(DESKTOP_EXE)}
    subprocess.Popen([str(DESKTOP_EXE)])
    return {"launched": True, "exe": str(DESKTOP_EXE)}


# ---------------------------------------------------------------- mouse


def calibrate_mouse() -> dict[str, Any]:
    """Report screen size / screenshot scale / click deviation (needs pyautogui)."""
    code, out, err = _run([sys.executable, "-c", "import pyautogui;print('ok')"], timeout=60)
    if code != 0:
        return {
            "available": False,
            "hint": "pip install pyautogui pillow",
            "alternatives": [
                "Use your built-in computer-use / working mode tools if you have them",
                "Playwright MCP: npx @playwright/mcp@latest (browser only)",
                "Windows-MCP: uvx windows-mcp (whole desktop)",
            ],
        }
    probe = r"""
import ctypes, json, pyautogui
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass
w, h = pyautogui.size()
img = pyautogui.screenshot()
iw, ih = img.size
pyautogui.moveTo(100, 100, duration=0.3)
p = pyautogui.position()
print(json.dumps({
  "screen": [w, h], "screenshot": [iw, ih],
  "scale": [round(w/iw, 4), round(h/ih, 4)],
  "deviation": [p.x-100, p.y-100],
}))
"""
    code, out, err = _run([sys.executable, "-c", probe], timeout=120)
    if code != 0:
        return {"available": True, "error": "probe failed", "stderr": err}
    try:
        data = json.loads(out.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"available": True, "error": "cannot parse probe output", "raw": out}
    dx, dy = data["deviation"]
    data["verdict"] = "PASS" if abs(dx) <= 2 and abs(dy) <= 2 else "WARN"
    data["advice"] = (
        "Coordinates from screenshots can be used as-is."
        if abs(dx) <= 2 and abs(dy) <= 2
        else "Multiply screenshot coordinates by scale before clicking."
    )
    return {"available": True, **data}


# ---------------------------------------------------------------- docs


def list_docs() -> list[dict[str, str]]:
    docs = []
    for path in sorted(DOCS_DIR.iterdir()):
        if path.suffix.lower() not in {".md", ".txt"}:
            continue
        docs.append({"name": path.name, "uri": f"ocs-kit://docs/{path.name}", "bytes": str(path.stat().st_size)})
    return docs


def read_doc(name: str) -> str:
    path = (DOCS_DIR / name).resolve()
    if DOCS_DIR.resolve() not in path.parents or not path.is_file():
        raise FileNotFoundError(f"unknown doc: {name}")
    return path.read_text(encoding="utf-8")


def manifest() -> dict[str, Any]:
    return {
        "name": "ocs-kit-mcp",
        "version": "1.0.0",
        "components": {
            "userscript": {"version": "5.4.0", "bytes": USERSCRIPT_BYTES, "sha256": USERSCRIPT_SHA256},
            "tampermonkey": {"extension_id": EXT_ID, "store": EXT_STORE},
            "desktop": {"version": "3.9.1", "bytes": DESKTOP_BYTES, "url": DESKTOP_URL},
        },
        "paths": {
            "desktop_exe": str(DESKTOP_EXE),
            "desktop_data": str(DESKTOP_DATA),
            "edge_profile": str(EDGE_DEFAULT),
        },
        "workflow": ["preflight_check", "install_tampermonkey_policy", "stage_userscript", "install_ocs_desktop", "preflight_check"],
    }
