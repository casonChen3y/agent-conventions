<p align="center">
  <img src="https://img.shields.io/badge/Platform-6%20AI%20Agents-blue?style=for-the-badge" alt="6 Platforms">
  <img src="https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">
  <img src="https://img.shields.io/badge/Status-Active-brightgreen?style=for-the-badge" alt="Active">
</p>

<h1 align="center">🔗 Agent Conventions</h1>
<p align="center"><strong>Write Once, Sync Everywhere — 一套规范，六大 AI 编程助手同步</strong></p>
<p align="center">
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-supported-platforms">Platforms</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-usage">Usage</a> •
  <a href="#-why-this-matters">Why</a>
</p>

---

## 🎯 The Problem

You use **multiple AI coding agents** — Claude Code, TRAE, Cursor, CodeBuddy, Codex, Kiro. Each has its own:

- **Rules directory** (`.claude/rules/`, `.trae/rules/`, `.cursor/rules/`, `.codebuddy/rules/`, `.codex/rules/`, `.kiro/steering/`)
- **Skills directory** (`.claude/skills/`, `.trae/skills/`, etc.)
- **Commands directory** (`.claude/commands/`, `.trae/commands/`, `.kiro/agents/`)
- **Root config file** (`CLAUDE.md`, `AGENTS.md`, `CODEBUDDY.md`)
- **Different YAML front matter formats** (different field names, different conventions)

**Result:** Duplicated effort, inconsistent behavior, and maintenance hell across 6+ agents.

## ✅ The Solution

**Agent Conventions** — a single Python script that syncs your rules, skills, and commands from one source directory to **all 6 AI coding agents** simultaneously, with automatic format conversion.

```
   _rules-source/          ← ✏️  You edit only here
   ├── rules/
   ├── skills/
   └── commands/
          │
          ▼  python agent-conventions.py
          │
   ┌──────┼──────┬──────┬──────┬──────┬──────┐
   ▼      ▼      ▼      ▼      ▼      ▼      ▼
.claude .trae .cursor .codebuddy .codex .kiro
 (auto-generated — never edit by hand)
```

## 🚀 Quick Start

```bash
# 1. Clone this repo
git clone https://github.com/casonChen3y/agent-conventions.git
cd agent-conventions

# 2. Initialize your source directory
python agent-conventions.py --init

# 3. Edit your rules/skills/commands in _rules-source/

# 4. Sync to all 6 platforms
python agent-conventions.py

# Done! All agents now share the same conventions.
```

### As a Claude Code Command

```bash
# Copy the command to your project
cp .claude/commands/agent-sync.md .claude/commands/

# Then just type in Claude Code:
/agent-sync
```

## 📋 Supported Platforms

| Platform | Rules | Skills | Commands | Root File |
|----------|:-----:|:------:|:--------:|:---------:|
| **Claude Code** | `.claude/rules/` | `.claude/skills/` | `.claude/commands/` | `CLAUDE.md` |
| **TRAE** | `.trae/rules/` | `.trae/skills/` | `.trae/commands/` | — |
| **Cursor** | `.cursor/rules/` | `.cursor/skills/` | `.cursor/commands/` | — |
| **CodeBuddy** | `.codebuddy/rules/` | `.codebuddy/skills/` | `.codebuddy/commands/` | `CODEBUDDY.md` |
| **Codex CLI** | `.codex/rules/` | `.codex/skills/` | `.codex/commands/` | `AGENTS.md` |
| **Kiro** | `.kiro/steering/` | `.kiro/skills/` | `.kiro/agents/` | `AGENTS.md` |

**All 6 platforms × 3 content types = 18 sync targets, fully automated.**

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   _rules-source/ (Single Source of Truth)│
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ rules/   │  │ skills/  │  │ commands/│              │
│  │ *.md     │  │ */SKILL. │  │ *.md     │              │
│  │(YAML FM) │  │  md      │  │(YAML FM) │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
└───────┼──────────────┼──────────────┼───────────────────┘
        │              │              │
        ▼              ▼              ▼
