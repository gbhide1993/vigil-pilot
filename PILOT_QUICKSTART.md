# Vigil Pilot Quickstart (3-Day Developer Trial)

Welcome to the **Vigil Operational Memory** pilot!  
Setup takes **~2 minutes** in **standard user space (no Administrator elevation required)** and requires no Python installation or source code checkout.

---

## Step 1: Download & Verify the Pilot Release (`v0.2.35` / Backend `0.9.5`)

1. Open **[Vigil Pilot Releases](https://github.com/gbhide1993/vigil-pilot/releases/latest)**.
2. Download **`vigil-backend.exe`** (`0.9.5`) and **`vigil-backend.exe.sha256`** into a user-writable folder on your machine (for example, `$HOME\Tools\Vigil\vigil-backend.exe`).
3. Verify the SHA256 checksum before running:
   ```powershell
   Get-FileHash .\vigil-backend.exe -Algorithm SHA256
   Get-Content .\vigil-backend.exe.sha256
   ```
4. *(Optional, for VS Code users)* Download **`vigil-ai-monitor-0.2.35.vsix`** (`v0.2.35`) and install it in VS Code:
   - Run: `code --install-extension vigil-ai-monitor-0.2.35.vsix`

---

## Step 2: Connect Your Coding Agents (One Command)

Open PowerShell in the folder where you saved `vigil-backend.exe` and run:

- `.\vigil-backend.exe --onboard`

**What this does automatically:**
* Detects installed MCP configs for **Claude Code**, **Antigravity**, **Cursor**, and **Windsurf**.
* Saves a timestamped `.bak` backup before modifying any config file.
* Registers Vigil's MCP server idempotently.

---

## Step 3: Start Vigil & Scope Your Repository

Start the local Vigil background service (listens on `http://127.0.0.1:7422`):

- `.\vigil-backend.exe`

*(If you installed the VS Code extension and opened your repo, Vigil starts and scopes your workspace automatically.)*

To scope a repository manually from a second PowerShell window:

    Invoke-RestMethod -Uri "http://127.0.0.1:7422/api/scopes" -Method Post -ContentType "application/json" -Body '{"path": "C:\\path\\to\\your\\project"}'

Verify your live brief anytime:

    Invoke-RestMethod -Uri "http://127.0.0.1:7422/mcp/brief?repo_root=C:/path/to/your/project"

---

## Step 4: Code Normally for 3 Days

Use your coding agents, terminals, and IDE normally:
* `EXT_EDITS:` warns your agent when files were modified outside its current session.
* `FAILED_CMDS:` surfaces recent non-zero test/build exit codes (auto-cleared on `exit 0`).
* `THRASH:` flags files rewritten 3+ times without a passing build/test run.
* `CO_CHANGES:` highlights paired files/tests seeded from your recent git history.

---

## Step 5: Share Your Privacy-Safe Day-3 Pilot Report

After 3 days, generate your anonymized pilot scorecard:

- `.\vigil-backend.exe --pilot-report`

**Privacy Guarantee:**
* Outputs **aggregate counts only** (`total_sessions`, `brief_deliveries`, `ext_edits_caught`, `failed_cmds_captured`, `edit_thrash_files_count`).
* Zero file paths, repo names, source code, or command strings are included.
* Paste the JSON output into a **[Pilot Scorecard Issue](https://github.com/gbhide1993/vigil-pilot/issues/new?template=pilot-report.md)** or reply directly to the Vigil team!

---

## Troubleshooting & Uninstall

* **Health check:** `Invoke-RestMethod http://127.0.0.1:7422/api/health`
* **Port `7422` already in use (`WinError 10048`):** Vigil is already running (for example, auto-started by the VS Code extension).
* **Restore original agent configs:** Replace the MCP config with its `.bak` backup file created during `--onboard`.
* **Remove local telemetry:** Delete `%LOCALAPPDATA%\V-LAW`.

