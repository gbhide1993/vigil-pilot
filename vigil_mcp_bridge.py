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

LEGACY_TOOLS = [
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

# Offline fallback definitions for core & analytics tools exposed by /mcp so
# stdio MCP clients (Claude Desktop, Cursor, Windsurf, Glama) can still discover
# them even if the local Vigil service is not running yet.
FALLBACK_MCP_TOOLS = [
    {
        "name": "get_session_brief",
        "description": (
            "Returns Vigil's deterministic operational brief (<200 tokens) for the current "
            "or specified session: recent external file edits, unresolved non-zero command "
            "exits, heuristic thrash warnings, and watcher coverage gaps."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": "Optional repository/workspace root path to scope the brief.",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional current session ID to exclude its own edits.",
                },
            },
        },
    },
    {
        "name": "get_prior_attempts",
        "description": (
            "Returns prior file modifications, edit-thrash count, and correlated failing "
            "command runs for a target file (relative path or filename)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "target": {
                    "type": "string",
                    "description": "Target file path or filename to inspect prior attempts for.",
                },
                "repo_root": {
                    "type": "string",
                    "description": "Optional repository/workspace root path to scope the lookup.",
                },
                "session_id": {
                    "type": "string",
                    "description": "Optional active session ID (excludes co-changed files already edited in this session).",
                },
            },
            "required": ["target"],
        },
    },
    {
        "name": "vigil_verify_outcome",
        "description": (
            "Returns a portable, strictly bounded verification evidence contract "
            "separating confirmed observations from watcher coverage gaps."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": "Repository root path.",
                },
                "invocation_id": {
                    "type": "string",
                    "description": "Optional caller invocation identifier.",
                },
                "target_paths": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional relative file paths to scope file observations.",
                },
                "since_ts": {
                    "type": "number",
                    "description": "Optional start Unix timestamp.",
                },
                "until_ts": {
                    "type": "number",
                    "description": "Optional end Unix timestamp.",
                },
            },
            "required": ["repo_root"],
        },
    },
    {
        "name": "vigil_get_roi_analytics",
        "description": (
            "Read-only, metadata-only OS-verified ROI and rework-prevention analytics. "
            "Returns estimated hours, USD, and tokens saved, external edits caught, "
            "failed commands, and thrash events. Free tier clamps to 7d and 1 repo; "
            "Pro/Enterprise unlocks 30d/90d, multi-repo rollups, WoW deltas, and agent failure rates."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": "Optional repository root path. Omit or pass 'all' for multi-repo rollup on Pro/Enterprise.",
                },
                "window": {
                    "type": "string",
                    "default": "7d",
                    "enum": ["7d", "30d", "90d"],
                    "description": "Lookback window ('7d' on Free; '7d', '30d', or '90d' on Pro/Enterprise).",
                },
            },
        },
    },
    {
        "name": "vigil_get_thrash_hotspots",
        "description": (
            "Read-only, metadata-only ranking of the most fragile/thrashed source modules "
            "(filtering out build/log/map noise). Free tier clamps to <=7 days, <=3 hotspots, "
            "1 repo; Pro/Enterprise unlocks <=90 days, <=25 hotspots, multi-repo, co-changed "
            "files, and top failing commands."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": "Optional repository root path. Omit or pass 'all' for multi-repo hotspots on Pro/Enterprise.",
                },
                "days": {
                    "type": "integer",
                    "default": 7,
                    "description": "Lookback window in days (clamped to <=7 on Free; <=90 on Pro/Enterprise).",
                },
                "limit": {
                    "type": "integer",
                    "default": 10,
                    "description": "Maximum hotspots to return (clamped to <=3 on Free; <=25 on Pro/Enterprise).",
                },
            },
        },
    },
    {
        "name": "vigil_get_timeline",
        "description": (
            "Read-only, metadata-only chronological timeline of OS-verified file events and "
            "redacted command runs for standups, PR verification, and post-mortems. Free tier "
            "clamps to <=24h and 1 repo; Pro/Enterprise unlocks <=720h (30 days) across all watched repos."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "repo_root": {
                    "type": "string",
                    "description": "Optional repository root path. Omit or pass 'all' for all watched repos on Pro/Enterprise.",
                },
                "since_hours": {
                    "type": "integer",
                    "default": 24,
                    "description": "Lookback window in hours (clamped to <=24 on Free; <=720 on Pro/Enterprise).",
                },
                "limit": {
                    "type": "integer",
                    "default": 50,
                    "description": "Maximum chronological events to return (1..200, default 50).",
                },
            },
        },
    },
]

TOOLS = FALLBACK_MCP_TOOLS + LEGACY_TOOLS
LEGACY_TOOL_NAMES = {tool["name"] for tool in LEGACY_TOOLS}


def get_vigil_url():
    """Return configured Vigil base URL without a trailing slash or /mcp suffix."""
    url = os.environ.get("VIGIL_URL", DEFAULT_VIGIL_URL).strip().rstrip("/")
    if url.endswith("/mcp"):
        url = url[:-4]
    return url or DEFAULT_VIGIL_URL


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


def _offline_error_payload(base_url, reason):
    """Build a consistent actionable error payload when Vigil is unreachable."""
    return {
        "error": f"Cannot connect to Vigil at {base_url}: {reason}",
        "hint": (
            f"Ensure the local Vigil service is running at {base_url} "
            "(for example, start vigil-backend.exe or the Vigil VS Code extension)."
        ),
    }


