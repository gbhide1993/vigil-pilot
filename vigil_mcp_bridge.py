#!/usr/bin/env python3
"""Zero-dependency MCP stdio JSON-RPC 2.0 bridge for local Vigil HTTP API."""

import json
import os
import sys
import urllib.error
import urllib.request

PROTOCOL_VERSION = "2024-11-05"
DEFAULT_VIGIL_URL = "http://127.0.0.1:7422"
REQUEST_TIMEOUT_SECONDS = 10

TOOLS = [
    {
        "name": "vigil_brief",
        "description": "Get the Vigil operational brief for a repository (POST /api/v1/brief).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_path": {
                    "type": "string",
                    "description": "Path to the target repository.",
                },
                "files": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional list of file paths to include in the brief.",
                },
            },
            "required": ["repo_path"],
        },
    },
    {
        "name": "vigil_status",
        "description": "Get local Vigil service status (GET /api/v1/status).",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "vigil_verify",
        "description": "Verify a Vigil bundle or workspace state (POST /api/v1/verify).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "bundle_path": {
                    "type": "string",
                    "description": "Optional path to a verification bundle.",
                },
            },
        },
    },
]


def get_vigil_url():
    """Return configured Vigil base URL without a trailing slash."""
    url = os.environ.get("VIGIL_URL", DEFAULT_VIGIL_URL).strip()
    return (url or DEFAULT_VIGIL_URL).rstrip("/")


def json_rpc_response(req_id, result):
    """Build a JSON-RPC 2.0 success response."""
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def json_rpc_error(req_id, code, message):
    """Build a JSON-RPC 2.0 error response."""
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": code, "message": message},
    }


def tool_result(payload, is_error=False):
    """Format an MCP tool result containing clean JSON text."""
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(payload, indent=2),
            }
        ],
        "isError": is_error,
    }


def call_vigil_api(method, path, body=None):
    """Send an HTTP request to the local Vigil server and return (payload, is_error)."""
    base_url = get_vigil_url()
    url = f"{base_url}{path}"
    data = None
    headers = {"Accept": "application/json"}

    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
            if not raw:
                return {"status": resp.status, "ok": True}, False
            try:
                return json.loads(raw), False
            except json.JSONDecodeError:
                return {"status": resp.status, "body": raw}, False
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace").strip()
        detail = raw
        if raw:
            try:
                detail = json.loads(raw)
            except json.JSONDecodeError:
                pass
        return {
            "error": f"Vigil API returned HTTP {exc.code}",
            "url": url,
            "detail": detail,
        }, True
    except urllib.error.URLError as exc:
        return {
            "error": f"Cannot connect to Vigil at {base_url}: {exc.reason}",
            "hint": (
                f"Ensure the local Vigil service is running at {base_url} "
                "(for example, start vigil-backend.exe or the Vigil VS Code extension)."
            ),
        }, True


def handle_tool_call(name, arguments):
    """Dispatch an MCP tools/call invocation to the corresponding Vigil endpoint."""
    args = arguments if isinstance(arguments, dict) else {}

    if name == "vigil_brief":
        repo_path = args.get("repo_path")
        if not isinstance(repo_path, str) or not repo_path.strip():
            return tool_result(
                {"error": "Missing or invalid required argument: repo_path"},
                is_error=True,
            )
        payload = {"repo_path": repo_path}
        if "files" in args and args["files"] is not None:
            if not isinstance(args["files"], list):
                return tool_result(
                    {"error": "Invalid argument: files must be an array of strings"},
                    is_error=True,
                )
            payload["files"] = args["files"]
        data, is_err = call_vigil_api("POST", "/api/v1/brief", payload)
        return tool_result(data, is_error=is_err)

    if name == "vigil_status":
        data, is_err = call_vigil_api("GET", "/api/v1/status")
        return tool_result(data, is_error=is_err)

    if name == "vigil_verify":
        payload = {}
        if "bundle_path" in args and args["bundle_path"] is not None:
            if not isinstance(args["bundle_path"], str):
                return tool_result(
                    {"error": "Invalid argument: bundle_path must be a string"},
                    is_error=True,
                )
            payload["bundle_path"] = args["bundle_path"]
        data, is_err = call_vigil_api("POST", "/api/v1/verify", payload)
        return tool_result(data, is_error=is_err)

    return None


def handle_request(msg):
    """Process one parsed JSON-RPC 2.0 message and return a response dict or None."""
    if not isinstance(msg, dict):
        return json_rpc_error(None, -32600, "Invalid Request")

    # JSON-RPC 2.0 notifications have no 'id' and must not receive a response.
    if "id" not in msg:
        return None

    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if not isinstance(method, str):
        return json_rpc_error(req_id, -32600, "Invalid Request: missing method")

    if method == "initialize":
        return json_rpc_response(
            req_id,
            {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "vigil-mcp-bridge",
                    "version": "0.1.0",
                },
            },
        )

    if method == "ping":
        return json_rpc_response(req_id, {})

    if method == "tools/list":
        return json_rpc_response(req_id, {"tools": TOOLS})

    if method == "tools/call":
        if not isinstance(params, dict):
            return json_rpc_error(req_id, -32602, "Invalid params")
        tool_name = params.get("name")
        if not isinstance(tool_name, str) or not tool_name:
            return json_rpc_error(req_id, -32602, "Invalid params: missing tool name")
        result = handle_tool_call(tool_name, params.get("arguments"))
        if result is None:
            return json_rpc_error(req_id, -32602, f"Unknown tool: {tool_name}")
        return json_rpc_response(req_id, result)

    return json_rpc_error(req_id, -32601, f"Method not found: {method}")


def write_message(msg):
    """Write a single JSON-RPC message line to stdout and flush."""
    sys.stdout.write(json.dumps(msg, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def main():
    """Run the stdio JSON-RPC 2.0 event loop."""
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        try:
            msg = json.loads(stripped)
        except json.JSONDecodeError:
            write_message(json_rpc_error(None, -32700, "Parse error"))
            continue

        response = handle_request(msg)
        if response is not None:
            write_message(response)


if __name__ == "__main__":
    main()
