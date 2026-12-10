# Vigil — Operational Memory for AI Coding Agents (Pilot)

**Stop your coding agent from repeating failed fixes, overwriting your uncommitted edits, or thrashing on the same file.**

Vigil runs quietly on Windows (`127.0.0.1:7422`), observes real file edits and terminal exit codes at the OS level, and hands your agent (**Claude Code, Antigravity, Cursor, Windsurf, or VS Code**) a compact **<200-token operational brief** right before it acts.

---

## Quick Start (2 Minutes)

1. **Download:** Grab `vigil-backend.exe` and `vigil-ai-monitor-0.2.27.vsix` from **[Releases (0.1.0-pilot)](https://github.com/gbhide1993/vigil-pilot/releases/latest)**.
2. **Connect Agents:** Run `.\vigil-backend.exe --onboard` (auto-detects Claude Code, Antigravity, Cursor, and Windsurf with `.bak` backups).
3. **Start & Scope:** Run `.\vigil-backend.exe` (or install the `.vsix` in VS Code—it auto-starts and scopes your workspace).

*(Full step-by-step instructions: **[PILOT_QUICKSTART.md](./PILOT_QUICKSTART.md)**)*

---

## Visual Cheat Sheet: What Your Agent Sees

Before your coding agent edits files or runs commands, Vigil injects a compact `<vigil_brief>` like this:

    <vigil_brief>
    EXT_EDITS: src/auth/session.py (modified 4m ago outside this agent session)
    FAILED_CMDS: pytest tests/test_auth.py -> exit 1 (2m ago)
    THRASH: src/api/routes.py edited 4x in 25m without a passing test run
    CO_CHANGES: tests/test_session.py (co-edited in 80% of recent commits)
    </vigil_brief>

| Signal | What It Means in Plain English | How It Saves You Rework |
| :--- | :--- | :--- |
| **`EXT_EDITS`** | File changed outside this agent session (IDE save, parallel terminal, `git pull`) | Stops your agent from blindly overwriting your uncommitted work |
| **`FAILED_CMDS`** | Recent test, build, or lint command exited non-zero (auto-clears on `exit 0`) | Prevents the next session from retrying the exact same broken fix |
| **`THRASH`** | File rewritten 3+ times without a green test/build pass | Nudges the agent to pause and inspect root cause instead of looping |
| **`CO_CHANGES`** | Files/tests historically edited together (seeded from last 50 git commits) | Reminds the agent which companion tests or configs to update |

---

## Verify Vigil in 10 Seconds

* **VS Code Sidebar:** Open the **Vigil Operational Memory** panel in the left Activity Bar.
* **PowerShell Check:** Run `Invoke-RestMethod "http://127.0.0.1:7422/mcp/brief?repo_root=C:/path/to/your/project"`
* **Ask Your Agent:** *"Check the Vigil operational brief for this repo before editing."*

---

## Privacy & Safety at a Glance

| Captured Locally (`%LOCALAPPDATA%\V-LAW`) | Never Captured or Uploaded |
| :--- | :--- |
| Scoped file paths, timestamps, operation type | Source code or file contents |
| Command exit codes (`0` vs non-zero) | `.env` files, API keys, or secrets |
| Aggregate counts for `--pilot-report` | Cloud telemetry (100% local SQLite) |

---

## Day-3 Pilot Scorecard (60 Seconds)

After 3 days of normal coding, run `.\vigil-backend.exe --pilot-report` and paste the anonymized JSON (zero paths or code) into a **[Day-3 Pilot Report Issue](https://github.com/gbhide1993/vigil-pilot/issues/new?template=pilot-report.md)**.
