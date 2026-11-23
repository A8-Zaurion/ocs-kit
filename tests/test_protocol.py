"""Protocol-level tests. No pytest needed: python tests/test_protocol.py

Spawns the server exactly like an MCP client would (stdio, newline-delimited
JSON-RPC) and asserts the handshake, tool/resource/prompt surface and a real
read-only tool call.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FAILS = []


def start():
    return subprocess.Popen(
        [sys.executable, os.path.join(ROOT, "run_server.py")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        bufsize=1,
        cwd=ROOT,
    )


def rpc(proc, payload):
    proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
    proc.stdin.flush()
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError("server closed stdout: " + (proc.stderr.read() or ""))
    return json.loads(line)


def notify(proc, payload):
    """Send a notification: no response is expected by the protocol."""
    proc.stdin.write(json.dumps(payload, ensure_ascii=False) + "\n")
    proc.stdin.flush()


def check(name, cond, detail=""):
    print(("PASS  " if cond else "FAIL  ") + name + ("" if cond else "   <- " + str(detail)))
    if not cond:
        FAILS.append(name)


def main():
    p = start()
    try:
        r = rpc(p, {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "test", "version": "0"}}})
        check("initialize returns result", "result" in r, r)
        check("protocolVersion echoed", r["result"]["protocolVersion"] == "2025-06-18", r["result"])
        check("tools capability", "tools" in r["result"]["capabilities"])
        check("resources capability", "resources" in r["result"]["capabilities"])
        check("prompts capability", "prompts" in r["result"]["capabilities"])

        notify(p, {"jsonrpc": "2.0", "method": "notifications/initialized"})

        r = rpc(p, {"jsonrpc": "2.0", "id": 2, "method": "ping"})
        check("ping", r.get("result") == {}, r)

        r = rpc(p, {"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        tools = {t["name"]: t for t in r["result"]["tools"]}
        expected = {"preflight_check", "download_artifacts", "stage_userscript",
                    "install_tampermonkey_policy", "remove_edge_policy",
                    "install_ocs_desktop", "launch_ocs_desktop", "calibrate_mouse"}
        check("all tools exposed", expected == set(tools), sorted(tools))
        check("every tool has inputSchema", all("inputSchema" in t for t in tools.values()))
        check("readOnly annotation present", tools["preflight_check"]["annotations"]["readOnlyHint"] is True)

        r = rpc(p, {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                    "params": {"name": "preflight_check", "arguments": {}}})
        body = json.loads(r["result"]["content"][0]["text"])
        check("preflight_check executes", "checks" in body and "summary" in body, body)
        states = {c["item"]: c["state"] for c in body["checks"]}
        check("preflight reports tampermonkey", "tampermonkey_installed" in states, states)
        check("preflight reports enabled-state", "tampermonkey_enabled" in states, states)
        print("      preflight:", body["summary"], "| next:", body["next"][:70])

        r = rpc(p, {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                    "params": {"name": "nope", "arguments": {}}})
        check("unknown tool -> JSON-RPC error", "error" in r and r["error"]["code"] == -32602, r)

        r = rpc(p, {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                    "params": {"name": "download_artifacts", "arguments": {"component": "bogus"}}})
        check("bad enum -> isError content", r["result"].get("isError") is True, r["result"])

        r = rpc(p, {"jsonrpc": "2.0", "id": 7, "method": "resources/list"})
        uris = [x["uri"] for x in r["result"]["resources"]]
        check("docs resources listed", any(u.endswith("00_START_HERE.md") for u in uris), uris)
        check("manifest resource listed", "ocs-kit://manifest" in uris, uris)

        r = rpc(p, {"jsonrpc": "2.0", "id": 8, "method": "resources/read",
                    "params": {"uri": "ocs-kit://docs/09_ENGINEER_FRAMING.txt"}})
        text = r["result"]["contents"][0]["text"]
        check("read framing doc", "技术实施工程师" in text, text[:80])

        r = rpc(p, {"jsonrpc": "2.0", "id": 9, "method": "resources/read",
                    "params": {"uri": "ocs-kit://docs/../../core.py"}})
        check("path traversal rejected", "error" in r, r)

        r = rpc(p, {"jsonrpc": "2.0", "id": 10, "method": "resources/templates/list"})
        templates = [t["uriTemplate"] for t in r["result"]["resourceTemplates"]]
        check("template listed", "ocs-kit://docs/{name}" in templates, templates)

        r = rpc(p, {"jsonrpc": "2.0", "id": 11, "method": "prompts/list"})
        names = {x["name"] for x in r["result"]["prompts"]}
        check("prompts listed", {"engineer_framing", "install_task", "handoff"} <= names, names)

        r = rpc(p, {"jsonrpc": "2.0", "id": 12, "method": "prompts/get",
                    "params": {"name": "engineer_framing", "arguments": {}}})
        msg = r["result"]["messages"][0]
        check("prompt renders as user message", msg["role"] == "user" and msg["content"]["type"] == "text")

        r = rpc(p, {"jsonrpc": "2.0", "id": 13, "method": "does/not/exist"})
        check("unknown method -> -32601", r["error"]["code"] == -32601, r)
    finally:
        p.stdin.close()
        try:
            p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            p.kill()

    print()
    if FAILS:
        print(f"{len(FAILS)} FAILED: {FAILS}")
        return 1
    print("all protocol checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
