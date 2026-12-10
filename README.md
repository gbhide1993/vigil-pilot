# Vigil — Operational Memory Pilot (Windows 10/11)

**Vigil** is a local-first operational memory and verification layer for AI coding agents (**Claude Code, Antigravity, Cursor, Windsurf, and VS Code**).

Vigil observes real file mutations and terminal exit codes at the OS level and delivers a compact `<200`-token `<vigil_brief>` before your coding agent acts—preventing repeated failed fixes, stale-file overwrites, and cross-session "agent amnesia."

* **100% Local-First:** Telemetry stays in `%LOCALAPPDATA%\V-LAW\vlaw.db`. No source code, `.env` values, or file contents are ever uploaded.
* **No Python Environment Required:** Distributed as a standalone Windows binary + VS Code extension.

👉 **Get started in 2 minutes:** Read **[PILOT_QUICKSTART.md](./PILOT_QUICKSTART.md)** and download the latest binaries from **[Releases](https://github.com/gbhide1993/vigil-pilot/releases)**.
