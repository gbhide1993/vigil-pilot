# Vigil Easy User Guide (How It Works Day-to-Day)

Once you complete the 2-minute setup in **[PILOT_QUICKSTART.md](./PILOT_QUICKSTART.md)**, you do not need to learn any new commands or change how you code. Vigil works silently in the background.

---

## 1. What Your Coding Agent Sees Automatically

Whenever your agent (**Claude Code, Antigravity, Cursor, or Windsurf**) starts a task or checks workspace context via MCP, Vigil hands it a compact `<vigil_brief>` like this:

    <vigil_brief>
    EXT_EDITS: src/auth/session.py (modified 4m ago outside this agent session)
    FAILED_CMDS: pytest tests/test_auth.py -> exit 1 (2m ago)
    THRASH: src/api/routes.py edited 4x in 25m without a passing test run
    CO_CHANGES: tests/test_session.py (co-edited in 80% of recent commits)
    </vigil_brief>

### What Each Line Means in Plain English
* **`EXT_EDITS` (Stale-File Protection):** Someone or something outside the current agent session (your manual save in VS Code, a second terminal, or `git pull`) changed this file. Your agent reads the fresh file instead of overwriting your work.
* **`FAILED_CMDS` (Broken-Build Memory):** A test, build, or linter command recently failed on your machine. Your agent sees the exact failing command so it does not repeat a broken approach—and Vigil automatically clears this warning the moment that command exits `0`.
* **`THRASH` (Loop Detector):** A file has been rewritten 3+ times without a green build/test pass. This nudges the agent to step back and inspect the root cause instead of spinning in circles.
* **`CO_CHANGES` (Paired-File Hints):** Seeded from your last 50 git commits on Day 1—reminds your agent which test or config files usually need updating alongside the file it is editing.

---

## 2. Three 10-Second Ways to Verify Vigil Is Working

1. **In VS Code (Visual Sidebar):**
   Open the **Vigil Operational Memory** panel in the left Activity Bar to see live watched files, recent failed commands, and active warnings at a glance.
2. **In PowerShell (Live Brief Check):**
   Run:

       Invoke-RestMethod "http://127.0.0.1:7422/mcp/brief?repo_root=C:/path/to/your/project"

3. **Inside Your Coding Agent:**
   Ask Claude Code, Cursor, or Antigravity:
   *"Check the Vigil operational brief for this repo before editing."*

---

## 3. Privacy & Safety at a Glance

| What Vigil Captures | What Vigil NEVER Captures or Uploads |
| :--- | :--- |
| File paths inside your scoped repo, timestamps, operation type | File contents or source code snippets |
| Terminal command exit codes (`0` vs non-zero) | `.env` files, API keys, or secret values |
| Aggregate session & brief counts for `--pilot-report` | Cloud telemetry (everything stays in `%LOCALAPPDATA%\V-LAW`) |

* **Safe Config Backups:** Running `.\vigil-backend.exe --onboard` always creates a `.bak` copy of your agent's MCP config file before making changes.

---

## 4. Day-3 Wrap-Up (60 Seconds)

After 3 days of normal coding, run:

    .\vigil-backend.exe --pilot-report

Copy the anonymized JSON output (zero file paths or code) and paste it into a **[Pilot Report Issue](https://github.com/gbhide1993/vigil-pilot/issues/new?template=pilot-report.md)** along with 2–3 lines on what helped or felt noisy!
