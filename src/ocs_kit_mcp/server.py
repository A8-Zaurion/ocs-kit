"""Minimal, dependency-free MCP server (stdio, JSON-RPC 2.0).

Implements the subset of the Model Context Protocol that matters for this kit:
  initialize / ping / tools.list / tools.call / resources.list / resources.read
  / resources.templates.list / prompts.list / prompts.get

Why hand-rolled: the official SDK pulls in pydantic + starlette + httpx (~30 MB).
This kit is meant to be downloaded and run by another AI on a fresh Windows box,
so "python -m ocs_kit_mcp" with zero install is a feature, not a shortcut.
"""

from __future__ import annotations

import json
import sys
import traceback
from typing import Any, Callable

from . import core

SERVER_NAME = "ocs-kit-mcp"
SERVER_VERSION = "1.1.0"
PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

# ---------------------------------------------------------------- tool registry


def _schema(props: dict[str, Any] | None = None, required: list[str] | None = None) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": props or {},
        "required": required or [],
        "additionalProperties": False,
    }


TOOLS: dict[str, dict[str, Any]] = {
    "preflight_check": {
        "fn": core.preflight_check,
        "description": (
            "Read-only environment health check. Reports whether Tampermonkey is installed AND enabled, "
            "whether the bundled userscript is intact, whether the OCS desktop app and its managed browser "
            "core exist, leftover Edge policy, and whether mouse control is available. "
            "Never modifies the machine. Run this first, and again after installing."
        ),
        "schema": _schema(),
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    "download_artifacts": {
        "fn": core.download_artifacts,
        "description": (
            "Fetch one component to disk. component='userscript' prefers the bundled, hash-pinned copy "
            "and returns a file:// URI you can open so Tampermonkey intercepts the install; "
            "component='desktop' downloads the ~106 MB Windows installer and reports its size and sha256."
        ),
        "schema": _schema(
            {
                "component": {"type": "string", "enum": ["userscript", "desktop"], "default": "userscript"},
                "dest_dir": {"type": "string", "description": "Target directory (defaults to %USERPROFILE%\\Downloads)"},
            },
            ["component"],
        ),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
    },
    "stage_userscript": {
        "fn": core.stage_userscript,
        "description": (
            "Copy the OCS userscript into the Downloads folder and return the file:// URI plus the exact next "
            "click sequence. Use this instead of installing from a remote URL: Tampermonkey's background fetch "
            "ignores the system proxy and the remote path fails on restricted networks."
        ),
        "schema": _schema(),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    "install_tampermonkey_policy": {
        "fn": core.install_tampermonkey_policy,
        "description": (
            "Unattended install path for the Tampermonkey extension: writes an HKCU Edge policy (no admin rights) "
            "that force-installs it on next browser start. Side effect: Edge shows 'managed by your organization' "
            "until you call remove_edge_policy. Prefer the store page if a human is present."
        ),
        "schema": _schema(),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False},
    },
    "remove_edge_policy": {
        "fn": core.remove_edge_policy,
        "description": "Roll back the force-install policy written by install_tampermonkey_policy. Tampermonkey stays installed.",
        "schema": _schema(),
        "annotations": {"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": False},
    },
    "install_ocs_desktop": {
        "fn": core.install_ocs_desktop,
        "description": (
            "Download (if needed) and silently install the OCS desktop app 3.9.1 - per-user, no admin. "
            "Required only for zhihuishu.com and icourse163.org, which reject the plain userscript. "
            "Set launch=true to start it afterwards."
        ),
        "schema": _schema({"launch": {"type": "boolean", "default": False}}),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True, "openWorldHint": True},
    },
    "launch_ocs_desktop": {
        "fn": core.launch_ocs_desktop,
        "description": "Start the installed OCS desktop app. Then a human/agent must click Start -> New browser -> Launch.",
        "schema": _schema(),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
    },
    "calibrate_mouse": {
        "fn": core.calibrate_mouse,
        "description": (
            "Mouse-control capability probe and coordinate calibration. Reports real screen size, screenshot size, "
            "the scale factor to apply to screenshot coordinates, and measured click deviation. "
            "If pyautogui is missing it returns the alternatives (built-in computer-use, Playwright MCP, Windows-MCP)."
        ),
        "schema": _schema(),
        "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": False, "openWorldHint": False},
    },
}