┌─────────────────────────────────────────────────────────┐
│               agent-conventions.py                       │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐           │
│  │Rule Format │ │Skill Copy  │ │Cmd Format  │           │
│  │Converters  │ │(Direct)    │ │Converters  │           │
│  │per-agent   │ │            │ │per-agent   │           │
│  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘           │
└────────┼───────────────┼──────────────┼──────────────────┘
         │               │              │
    ┌────┴────┬─────┬────┴────┬─────┬───┴──────┐
    ▼         ▼     ▼         ▼     ▼          ▼
 .claude   .trae  .cursor  .codebuddy .codex  .kiro
```

## 📖 Usage

### Basic Commands

```bash
# Sync everything (rules + skills + commands → all 6 platforms)
python agent-conventions.py

# Sync only rules
python agent-conventions.py --only rules

# Sync only skills
python agent-conventions.py --only skills

# Sync only commands
python agent-conventions.py --only commands

# Sync to specific platforms only
python agent-conventions.py --targets claude,trae,cursor

# Preview changes without writing
python agent-conventions.py --dry-run

# Use a custom source directory
python agent-conventions.py --source ./my-team-specs

# Validate source files
python agent-conventions.py --verify
```

### Source File Format

**Rules** (`_rules-source/rules/coding-style.md`):
```yaml
---
id: coding-style
name: 编码风格
description: Team coding standards
always_apply: true
targets: [claude, trae, cursor, codebuddy, codex, kiro]
globs: ["**/*.ts", "**/*.tsx"]
---
# Coding Style
- Use camelCase for variables
- 2-space indentation
```

**Commands** (`_rules-source/commands/review.md`):
```yaml
---
name: review
description: Code review for specified files
argument_hint: <file-path>
allowed_tools: [Read, Grep, Bash]
targets: [claude, trae, cursor, codebuddy, codex, kiro]
---
Review $ARGUMENTS for code quality, security, and performance.
```

**Skills** (`_rules-source/skills/code-review/SKILL.md`):
```markdown
# Code Review Skill
A comprehensive code review workflow...
```

### Automatic Format Conversion

The script automatically converts YAML front matter to each platform's native format:

| Source Field | Claude Code | TRAE | Cursor | CodeBuddy/Codex/Kiro |
|-------------|-------------|------|--------|----------------------|
| `paths` / `globs` | `paths` YAML | `globs` YAML | `globs` string | Plain Markdown |
| `always_apply` | N/A | `alwaysApply` | `alwaysApply` | `alwaysApply` |
| `description` | N/A | `description` | `description` | `description` |
| `argument_hint` | `argument-hint` | `argument-hint` | N/A | N/A |
| `allowed_tools` | `allowed-tools` | `allowed-tools` | N/A | N/A |

## 💡 Why This Matters

<table>
<tr>
<td width="50%">

### ❌ Without Agent Conventions
- Edit 6 copies of the same rule
- Format inconsistencies between agents
- New team members confused by 6 config systems
- Rules drift out of sync over time
- PR reviews miss agent-specific conventions

</td>
<td width="50%">

### ✅ With Agent Conventions
- **Edit once**, sync to all 6 agents
- **Format auto-conversion** for each platform
- **Single source of truth** — `_rules-source/` is the only thing in Git
- **Team-wide consistency** regardless of which agent each developer uses
- **Self-contained** — single Python file, zero dependencies beyond PyYAML

</td>
</tr>
</table>

## 📁 Project Structure

```
agent-conventions/
├── agent-conventions.py          # Core sync script (~420 lines)
├── .claude/
│   └── commands/
│       └── agent-sync.md         # Claude Code /agent-sync command
├── README.md                     # This file
└── LICENSE                       # MIT License
```

## 🔧 Requirements

- **Python 3.8+**
- **PyYAML** (`pip install pyyaml`)

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

1. **Add support for a new agent** — add a new entry to the `TARGETS` dict with `rules_dir`, `skills_dir`, `commands_dir`, and format converters
2. **Improve format conversion** — refine the YAML front matter mapping for better platform compatibility
3. **Add CI/CD integration** — GitHub Actions workflow to auto-sync on push
4. **Report bugs** — open an issue with reproduction steps

## 📄 License

MIT © [casonChen3y](https://github.com/casonChen3y)

## ⭐ Star History

If this project helps you manage multiple AI coding agents, please consider giving it a ⭐ star — it helps others discover it too!

---

<p align="center">
  <sub>Built with ❤️ for the multi-agent development era</sub>
</p>