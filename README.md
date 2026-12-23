# Vigil: Operational Memory for AI Coding Agents (Windows Pilot)

**Stop your coding agent from repeating failed fixes, overwriting uncommitted edits, or thrashing on the same file.**

Vigil runs locally on Windows (`127.0.0.1:7422`), observes real file edits and terminal exit codes at the OS level, and hands your agent (**Claude Code, Antigravity, Cursor, Windsurf, or VS Code**) a compact `<200`-token `<vigil_brief>` before it edits.

* **100% Local-First:** Telemetry stays in `%LOCALAPPDATA%\V-LAW\vlaw.db`. Zero project source code or `.env` values leave your machine.
* **Standalone Binary + Optional Python Stdio Bridge:** Run the Windows binary + VS Code extension directly, or connect stdio-only MCP clients via the zero-dependency Python 3 bridge ([`vigil_mcp_bridge.py`](./vigil_mcp_bridge.py)).

---

## Try It With Zero Risk (Before Touching Your Real Repo)

### Option 1: 10-Second Read-Only Repo Check (Zero `.exe`, Zero Installs)
Run this plain-text git command inside any local repository to see which files thrashed 3+ times in the last 7 days:

```powershell
git log --since="7 days ago" --name-only --pretty=format:"" |
  Where-Object { $_ -ne "" } |
  Group-Object |
  Where-Object { $_.Count -ge 3 } |
  Sort-Object Count -Descending |
  Select-Object -First 8 @{N="Edits_7d";E={$_.Count}}, @{N="File";E={$_.Name}}
```

### Option 2: 90-Second Isolated Sandbox Demo (Never Touches Your Real Code or Configs)
Download `vigil-backend.exe` from [Releases](https://github.com/gbhide1993/vigil-pilot/releases/latest), start it in one terminal, and run [`try-vigil-sandbox.ps1`](./try-vigil-sandbox.ps1) in a second terminal:

```powershell
.\try-vigil-sandbox.ps1
```

This creates a throwaway folder at `C:\Users\Public\agent-sandbox-demo`, simulates 3 external edits plus a failing test run, and prints the live `<vigil_brief>` right in your terminal without touching your real repos or MCP configs.

---

## MCP Stdio Bridge (vigil_mcp_bridge.py)

For MCP clients that require a stdio command rather than HTTP, [`vigil_mcp_bridge.py`](./vigil_mcp_bridge.py) provides a zero-dependency Python 3 stdio JSON-RPC 2.0 bridge (`2024-11-05`) exposing `vigil_brief`, `vigil_status`, and `vigil_verify` against the local Vigil HTTP service (`VIGIL_URL`).

```json
{
  "mcpServers": {
    "vigil": {
      "command": "python",
      "args": ["C:\\path\\to\\vigil-pilot\\vigil_mcp_bridge.py"],
      "env": {
        "VIGIL_URL": "http://127.0.0.1:7422"
      }
    }
  }
}
```

---

## Ready for the 3-Day Pilot?
1. **[2-Minute Setup (`PILOT_QUICKSTART.md`)](./PILOT_QUICKSTART.md):** Download `v0.1.0-pilot`, run `.\vigil-backend.exe --onboard`, and scope one repo.
2. **[Easy User Guide (`USER_GUIDE.md`)](./USER_GUIDE.md):** See what `EXT_EDITS`, `FAILED_CMDS`, `THRASH`, and `CO_CHANGES` look like day-to-day.
3. **[Download Binaries (`v0.1.0-pilot`)](https://github.com/gbhide1993/vigil-pilot/releases/latest):** Grab `vigil-backend.exe` and `vigil-ai-monitor-0.2.29.vsix`.
