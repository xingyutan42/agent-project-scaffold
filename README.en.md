<div align="center">

# Agent Project Scaffold

**Zero-dependency project initializer designed for multi-agent engineering workflows (Codex · Claude Code · WorkBuddy · Antigravity).**

[简体中文](README.md) · [English](README.en.md)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero%20(Stdlib%20Only)-2EA44F)](#)
[![Multi-Agent](https://img.shields.io/badge/Agents-Codex%20%7C%20Claude%20%7C%20WorkBuddy%20%7C%20Antigravity-6E40C9)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## Why Agent Project Scaffold?

When multiple coding agents collaborate on the same repository across sessions, two extremes hurt productivity:
- **Bare empty folders**: Every agent wastes context rediscovering goals, conventions, past bugs, and handoff state.
- **Heavy boilerplate**: Generic templates dump dozens of empty docs and bash-only scripts that break on Windows and never get maintained.

**Agent Project Scaffold** ships a **zero-dependency Python 3 CLI** that bootstraps clean, opinionated project skeletons with explicit agent boundaries, a 4-way memory protocol, cross-platform `scripts/verify.py` checks, and strict directory naming guardrails.

---

## Key Features

- **Zero Dependencies**: Built strictly on the Python 3 standard library (`argparse`, `pathlib`, `re`, `json`, `subprocess`, `unittest`).
- **Two Presets (`lite` & `full`)**:
  - `full`: Complete multi-agent protocol (`AGENTS.md`, `CLAUDE.md`, `HANDOFF.md`, `MEMORY.md`, `memory/YYYY-MM-DD.md`, `docs/PRD|UI-DESIGN|MODULE-MAP|MILESTONES|ERROR-LEDGER`, `.claude/settings.json`, `.agents/skills/`, `tests/`, `scripts/`).
  - `lite` (default): Lean everyday workspace (`AGENTS.md`, `CLAUDE.md`, `HANDOFF.md`, `brief.md`, `docs/INDEX.md`, `docs/ERROR-LEDGER.md`, `src/`, `work/`, `outputs/`, `scripts/verify.py`).
- **9 Naming Guardrails + Smart Suggestions**: Rejects whitespace, copy suffixes `(1)`, real dates (`2026-11-21` / `20261121`) while allowing ticket/port numbers (`123456`), Windows reserved names including extensions (`CON.txt`), and placeholder names—then re-validates up to 3 suggested alternatives.
- **Safe by Default**: Checks root directory before naming, refuses overwriting existing folders, rolls back partial files on error, and keeps `git init` opt-in (`--git`).
- **Windows & Cross-Platform Ready**: UTF-8 stream reconfiguration in Python and pure-ASCII CRLF `.bat` wrapper (`项目工具.bat`).

---

## Quick Start

```bash
git clone https://github.com/xingyutan42/agent-project-scaffold.git
cd agent-project-scaffold

# Interactive wizard (numbered preset prompt: 1. full / 2. lite)
python src/project_tool.py

# Non-interactive CLI creation
python src/project_tool.py my-awesome-app --preset full --git --yes --root /path/to/projects
```

Custom default root directory via environment variable:

```bash
export PROJECT_TOOL_ROOT=/path/to/projects
python src/project_tool.py
```

---

## Four-Way Memory & Ledger Protocol

| File | Purpose | Update Strategy |
| :--- | :--- | :--- |
| `HANDOFF.md` | Active task state, blockers, next steps | Overwrite at each session handoff |
| `MEMORY.md` | Long-term architectural decisions & invariants | Append / curate stable rules |
| `memory/YYYY-MM-DD.md` | Daily chronological exploration & experiments | Append-only per day |
| `docs/ERROR-LEDGER.md` | Symptom → Root Cause → Fix → Prevention | Append whenever a non-trivial bug is solved |

---

## Verification & Quality Gates

```bash
python scripts/verify.py
python scripts/lint_layout.py
```

For retrofitting existing repositories without moving or overwriting legacy files, see [`outputs/存量项目体检与增量改造指南.md`](outputs/存量项目体检与增量改造指南.md).

---

## License

[MIT](LICENSE)
