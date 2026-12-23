#!/usr/bin/env python3
"""Zero-dependency MCP stdio JSON-RPC 2.0 bridge for local Vigil HTTP API."""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

PROTOCOL_VERSION = "2024-11-05"
DEFAULT_VIGIL_URL = "http://127.0.0.1:7422"
REQUEST_TIMEOUT_SECONDS = 10

TOOLS = [
    {
        "name": "vigil_brief",
        "description": "Get the Vigil operational brief for a repository (GET /mcp/brief).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": "Repository/workspace root path to scope the brief.",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional current session ID to exclude its own edits.",
                },
                "record": {
                    "type": "boolean",
                    "description": "Whether to record brief delivery metrics (default true).",
                },
            },
            "required": ["repo_root"],
        },
    },
    {
        "name": "vigil_status",
        "description": "Get local Vigil service health and watcher status (GET /api/health).",
        "inputSchema": {
            "type": "object",
            "properties": {},
        },
    },
    {
        "name": "vigil_verify",
        "description": (
            "Verify workspace outcome observations for a repository (POST /mcp/verify-outcome) "
            "or, when repo_root is omitted, verify local evidence hash chain integrity "
            "(GET /api/evidence/chain/verify)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": (
                        "Repository root path for POST /mcp/verify-outcome. "
                        "Omit to run GET /api/evidence/chain/verify."
                    ),
                },
                "invocation_id": {
                    "type": "string",
                    "description": "Optional caller invocation identifier (used with repo_root).",
                },
                "target_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional relative file paths to scope observations (used with repo_root).",
                },
                "since_ts": {
                    "type": "number",
                    "description": "Optional start Unix timestamp (used with repo_root).",
                },
                "until_ts": {
                    "type": "number",
                    "description": "Optional end Unix timestamp (used with repo_root).",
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


def _is_number(value):
    """Return True for int/float values, excluding booleans."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def handle_tool_call(name, arguments):
    """Dispatch an MCP tools/call invocation to the corresponding Vigil endpoint."""
    args = arguments if isinstance(arguments, dict) else {}

    if name == "vigil_brief":
        repo_root = args.get("repo_root")
        if not isinstance(repo_root, str) or not repo_root.strip():
            return tool_result(
                {"error": "Missing or invalid required argument: repo_root"},
                is_error=True,
            )
        query = {"repo_root": repo_root}
        if "session_id" in args and args["session_id"] is not None:
            if not isinstance(args["session_id"], str):
                return tool_result(
                    {"error": "Invalid argument: session_id must be a string"},
                    is_error=True,
                )
            if args["session_id"].strip():
                query["session_id"] = args["session_id"]
        if "record" in args and args["record"] is not None:
            if not isinstance(args["record"], bool):
                return tool_result(
                    {"error": "Invalid argument: record must be a boolean"},
                    is_error=True,
                )
            query["record"] = "true" if args["record"] else "false"
        encoded = urllib.parse.urlencode(query)
        data, is_err = call_vigil_api("GET", f"/mcp/brief?{encoded}")
        return tool_result(data, is_error=is_err)

    if name == "vigil_status":
        data, is_err = call_vigil_api("GET", "/api/health")
        return tool_result(data, is_error=is_err)

    if name == "vigil_verify":
        repo_root = args.get("repo_root")
        if repo_root is None:
            outcome_keys = [
                key for key in ("invocation_id", "target_paths", "since_ts", "until_ts")
                if args.get(key) is not None
            ]
            if outcome_keys:
                return tool_result(
                    {
                        "error": (
                            "Missing required argument: repo_root is required when passing "
                            + ", ".join(outcome_keys)
                        )
                    },
                    is_error=True,
                )
            data, is_err = call_vigil_api("GET", "/api/evidence/chain/verify")
            return tool_result(data, is_error=is_err)

        if not isinstance(repo_root, str) or not repo_root.strip():
            return tool_result(
                {"error": "Invalid argument: repo_root must be a non-empty string"},
                is_error=True,
            )
        payload = {"repo_root": repo_root}
        if "invocation_id" in args and args["invocation_id"] is not None:
            if not isinstance(args["invocation_id"], str):
                return tool_result(
                    {"error": "Invalid argument: invocation_id must be a string"},
                    is_error=True,
                )
            payload["invocation_id"] = args["invocation_id"]
        if "target_paths" in args and args["target_paths"] is not None:
            if not isinstance(args["target_paths"], list) or not all(
                isinstance(item, str) for item in args["target_paths"]
            ):
                return tool_result(
                    {"error": "Invalid argument: target_paths must be an array of strings"},
                    is_error=True,
                )
            payload["target_paths"] = args["target_paths"]
        for ts_key in ("since_ts", "until_ts"):
            if ts_key in args and args[ts_key] is not None:
                if not _is_number(args[ts_key]):
                    return tool_result(
                        {"error": f"Invalid argument: {ts_key} must be a number"},
                        is_error=True,
                    )
                payload[ts_key] = args[ts_key]

        data, is_err = call_vigil_api("POST", "/mcp/verify-outcome", payload)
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
