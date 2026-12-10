# Vigil — Operational Memory for AI Coding Agents (Pilot)

**Stop your coding agent from repeating failed fixes, overwriting your uncommitted edits, or thrashing on the same file.**

Vigil runs quietly on Windows (127.0.0.1:7422), observes real file edits and terminal exit codes at the OS level, and hands your agent (**Claude Code, Antigravity, Cursor, Windsurf, or VS Code**) a compact **<200-token operational brief** right before it acts.

* **2-Minute Setup:** Standalone `vigil-backend.exe` + VS Code extension (no Python setup or source code needed).
* **100% Local-First:** All telemetry stays in `%LOCALAPPDATA%\V-LAW\vlaw.db`. Zero source code or `.env` values leave your machine.

---

### Start Here
1. **[2-Minute Setup (PILOT_QUICKSTART.md)](./PILOT_QUICKSTART.md)** — Download `v0.1.0-pilot`, run `--onboard`, and scope your repo.
2. **[Easy User Guide (USER_GUIDE.md)](./USER_GUIDE.md)** — See what Vigil shows your agent, what each warning means, and how to verify it in 10 seconds.
3. **[Download Binaries (0.1.0-pilot)](https://github.com/gbhide1993/vigil-pilot/releases/latest)** — Grab `vigil-backend.exe` and `vigil-ai-monitor-0.2.27.vsix`.
