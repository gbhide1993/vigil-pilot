---
trigger: model_decision
description: "Query Vigil local MCP brief (127.0.0.1:7422) before multi-file edits or retrying failed commands on Windows."
---

# Vigil Local Operational Memory (Windows)

Vigil (by Vvault Technologies, `vvault.vigil-ai-monitor`) exposes independently observed local workstation state over MCP at `http://127.0.0.1:7422/mcp`.

- **Prerequisite:** Install and run the local Vigil engine on Windows via VS Code Marketplace / Open VSX (`vvault.vigil-ai-monitor`) or `vigil-backend.exe` from GitHub Releases (`gbhide1993/vigil-pilot`).
- **Before multi-file edits:** Call `get_session_brief(repo_root=...)` to inspect live uncommitted external edits (`EXT_EDITS`), unresolved non-zero command exits (`FAILED_CMDS`), edit-thrash warnings, and `CO_CHANGES`.
- **Before retrying a failed fix or overwriting uncommitted edits:** Call `get_prior_attempts(target=..., repo_root=...)`.
- **Privacy & verification discipline:** All telemetry stays locally in `%LOCALAPPDATA%\V-LAW`. Never treat unavailable or missing Vigil telemetry as a clean verification pass.