def _parse_sse_json(raw):
    """Extract the last JSON object from an SSE event stream payload."""
    last_parsed = None
    for line in raw.splitlines():
        if not line.startswith("data:"):
            continue
        candidate = line[5:].strip()
        if not candidate:
            continue
        try:
            last_parsed = json.loads(candidate)
        except json.JSONDecodeError:
            continue
    return last_parsed


def _send_http_request(method, path, body=None, accept="application/json"):
    """Send an HTTP request to the local Vigil server and return (payload, is_error)."""
    base_url = get_vigil_url()
    url = f"{base_url}{path}"
    data = None
    headers = {"Accept": accept}

    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SECONDS) as resp:
            raw = resp.read().decode("utf-8", errors="replace").strip()
            if not raw:
                return {"status": resp.status, "ok": True}, False
            content_type = resp.headers.get("Content-Type", "")
            if "text/event-stream" in content_type:
                parsed = _parse_sse_json(raw)
                if parsed is not None:
                    return parsed, False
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
        return _offline_error_payload(base_url, exc.reason), True
    except OSError as exc:
        return _offline_error_payload(base_url, exc), True


def call_vigil_api(method, path, body=None):
    """Send a REST HTTP request to the local Vigil server."""
    return _send_http_request(method, path, body=body, accept="application/json")


def forward_mcp_rpc(method, params=None, req_id=1):
    """Forward a JSON-RPC 2.0 MCP request to POST /mcp on the local Vigil server."""
    rpc_payload = {
        "jsonrpc": "2.0",
        "id": 1 if req_id is None else req_id,
        "method": method,
        "params": params if isinstance(params, dict) else {},
    }
    data, is_err = _send_http_request(
        "POST",
        "/mcp",
        body=rpc_payload,
        accept="application/json, text/event-stream",
    )
    if is_err:
        return data, True
    if not isinstance(data, dict) or ("result" not in data and "error" not in data):
        return {
            "error": "Unexpected response from Vigil /mcp endpoint",
            "detail": data,
        }, True
    return data, False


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

    if name not in LEGACY_TOOL_NAMES:
        result, rpc_error = _dispatch_forwarded_tool_call(name, args)
        if result is not None:
            return result
        return tool_result(rpc_error, is_error=True)

    return None


def _dispatch_forwarded_tool_call(tool_name, arguments, req_id=1):
    """Forward tools/call to /mcp and return (mcp_result, jsonrpc_error)."""
    resp, is_err = forward_mcp_rpc(
        "tools/call",
        {"name": tool_name, "arguments": arguments},
        req_id=req_id,
    )
    if is_err:
        return tool_result(resp, is_error=True), None
    if "result" in resp:
        return resp["result"], None
    if "error" in resp and isinstance(resp["error"], dict):
        return None, resp["error"]
    return (
        tool_result(
            {"error": "Unexpected response from Vigil /mcp endpoint", "detail": resp},
            is_error=True,
        ),
        None,
    )


def handle_tools_list(req_id, params):
    """Discover tools via POST /mcp with a static fallback when Vigil is offline."""
    resp, is_err = forward_mcp_rpc(
        "tools/list",
        params if isinstance(params, dict) else {},
        req_id=req_id,
    )
    if (
        not is_err
        and isinstance(resp.get("result"), dict)
        and isinstance(resp["result"].get("tools"), list)
    ):
        remote_tools = resp["result"]["tools"]
        seen = {
            t.get("name")
            for t in remote_tools
            if isinstance(t, dict) and isinstance(t.get("name"), str)
        }
        merged = list(remote_tools) + [
            tool for tool in LEGACY_TOOLS if tool["name"] not in seen
        ]
        return json_rpc_response(req_id, {"tools": merged})

    return json_rpc_response(req_id, {"tools": TOOLS})


def handle_request(msg):
    """Process one parsed JSON-RPC 2.0 message and return a response dict or None."""
    if not isinstance(msg, dict):
        return json_rpc_error(None, -32600, "Invalid Request")

    # JSON-RPC 2.0 notifications have no 'id' and must not receive a response.
    if "id" not in msg:
        return None

    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params")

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
                    "version": "0.2.0",
                },
            },
        )

    if method == "ping":
        return json_rpc_response(req_id, {})

    if method == "tools/list":
        if params is not None and not isinstance(params, dict):
            return json_rpc_error(req_id, -32602, "Invalid params")
        return handle_tools_list(req_id, params or {})

    if method == "tools/call":
        if not isinstance(params, dict):
            return json_rpc_error(req_id, -32602, "Invalid params")
        tool_name = params.get("name")
        if not isinstance(tool_name, str) or not tool_name:
            return json_rpc_error(req_id, -32602, "Invalid params: missing tool name")
        arguments = params.get("arguments")
        if arguments is not None and not isinstance(arguments, dict):
            return json_rpc_error(
                req_id, -32602, "Invalid params: arguments must be an object"
            )
        if tool_name in LEGACY_TOOL_NAMES:
            return json_rpc_response(req_id, handle_tool_call(tool_name, arguments or {}))

        result, rpc_error = _dispatch_forwarded_tool_call(
            tool_name, arguments or {}, req_id=req_id
        )
        if rpc_error is not None:
            return {"jsonrpc": "2.0", "id": req_id, "error": rpc_error}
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