PROMPTS: dict[str, dict[str, Any]] = {
    "engineer_framing": {
        "description": "Role definition: you are an implementation engineer doing software deployment + post-install checks.",
        "file": "09_ENGINEER_FRAMING.txt",
        "arguments": [],
    },
    "install_task": {
        "description": "Full task brief: read the docs, get mouse control, install, verify, and the four human-only actions.",
        "file": "08_PROMPT_TO_PASTE.txt",
        "arguments": [],
    },
    "handoff": {
        "description": "Handoff brief for a chat-only AI that must guide a human step by step.",
        "file": "07_HUMAN_MODE.md",
        "arguments": [],
    },
}


# ---------------------------------------------------------------- response helpers


def _ok(msg_id: Any, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _err(msg_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": msg_id, "error": err}


def _text_content(payload: Any, is_error: bool = False) -> dict[str, Any]:
    body = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False, indent=2)
    return {"content": [{"type": "text", "text": body}], "isError": is_error}


# ---------------------------------------------------------------- method handlers


def handle_initialize(msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    requested = params.get("protocolVersion")
    version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
    return _ok(
        msg_id,
        {
            "protocolVersion": version,
            "capabilities": {
                "tools": {"listChanged": False},
                "resources": {"subscribe": False, "listChanged": False},
                "prompts": {"listChanged": False},
            },
            "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            "instructions": (
                "OCS deployment kit. Call preflight_check first. Materials (00_START_HERE, 01_GET_MOUSE_CONTROL, ...) "
                "are exposed as resources under ocs-kit://docs/. Role/task wording is available as prompts "
                "(engineer_framing, install_task). Nothing here requires admin rights."
            ),
        },
    )


def handle_tools_list(msg_id: Any, _params: dict[str, Any]) -> dict[str, Any]:
    tools = []
    for name, spec in TOOLS.items():
        tools.append(
            {
                "name": name,
                "description": spec["description"],
                "inputSchema": spec["schema"],
                "annotations": spec.get("annotations", {}),
            }
        )
    return _ok(msg_id, {"tools": tools})


def handle_tools_call(msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    arguments = params.get("arguments") or {}
    spec = TOOLS.get(name)
    if spec is None:
        return _err(msg_id, -32602, f"Unknown tool: {name}")
    fn: Callable[..., Any] = spec["fn"]
    try:
        result = fn(**arguments)
    except TypeError as exc:
        return _ok(msg_id, _text_content({"error": f"bad arguments: {exc}"}, True))
    except Exception as exc:  # noqa: BLE001
        return _ok(
            msg_id,
            _text_content({"error": str(exc), "trace": traceback.format_exc(limit=3)}, True),
        )
    return _ok(msg_id, _text_content(result))


def handle_resources_list(msg_id: Any, _params: dict[str, Any]) -> dict[str, Any]:
    resources = [
        {
            "uri": d["uri"],
            "name": d["name"],
            "title": d["name"],
            "mimeType": "text/markdown" if d["name"].endswith(".md") else "text/plain",
            "description": _doc_blurb(d["name"]),
        }
        for d in core.list_docs()
    ]
    resources.append(
        {
            "uri": "ocs-kit://manifest",
            "name": "manifest",
            "title": "Component manifest",
            "mimeType": "application/json",
            "description": "Versions, hashes, download URLs, install paths and the recommended workflow.",
        }
    )
    return _ok(msg_id, {"resources": resources})


def handle_resources_templates(msg_id: Any, _params: dict[str, Any]) -> dict[str, Any]:
    return _ok(
        msg_id,
        {
            "resourceTemplates": [
                {
                    "uriTemplate": "ocs-kit://docs/{name}",
                    "name": "docs",
                    "title": "Deployment docs",
                    "description": "Any file from 00_START_HERE.md through 09_ENGINEER_FRAMING.txt",
                    "mimeType": "text/markdown",
                }
            ]
        },
    )


def handle_resources_read(msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    uri = params.get("uri", "")
    if uri == "ocs-kit://manifest":
        return _ok(
            msg_id,
            {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(core.manifest(), ensure_ascii=False, indent=2)}]},
        )
    if uri.startswith("ocs-kit://docs/"):
        name = uri[len("ocs-kit://docs/") :]
        try:
            text = core.read_doc(name)
        except FileNotFoundError as exc:
            return _err(msg_id, -32602, str(exc))
        return _ok(
            msg_id,
            {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "text/markdown" if name.endswith(".md") else "text/plain",
                        "text": text,
                    }
                ]
            },
        )
    return _err(msg_id, -32602, f"Unsupported resource URI: {uri}")


