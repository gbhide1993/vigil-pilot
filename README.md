# Vigil: Operational Memory for AI Coding Agents (Windows Pilot)

<p align="center">
  <img
    src="https://getvvault.com/assets/nvidia-inception-badge.png"
    alt="Member of the NVIDIA Inception program"
    height="44"
    style="background:#ffffff; padding:6px 10px; border-radius:6px;"
  />
</p>

**Stop your coding agent from repeating failed fixes, overwriting uncommitted edits, or thrashing on the same file.**

Vigil runs locally on Windows (`127.0.0.1:7422`), observes real file edits and terminal exit codes at the OS level, and hands your agent (**Claude Code, Antigravity, Cursor, Windsurf, or VS Code**) a compact `<200`-token `<vigil_brief>` before it edits.

* **100% Local-First & Standard User Space:** Runs as a normal unprivileged user process (**no Administrator elevation required**). Telemetry stays in `%LOCALAPPDATA%\V-LAW\vlaw.db`. Zero project source code or `.env` values leave your machine.
* **Current Release (`v0.2.35`):** Includes **`vigil-backend.exe` (`0.9.5`)** and **`vigil-ai-monitor-0.2.35.vsix` (`v0.2.35`)**, plus an optional zero-dependency Python 3 stdio bridge ([`vigil_mcp_bridge.py`](./vigil_mcp_bridge.py)).

Vvault Technologies is a member of the NVIDIA Inception program.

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

### Option 2: 90-Second Isolated Sandbox Demo (Standard User Space, Throwaway Folder, Zero Secrets)
1. **Download & verify `vigil-backend.exe` (`0.9.5`)** from [Release `v0.2.35`](https://github.com/gbhide1993/vigil-pilot/releases/latest) (along with `vigil-backend.exe.sha256`):

```powershell
Get-FileHash .\vigil-backend.exe -Algorithm SHA256
```

Verify the hash matches the `vigil-backend.exe.sha256` file from the release (`3ca29db49d538743c83935dad6328a2e912325f4e9f0e471022df2f89a9c85eb`).

2. **Start the backend in Terminal 1** (normal PowerShell window, **no admin elevation**):

```powershell
.\vigil-backend.exe
```

3. **Run the single-command sandbox script in Terminal 2** (inside your cloned `vigil-pilot` folder):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\try-vigil-sandbox.ps1
```

This creates a throwaway folder at `$env:TEMP\vigil-sandbox-demo` with dummy files and zero secrets, simulates 3 external edits plus a failing test run, and prints the live `<vigil_brief>` right in your terminal without touching your real repos or MCP configs. Pass `-Cleanup` to unscope and delete the throwaway folder automatically when done.

---

## MCP Stdio Bridge (vigil_mcp_bridge.py)

For MCP clients that require a stdio command rather than HTTP, [`vigil_mcp_bridge.py`](./vigil_mcp_bridge.py) provides a zero-dependency Python 3 stdio JSON-RPC 2.0 bridge (`2024-11-05`) that forwards `tools/list` and `tools/call` to `http://127.0.0.1:7422/mcp` (exposing all Vigil MCP tools including `vigil_get_roi_analytics`, `vigil_get_thrash_hotspots`, `vigil_get_timeline`, `get_session_brief`, `get_prior_attempts`, and `vigil_verify_outcome`), while keeping legacy shortcuts:
- `vigil_brief` -> `GET /mcp/brief` (`repo_root`, optional `session_id`, `record`)
- `vigil_status` -> `GET /api/health`
- `vigil_verify` -> `POST /mcp/verify-outcome` (when `repo_root` is provided) or `GET /api/evidence/chain/verify` (when omitted)

against the local Vigil HTTP service (`VIGIL_URL`, default `http://127.0.0.1:7422`).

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

## 5 Copy-Paste Analysis Prompts for Your AI Agent

Ask any connected MCP client (**Claude Desktop, Claude Code, Antigravity, Cursor, or Windsurf**) any of these prompts directly:

1. **Weekly/Monthly ROI & Rework Summary** (`vigil_get_roi_analytics`):
   > "Call `vigil_get_roi_analytics` for this repo and summarize estimated hours, tokens, and USD saved, external edits caught, failed command loops, and agent failure rates."
2. **Fragile-Module & Thrash Hotspot Audit** (`vigil_get_thrash_hotspots`):
   > "Call `vigil_get_thrash_hotspots` for this repo, list the most thrashed files with co-changed files and top failing commands, and recommend where to add tests or refactor."
3. **Daily Standup / Incident Timeline** (`vigil_get_timeline`):
   > "Call `vigil_get_timeline` for the last 24 hours and generate a concise standup summary of file edits, failing runs, and recoveries in chronological order."
4. **Pre-PR Independent Verification** (`vigil_verify_outcome` / `get_session_brief`):
   > "Before I open a PR, call `get_session_brief` and `vigil_verify_outcome` for this repo to confirm there are no unresolved command failures, stale external edits, or watcher coverage gaps."
5. **Root-Cause History Before Editing a Tricky File** (`get_prior_attempts`):
   > "Before modifying `<path/to/file>`, call `get_prior_attempts` on it to check recent edit-thrash signals and correlated failing commands so we do not repeat a failed fix."

---

## Ready for the 3-Day Pilot?
1. **[2-Minute Setup (`PILOT_QUICKSTART.md`)](./PILOT_QUICKSTART.md):** Download `v0.2.35` (`0.9.5` backend), verify SHA256, run `.\vigil-backend.exe --onboard` in standard user space, and scope one repo.
2. **[Easy User Guide (`USER_GUIDE.md`)](./USER_GUIDE.md):** See what `EXT_EDITS`, `FAILED_CMDS`, `THRASH`, and `CO_CHANGES` look like day-to-day.
3. **[Download Binaries (`v0.2.35`)](https://github.com/gbhide1993/vigil-pilot/releases/latest):** Grab `vigil-backend.exe` (`0.9.5`), `vigil-backend.exe.sha256`, and `vigil-ai-monitor-0.2.35.vsix` (`v0.2.35`).
