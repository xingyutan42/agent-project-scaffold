<div align="center">

# Agent Project Scaffold

**面向多 Agent 协作的零依赖项目脚手架工具（Codex · Claude Code · WorkBuddy · Antigravity）**

[简体中文](README.md) · [English](README.en.md)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Zero Dependencies](https://img.shields.io/badge/依赖-零第三方依赖%20(纯标准库)-2EA44F)](#)
[![Multi-Agent](https://img.shields.io/badge/协作适配-Codex%20%7C%20Claude%20%7C%20WorkBuddy%20%7C%20Antigravity-6E40C9)](#)
[![CI](https://img.shields.io/github/actions/workflow/status/xingyutan42/agent-project-scaffold/ci.yml?label=CI)](.github/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 为什么需要 Agent Project Scaffold？

当多个 AI 编程 Agent 在同一个项目里跨会话接力开发时，传统开局方式通常面临两难：
- **空文件夹开局**：每次新开对话都要重新解释项目定位、目录分工、校验命令和历史踩坑，上下文反复浪费。
- **过重工程模板**：一上来铺满几十个空文档和仅支持 Bash 的 `.sh` 脚本，在 Windows 原生环境下频繁报错，最终沦为无人维护的僵尸文件。

**Agent Project Scaffold** 用一个**纯 Python 3 标准库、零第三方依赖**的单文件核心，把“工程五件套（`brief.md` / `src/` / `docs/` / `work/` / `outputs/`）”与“多 Agent 协作协议（`AGENTS.md` / `CLAUDE.md` / `HANDOFF.md` / `ERROR-LEDGER.md` / `scripts/verify.py`）”融合成开箱即用的标准化起点。

---

## 核心特性

- **零依赖、跨平台**：纯 Python 3 标准库实现，无需 `pip install`；`scripts/verify.py` 替代 `.sh`，Windows / macOS / Linux 原生直接运行。
- **双预设分档（`full` / `lite`）**：交互式引导直接提供带中文说明的数字选项（`1. full` / `2. lite`），既支持轻量脚本快速起盘，也支持完整工程长周期协作。
- **记忆职责四分法**：明确界定 `HANDOFF.md`（当前交接）、`MEMORY.md`（长期架构决策）、`memory/YYYY-MM-DD.md`（每日流水）与 `docs/ERROR-LEDGER.md`（报错台账），避免信息多头重复或遗漏。
- **9 条工程级命名护栏**：拦截空格、副本后缀 `(1)`、真实日期串（放行 6 位以上工单/端口号如 `123456`）、Windows 含扩展名保留名（如 `CON.txt`）与占位名；`suggest()` 生成建议名后二次回代校验。
- **安全优先与自动回滚**：先检根目录再验名、拒绝覆盖已有目录、创建中途异常自动回滚、`git init` 显式按需触发（`--git`），绝不触碰外部数据库。
- **Windows 开箱即用**：内置纯 ASCII + CRLF 启动器 `项目工具.bat` 与 UTF-8 控制台输出重配置保护，双击即可使用。

---

## 方案对比

| 维度 | 传统空目录 | 通用重型模板 | Agent Project Scaffold |
| :--- | :--- | :--- | :--- |
| **多 Agent 开工引导** | 无，靠人肉复制上下文 | 零散，缺少交接标准 | `AGENTS.md` + `CLAUDE.md` (`@AGENTS.md`) + `HANDOFF.md` |
| **记忆与排错沉淀** | 散落在聊天记录 | 常混为一谈 | 交接 / 长期记忆 / 日流水 / 错误台账四分法 |
| **跨端校验闭环** | 无 | 常依赖 `.sh` / `Makefile` | 纯 Python `scripts/verify.py` |
| **命名与防错机制** | 无 | 极少校验 | 9 条硬规则 + 二次校验建议名 + 异常自动回滚 |
| **接入成本** | 低但后续返工高 | 依赖多、维护重 | 零依赖单文件，开局即用 |

---

## 快速开始

### 1. 交互式创建（推荐）

```bash
git clone https://github.com/xingyutan42/agent-project-scaffold.git
cd agent-project-scaffold

python src/project_tool.py
```

Windows 用户也可直接双击 `项目工具.bat`，按提示依次输入：
1. 项目名称（通过 9 条命名护栏校验）
2. 预设规格（`1. full` 完整版 / `2. lite` 轻量版，直接回车默认 `lite`）
3. 预览生成目录树后按回车确认创建

### 2. 命令行一键创建

```bash
python src/project_tool.py my-awesome-app --preset full --git --yes --root /path/to/workspace
```

| 参数 | 说明 |
| :--- | :--- |
| `name` | 目标项目名（不传则进入交互式向导） |
| `--preset {lite,full}` | 模板预设，默认 `lite` |
| `--git` | 创建完成后自动执行 `git init` |
| `--yes` | 跳过预览确认直接创建（适合脚本或 AI 调用） |
| `--root ROOT` | 指定项目生成的目标根目录（也可通过环境变量 `PROJECT_TOOL_ROOT` 设置） |

---

## 生成目录结构

<details open>
<summary><b><code>lite</code> 预设（默认，适合工具、脚本与轻量应用）</b></summary>

```text
<project-name>/
├── AGENTS.md                 # 主开工说明书（Codex / WorkBuddy / Antigravity 首读）
├── CLAUDE.md                 # Claude Code 入口（首行 @AGENTS.md + 补充约定）
├── HANDOFF.md                # 当前任务交接单（每次收尾覆盖更新）
├── brief.md                  # 项目简报（定位 / 技术栈 / 不做项 / 待办）
├── README.md                 # 项目说明与校验入口
├── .gitignore                # 忽略依赖、临时产物、密钥与本地配置
├── docs/
│   ├── INDEX.md              # 文档总索引（链接 ../brief.md 与 ERROR-LEDGER.md）
│   └── ERROR-LEDGER.md       # 错误台账（现象 → 根因 → 修复 → 预防）
├── scripts/
│   └── verify.py             # 跨平台布局自检与单元测试统一入口
├── src/                      # 核心源码目录
├── work/                     # 临时草稿与中间产物（不入交付）
└── outputs/                  # 唯一正式交付目录
```

</details>

<details>
<summary><b><code>full</code> 预设（<code>--preset full</code> / 交互选 <code>1</code>，适合长周期与多人/多 Agent 工程）</b></summary>

在 `lite` 全部结构基础上，额外生成：
- `MEMORY.md` & `memory/YYYY-MM-DD.md`：长期架构记忆与按日工作流水
- `docs/PRD.md`、`docs/UI-DESIGN.md`、`docs/MODULE-MAP.md`、`docs/MILESTONES.md`：完整文档骨架
- `.claude/settings.json`：温和安全的 Claude Code 权限与 Hook 起步模板（默认屏蔽 `.env` 读取）
- `.agents/skills/`：项目级跨工具技能扩展目录
- `tests/`、`scripts/lint_layout.py`、`scripts/release_sync.py`：测试与规范校验套件

</details>

---

## 记忆与台账职责四分法

```text
  开工必读顺序: AGENTS.md ──▶ HANDOFF.md ──▶ brief.md ──▶ docs/INDEX.md
                                                              │
        ┌───────────────────┬───────────────────┬─────────────┴───────────┐
        ▼                   ▼                   ▼                         ▼
   HANDOFF.md           MEMORY.md      memory/YYYY-MM-DD.md      docs/ERROR-LEDGER.md
  当前交接(覆盖)       长期稳定决策         每日增量流水            报错根因与防复发台账
```

---

## 自检与扩展文档

- 运行仓库结构与单元测试自检：
  ```bash
  python scripts/verify.py
  python scripts/lint_layout.py
  ```
- **已有旧项目如何按同样规范演进？**
  工具本体保持单一「新建项目」职责以维持轻量与安全；如需对存量仓库执行只读体检或只增不移补齐，请参阅 [`outputs/存量项目体检与增量改造指南.md`](outputs/存量项目体检与增量改造指南.md)（含专用布局豁免规则与可直接复制的 AI 提示词）。

---

## 参与贡献与开源协议

- 欢迎阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 提交 Issue 或 Pull Request。
- 本项目基于 [MIT License](LICENSE) 开源。