def handle_prompts_list(msg_id: Any, _params: dict[str, Any]) -> dict[str, Any]:
    prompts = [
        {
            "name": name,
            "description": spec["description"],
            "arguments": [
                {"name": a["name"], "description": a.get("description", ""), "required": a.get("required", False)}
                for a in spec.get("arguments", [])
            ],
        }
        for name, spec in PROMPTS.items()
    ]
    return _ok(msg_id, {"prompts": prompts})


def handle_prompts_get(msg_id: Any, params: dict[str, Any]) -> dict[str, Any]:
    name = params.get("name")
    spec = PROMPTS.get(name)
    if spec is None:
        return _err(msg_id, -32602, f"Unknown prompt: {name}")
    try:
        text = core.read_doc(spec["file"])
    except FileNotFoundError:
        return _err(msg_id, -32603, f"prompt file missing: {spec['file']}")
    return _ok(
        msg_id,
        {
            "description": spec["description"],
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        },
    )


def _doc_blurb(name: str) -> str:
    table = {
        "00_START_HERE.md": "Read first: role, capability self-check, what to download, execution order, hard rules.",
        "01_GET_MOUSE_CONTROL.md": "How to obtain mouse control (built-in / MCP / pyautogui), coordinate scaling, anti-misclick rules.",
        "02_INSTALL_BROWSER_PART.md": "Tampermonkey + userscript installation, three Edge toggles, verification.",
        "03_INSTALL_DESKTOP_PART.md": "OCS desktop app for zhihuishu / icourse163, managed browser, login handoff, zoom.",
        "04_QUESTION_BANK.md": "Auto-answering question bank setup; what the agent may automate and what it must not.",
        "05_TROUBLESHOOTING.md": "Failure lookup: agent-operation pitfalls (A) and product pitfalls (B).",
        "06_CHEATSHEET.md": "URLs, versions, paths, command snippets, UI entry points.",
        "07_HUMAN_MODE.md": "Fallback: guide a human step by step when the agent cannot control the mouse.",
        "08_PROMPT_TO_PASTE.txt": "Task brief the user pastes to an agent.",
        "09_ENGINEER_FRAMING.txt": "Role framing to prevent reflexive refusal: deployment + verification, not content review.",
        "10_MCP_VS_TEXT.md": "MCP vs text kit: which clients can use which, and why MCP is easier for agents to follow.",
    }
    return table.get(name, "")


DISPATCH: dict[str, Callable[[Any, dict[str, Any]], dict[str, Any]]] = {
    "initialize": handle_initialize,
    "ping": lambda mid, _p: _ok(mid, {}),
    "tools/list": handle_tools_list,
    "tools/call": handle_tools_call,
    "resources/list": handle_resources_list,
    "resources/templates/list": handle_resources_templates,
    "resources/read": handle_resources_read,
    "prompts/list": handle_prompts_list,
    "prompts/get": handle_prompts_get,
}

NOTIFICATIONS = {"notifications/initialized", "notifications/cancelled", "notifications/roots/list_changed"}


def handle_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if method in NOTIFICATIONS:
        return None
    if method is None:  # a response from the client; ignore
        return None
    if msg_id is None:  # other notification
        return None

    handler = DISPATCH.get(method)
    if handler is None:
        return _err(msg_id, -32601, f"Method not found: {method}")
    return handler(msg_id, params)


def main() -> None:
    """Newline-delimited JSON-RPC over stdio. stdout carries protocol data only."""
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001
            pass

    while True:
        raw = sys.stdin.readline()
        if not raw:  # EOF: client closed the pipe
            break
        line = raw.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = _err(None, -32700, f"Parse error: {exc}")
        else:
            if isinstance(msg, list):  # batch
                batch = [r for r in (handle_message(m) for m in msg if isinstance(m, dict)) if r]
                resp = batch or None
            else:
                resp = handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
