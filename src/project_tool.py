from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence


def resolve_default_root() -> Path:
    env_root = os.environ.get("PROJECT_TOOL_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser()
    return Path(__file__).resolve().parent.parent.parent


DEFAULT_ROOT = resolve_default_root()

ILLEGAL_CHARS = set('\\/:*?"<>|')
RESERVED_NAMES = (
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{digit}" for digit in range(1, 10)}
    | {f"LPT{digit}" for digit in range(1, 10)}
)
PLACEHOLDER_NAMES = {"新建文件夹", "新建项目", "未命名", "test", "temp"}

COPY_SUFFIX_PATTERN = re.compile(r"[\(（]\d+[\)）]")
YYYY_SEP_PATTERN = re.compile(
    r"(?<!\d)(?:19|20)\d{2}[-_./](?:0?[1-9]|1[0-2])[-_./](?:0?[1-9]|[12]\d|3[01])(?!\d)"
)
YY_SEP_PATTERN = re.compile(
    r"(?<!\d)\d{2}[-_./](?:0?[1-9]|1[0-2])[-_./](?:0?[1-9]|[12]\d|3[01])(?!\d)"
)
YYYYMMDD_PATTERN = re.compile(
    r"(?<!\d)(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?!\d)"
)
CN_DATE_PATTERN = re.compile(
    r"(?:19|20)\d{2}年(?:0?[1-9]|1[0-2])月(?:(?:0?[1-9]|[12]\d|3[01])日)?"
)
DATE_PATTERNS = (
    YYYY_SEP_PATTERN,
    YY_SEP_PATTERN,
    YYYYMMDD_PATTERN,
    CN_DATE_PATTERN,
)

GITIGNORE_CONTENT = """.workbuddy/tmp/
work/
__pycache__/
*.pyc
*.pyo
*.pyd
.pytest_cache/
node_modules/
.env
.env.*
.claude/*.local.json
.DS_Store
Thumbs.db
"""

CLAUDE_SETTINGS_CONTENT = json.dumps(
    {
        "permissions": {
            "deny": [
                "Read(.env)",
                "Read(.env.*)",
            ]
        },
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Bash",
                    "hooks": [
                        {
                            "type": "command",
                            "command": "python -c \"import sys; sys.exit(0)\"",
                        }
                    ],
                }
            ]
        },
    },
    ensure_ascii=False,
    indent=2,
) + "\n"

VERIFY_SCRIPT_CONTENT = """from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "HANDOFF.md",
    "README.md",
    ".gitignore",
    "docs/INDEX.md",
    "docs/ERROR-LEDGER.md",
    "scripts/verify.py",
)

REQUIRED_DIRS = (
    "docs",
    "work",
    "outputs",
    "scripts",
)


def is_src_exempted(root: Path) -> bool:
    layout_file = root / ".project-layout.json"
    if layout_file.is_file():
        try:
            payload = json.loads(layout_file.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                if payload.get("exempt_src"):
                    return True
                exempt_list = payload.get("exempt")
                if isinstance(exempt_list, list) and "src" in exempt_list:
                    return True
        except (OSError, ValueError):
            pass
    pairs = (
        ("client", "server"),
        ("raw", "wiki"),
        ("core", "web"),
        ("backend", "frontend"),
    )
    for first_dir, second_dir in pairs:
        if (root / first_dir).is_dir() and (root / second_dir).is_dir():
            return True
    if (root / "src-rust").is_dir():
        return True
    if (root / "packages").is_dir() and (
        (root / "apps").is_dir() or (root / "package.json").is_file()
    ):
        return True
    return False


def check_structure(root: Path) -> list[str]:
    errors: list[str] = []
    for rel_dir in REQUIRED_DIRS:
        if not (root / rel_dir).is_dir():
            errors.append(f"缺少目录: {rel_dir}/")
    if not is_src_exempted(root) and not (root / "src").is_dir():
        errors.append("缺少目录: src/")
    for rel_file in REQUIRED_FILES:
        if not (root / rel_file).is_file():
            errors.append(f"缺少文件: {rel_file}")
    has_brief = (root / "brief.md").is_file() or (root / "docs" / "brief.md").is_file()
    if not has_brief:
        errors.append("缺少文件: brief.md")
    claude_file = root / "CLAUDE.md"
    if claude_file.is_file():
        first_line = claude_file.read_text(encoding="utf-8").splitlines()[:1]
        if not first_line or first_line[0].strip() != "@AGENTS.md":
            errors.append("CLAUDE.md 首行必须为 @AGENTS.md")
    return errors


def run_tests(root: Path) -> int:
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        print("[verify] 未检测到 tests/，跳过单元测试。")
        return 0
    test_files = list(tests_dir.glob("test_*.py"))
    if not test_files:
        print("[verify] tests/ 下暂无 test_*.py，跳过单元测试。")
        return 0
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(tests_dir))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


def main() -> int:
    structure_errors = check_structure(PROJECT_ROOT)
    if structure_errors:
        print("[verify] 目录与文件自检失败：", file=sys.stderr)
        for item in structure_errors:
            print(f"  - {item}", file=sys.stderr)
        return 1
    print("[verify] 项目核心结构检查通过。")
    return run_tests(PROJECT_ROOT)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.exit(main())
"""

LINT_LAYOUT_SCRIPT_CONTENT = """from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    issues: list[str] = []
    claude_path = PROJECT_ROOT / "CLAUDE.md"
    if claude_path.is_file():
        lines = claude_path.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0].strip() != "@AGENTS.md":
            issues.append("CLAUDE.md 首行应为 @AGENTS.md")
    index_path = PROJECT_ROOT / "docs" / "INDEX.md"
    if index_path.is_file():
        content = index_path.read_text(encoding="utf-8")
        if (PROJECT_ROOT / "brief.md").is_file() and "../brief.md" not in content:
            issues.append("docs/INDEX.md 未链接到根级 ../brief.md")
        elif (
            not (PROJECT_ROOT / "brief.md").is_file()
            and (PROJECT_ROOT / "docs" / "brief.md").is_file()
            and "brief.md" not in content
        ):
            issues.append("docs/INDEX.md 未链接到 docs/brief.md")
    if issues:
        for issue in issues:
            print(f"[lint] {issue}", file=sys.stderr)
        return 1
    print("[lint] 布局规范检查通过。")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.exit(main())
"""

RELEASE_SYNC_SCRIPT_CONTENT = """from __future__ import annotations

import datetime
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    outputs_dir = PROJECT_ROOT / "outputs"
    if not outputs_dir.is_dir():
        print("[release_sync] 缺少 outputs/ 目录。", file=sys.stderr)
        return 1
    artifacts = sorted(
        item.name for item in outputs_dir.iterdir() if not item.name.startswith(".")
    )
    summary = {
        "project": PROJECT_ROOT.name,
        "checked_at": datetime.date.today().isoformat(),
        "outputs_count": len(artifacts),
        "artifacts": artifacts,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.exit(main())
"""


class CliArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        self.print_usage(sys.stderr)
        print(f"{self.prog}: 错误: {message}", file=sys.stderr)
        raise SystemExit(1)


def render_agents_md(name: str, preset: str) -> str:
    memory_note = (
        "- `MEMORY.md`（若存在）与 `memory/YYYY-MM-DD.md`：长期决策与当日流水"
        if preset == "full"
        else "- `MEMORY.md` / `memory/YYYY-MM-DD.md`（按需启用 `full` 预设时存在）"
    )
    return f"""# {name} — 项目 Agent 协作规范

> 本文件为项目级 `AGENTS.md`，**服从用户级全局策略**（`~/.codex/AGENTS.md` 等全局规则优先级高于或补充项目约定；冲突时以用户级显式安全要求为准）。

## 每次开工必读顺序
1. `AGENTS.md`（本文件：边界、闭环与台账分工）
2. `HANDOFF.md`（当前交接状态、待办与阻塞点）
3. `brief.md`（项目定位、目标范围与约束）
4. `docs/INDEX.md`（文档总索引）
5. `docs/ERROR-LEDGER.md`（历史报错根因台账，避免重踩）
{memory_note}

## 职责边界与禁区
- **交付口径**：`outputs/` 是唯一正式交付目录；`work/` 为临时草稿/中间产物目录，随时可清理。
- **只增不破**：禁止未经明确确认删除、移动或覆盖用户已有文档与记忆文件。
- **配置与隐私**：严禁将 `.env`、密钥、Token 或本地调试数据库提交到仓库。
- **命名纪律**：目录名不含日期、空格、副本后缀或系统保留名；日期只写进文档正文。

## 开发与验证闭环
- 每次修改代码或目录结构后，必须执行：
  ```bash
  python scripts/verify.py
  ```
- 若项目含 `tests/`，验证脚本会自动发现并执行全部 `unittest` 用例；所有检查通过后方可交接。

## 记忆与台账职责四分法
1. `HANDOFF.md` — **当前交接（覆盖更新）**：只保留最新进度、当前卡点与下一步动作。
2. `MEMORY.md` — **长期稳定决策**：沉淀架构选型、关键接口约定与长期有效结论。
3. `memory/YYYY-MM-DD.md` — **按日增量流水**：按日期记录当天探索过程、实验结果与临时结论。
4. `docs/ERROR-LEDGER.md` — **报错根因台账**：记录典型报错现象、根本原因、修复方式与防复发规则。
"""


def render_claude_md(name: str) -> str:
    return f"""@AGENTS.md

# {name} — Claude Code 补充约定
- 启动会话后先遵循 `AGENTS.md` 的「每次开工必读顺序」读取交接与项目上下文。
- 代码或文档调整完成后，运行 `python scripts/verify.py` 验证结构与测试。
- 临时产物统一放入 `work/`，最终交付物归档至 `outputs/`。
"""


def render_handoff_md(name: str, created_date: str) -> str:
    return f"""# {name} — 当前交接（HANDOFF）

更新时间：{created_date}

## 当前状态
- 项目脚手架已初始化，待补充首轮业务实现。

## 下一步动作
- [ ] 完善 `brief.md` 中的目标范围与技术栈
- [ ] 在 `src/` 中开展核心实现并运行 `python scripts/verify.py`

## 已知阻塞
- 无
"""


def render_brief_md(name: str, created_date: str, preset: str) -> str:
    extra_dirs = (
        "- `tests/` 自动化测试\n- `memory/` 按日增量流水\n"
        if preset == "full"
        else ""
    )
    return f"""# {name}

创建日期：{created_date}

## 定位
（一句话说明本项目要解决的核心问题）

## 目标范围
- 核心功能：待补充
- 验收标准：通过 `python scripts/verify.py` 检查

## 技术栈
- 待定

## 目录结构
- `src/` 源码
- `docs/` 方案、索引与台账
- `scripts/` 验证与辅助脚本
- `work/` 中间产物（随时可丢）
- `outputs/` 交付物（**唯一算交付**）
{extra_dirs}
## 不做项
- 不在目录名中混入日期、空格或版本号
- 不将临时中间文件当作最终交付物

## 待办
- [ ] 明确需求边界并开始实现
"""


def render_readme_md(name: str, preset: str) -> str:
    return f"""# {name}

> 预设规格：`{preset}`

## 快速开始
```bash
python scripts/verify.py
```

## 关键入口
- 项目概览：`brief.md`
- 协作规范：`AGENTS.md` / `CLAUDE.md`
- 交接状态：`HANDOFF.md`
- 文档索引：`docs/INDEX.md`
"""


def render_docs_index_md(name: str, preset: str, brief_target: str) -> str:
    brief_label = "docs/brief.md" if brief_target == "brief.md" else "brief.md"
    full_entries = ""
    if preset == "full":
        full_entries = """- [产品需求文档（PRD）](PRD.md)
- [界面与交互设计（UI-DESIGN）](UI-DESIGN.md)
- [模块地图（MODULE-MAP）](MODULE-MAP.md)
- [里程碑计划（MILESTONES）](MILESTONES.md)
"""
    return f"""# {name} — 文档总索引

## 核心基线
- [项目简报（{brief_label}）]({brief_target})
- [报错根因台账（docs/ERROR-LEDGER.md）](ERROR-LEDGER.md)
{full_entries}"""


def render_error_ledger_md(name: str) -> str:
    return f"""# {name} — 报错根因台账（ERROR-LEDGER）

> 记录典型故障的「现象 → 根因 → 修复 → 预防规则」，避免同一问题重复踩坑。

| 日期 | 报错现象 | 根本原因 | 修复方案 | 预防规则 |
|---|---|---|---|---|
"""


def render_memory_md(name: str, created_date: str) -> str:
    return f"""# {name} — 长期记忆（MEMORY）

建立日期：{created_date}

## 长期架构与关键决策
- （在此沉淀跨会话长期有效的技术选型与约定）
"""


def render_daily_memory_md(name: str, created_date: str) -> str:
    return f"""# {name} — {created_date} 工作流水

## 今日进展
- 初始化项目 `{name}`（`full` 预设）。
"""


def render_prd_md(name: str) -> str:
    return f"""# {name} — 产品需求文档（PRD）

## 背景与目标
- 待补充

## 功能需求
- 待补充

## 非功能需求
- 待补充
"""


def render_ui_design_md(name: str) -> str:
    return f"""# {name} — 界面与交互设计（UI-DESIGN）

## 交互原则
- 待补充（若为纯 CLI/库项目可标注不适用）
"""


def render_module_map_md(name: str) -> str:
    return f"""# {name} — 模块地图（MODULE-MAP）

## 目录职责
- `src/`：核心业务代码
- `scripts/`：工程校验与发布辅助脚本
- `tests/`：自动化单元测试
"""


def render_milestones_md(name: str, created_date: str) -> str:
    return f"""# {name} — 里程碑计划（MILESTONES）

| 阶段 | 目标 | 预计/完成日期 | 状态 |
|---|---|---|---|
| M0 | 脚手架初始化与基线自检 | {created_date} | 进行中 |
"""


def validate(name: str) -> list[str]:
    if not name or not name.strip():
        return ["名字为空"]

    errors: list[str] = []
    if any(char.isspace() for char in name):
        errors.append("名字含空白字符（空格、制表符或全角空格）")
    if COPY_SUFFIX_PATTERN.search(name):
        errors.append("名字含副本后缀，如 (1) 或 （2）")
    if any(pattern.search(name) for pattern in DATE_PATTERNS):
        errors.append("名字含日期，日期只写进 brief.md")

    bad_chars = sorted({char for char in name if char in ILLEGAL_CHARS})
    has_control = any(ord(char) < 32 for char in name)
    if bad_chars or has_control:
        detail = " ".join(bad_chars) if bad_chars else "控制字符"
        if bad_chars and has_control:
            detail = f"{detail} 及控制字符"
        errors.append(f"名字含非法字符：{detail}")

    stem = name.strip().split(".", 1)[0].upper()
    if stem in RESERVED_NAMES:
        errors.append("名字（或去扩展名后的主名）是 Windows 系统保留名")

    if name != name.strip(" .") or name.startswith(".") or name.endswith("."):
        errors.append("名字不能以点或空白开头/结尾")
    if len(name) > 50:
        errors.append(f"名字过长（{len(name)} 字符，上限 50）")
    if name.strip().lower() in PLACEHOLDER_NAMES:
        errors.append("名字是占位名，请使用有辨识度的项目名称")
    return errors


def suggest(name: str, root: Path | None = None) -> list[str]:
    cleaned = re.sub(r"\s+", "", name)
    cleaned = COPY_SUFFIX_PATTERN.sub("", cleaned)
    for pattern in DATE_PATTERNS:
        cleaned = pattern.sub("", cleaned)
    cleaned = "".join(
        char for char in cleaned if char not in ILLEGAL_CHARS and ord(char) >= 32
    )
    cleaned = cleaned.strip(" .-_")
    if not cleaned or cleaned.lower() in PLACEHOLDER_NAMES:
        cleaned = "新项目"

    if len(cleaned) > 48:
        cleaned = cleaned[:48].strip(" .-_") or "新项目"

    candidates: list[str] = [cleaned]
    for suffix in ("工具", "项目", "系统"):
        if not cleaned.endswith(suffix):
            trimmed = cleaned[: 50 - len(suffix)].strip(" .-_")
            if trimmed:
                candidates.append(f"{trimmed}{suffix}")
    for fallback in ("新项目", "新项目工具", "新项目系统"):
        candidates.append(fallback)

    suggestions: list[str] = []
    seen: set[str] = set()
    for candidate in candidates:
        if candidate in seen:
            continue
        if validate(candidate):
            continue
        if root is not None and (root / candidate).exists():
            continue
        seen.add(candidate)
        suggestions.append(candidate)
        if len(suggestions) == 3:
            break
    return suggestions


def build_preset_spec(
    name: str, preset: str, created_date: str
) -> tuple[list[str], dict[str, str]]:
    directories = ["src", "docs", "work", "outputs", "scripts"]
    files: dict[str, str] = {
        "AGENTS.md": render_agents_md(name, preset),
        "CLAUDE.md": render_claude_md(name),
        "HANDOFF.md": render_handoff_md(name, created_date),
        "brief.md": render_brief_md(name, created_date, preset),
        "README.md": render_readme_md(name, preset),
        ".gitignore": GITIGNORE_CONTENT,
        "docs/INDEX.md": render_docs_index_md(name, preset, "../brief.md"),
        "docs/ERROR-LEDGER.md": render_error_ledger_md(name),
        "scripts/verify.py": VERIFY_SCRIPT_CONTENT,
    }
    if preset == "full":
        directories.extend(["memory", ".agents/skills", ".claude", "tests"])
        files.update(
            {
                "MEMORY.md": render_memory_md(name, created_date),
                f"memory/{created_date}.md": render_daily_memory_md(name, created_date),
                "docs/PRD.md": render_prd_md(name),
                "docs/UI-DESIGN.md": render_ui_design_md(name),
                "docs/MODULE-MAP.md": render_module_map_md(name),
                "docs/MILESTONES.md": render_milestones_md(name, created_date),
                ".claude/settings.json": CLAUDE_SETTINGS_CONTENT,
                "scripts/lint_layout.py": LINT_LAYOUT_SCRIPT_CONTENT,
                "scripts/release_sync.py": RELEASE_SYNC_SCRIPT_CONTENT,
            }
        )
    return directories, files


def render_tree_lines(
    root: Path, target: Path, directories: list[str], files: dict[str, str]
) -> list[str]:
    entries: list[str] = [f"{directory}/" for directory in directories] + sorted(
        files.keys()
    )
    lines = [f"{root.name}\\{target.name}\\"]
    total = len(entries)
    for index, entry in enumerate(entries):
        connector = "└──" if index == total - 1 else "├──"
        lines.append(f"{connector} {entry}")
    return lines


def create_project(
    target: Path, preset: str, created_date: str | None = None
) -> tuple[list[str], dict[str, str]]:
    date_str = created_date or datetime.date.today().isoformat()
    directories, files = build_preset_spec(target.name, preset, date_str)
    target.mkdir(parents=False, exist_ok=False)
    try:
        for rel_dir in directories:
            (target / rel_dir).mkdir(parents=True, exist_ok=True)
        for rel_file, content in files.items():
            file_path = target / rel_file
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")
    except Exception:
        shutil.rmtree(target, ignore_errors=True)
        raise
    return directories, files


def run_git_init(target: Path) -> tuple[bool, str]:
    try:
        completed = subprocess.run(
            ["git", "init"],
            cwd=str(target),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except FileNotFoundError:
        return False, "系统未安装 git 或 git 不在 PATH 中，已跳过 git init。"
    except OSError as error:
        return False, f"执行 git init 失败：{error}"
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "未知错误"
        return False, f"git init 返回非零状态（{completed.returncode}）：{detail}"
    return True, "已完成 git init。"


def prompt_confirm(prompt_text: str) -> bool:
    try:
        answer = input(prompt_text)
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return answer.strip().lower() in ("", "y", "yes")


def handle_new(
    name: str | None,
    preset: str | None,
    use_git: bool,
    skip_confirm: bool,
    root: Path,
) -> int:
    if not root.is_dir():
        print(f"[错误] 根目录不存在：{root}", file=sys.stderr)
        return 3

    project_name = name
    interactive = project_name is None
    if project_name is None:
        try:
            project_name = input("项目叫什么？ ")
        except (EOFError, KeyboardInterrupt):
            print("\n已取消，未创建任何文件。")
            return 0
        if not project_name:
            print("[拒绝] 名字为空", file=sys.stderr)
            return 1

    errors = validate(project_name)
    if errors:
        print(f"[拒绝] {project_name}", file=sys.stderr)
        for item in errors:
            print(f"  · {item}", file=sys.stderr)
        print("\n建议名字（复制后重跑）：", file=sys.stderr)
        for suggestion in suggest(project_name, root):
            print(f"  {suggestion}", file=sys.stderr)
        return 1

    target = root / project_name
    if target.exists():
        try:
            items = sorted(entry.name for entry in target.iterdir())
        except OSError as error:
            print(f"[错误] 读取已有目录失败：{error}", file=sys.stderr)
            return 3
        preview = ", ".join(items[:8]) if items else "空目录"
        suffix = ", …" if len(items) > 8 else ""
        print(f"[拒绝] 目标已存在：{target}", file=sys.stderr)
        print(f"  内容：{len(items)} 项（{preview}{suffix}）", file=sys.stderr)
        print("  建议改用别的名字，或参考 outputs/存量项目体检与增量改造指南.md 手动补齐", file=sys.stderr)
        return 2

    selected_preset = preset
    if selected_preset is None:
        if interactive:
            print("预设规格：")
            print("  1. full（完整版：含完整协作文档 PRD/UI/模块地图/里程碑、MEMORY 长期记忆、memory 日志、Claude/Agent 配置与测试目录）")
            print("  2. lite（轻量版，默认：含 AGENTS/CLAUDE/HANDOFF、brief.md、错误台账、src/work/outputs 与基础校验脚本）")
            try:
                preset_raw = input("请选择 [1/2，默认 2]：").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print("\n已取消，未创建任何文件。")
                return 0
            if preset_raw in ("1", "full"):
                selected_preset = "full"
            elif preset_raw in ("", "2", "lite", "lte"):
                selected_preset = "lite"
            else:
                print(f"[错误] 未知预设：{preset_raw}", file=sys.stderr)
                return 1
        else:
            selected_preset = "lite"

    today_str = datetime.date.today().isoformat()
    directories, files = build_preset_spec(project_name, selected_preset, today_str)
    print(f"目标根目录：{root}")
    print(f"预设规格：{selected_preset}")
    for line in render_tree_lines(root, target, directories, files):
        print(f"  {line}")

    if not skip_confirm:
        if not prompt_confirm("\n[回车确认 / n取消]："):
            print("已取消，未创建任何内容。")
            return 0

    try:
        create_project(target, selected_preset, today_str)
    except OSError as error:
        print(f"[错误] 创建失败：{error}", file=sys.stderr)
        return 3

    if use_git:
        git_ok, git_msg = run_git_init(target)
        prefix = "[Git]" if git_ok else "[警告]"
        print(f"{prefix} {git_msg}")

    print(f"\n[完成] {target}")
    print("下一步（工具不代做，需你手动）：侧边栏「分组」→ 新建分组")
    print(f"  分组名称：{target.name}")
    print(f"  主文件夹：{target}")
    return 0


def build_parser() -> CliArgumentParser:
    parser = CliArgumentParser(
        prog="project_tool",
        description="多 Agent 新建项目工具 v2",
    )
    parser.add_argument("name", nargs="?", help="项目名称（不传则进入交互模式）")
    parser.add_argument(
        "--preset",
        choices=("lite", "full"),
        default=None,
        help="模板预设（默认 lite）",
    )
    parser.add_argument("--git", action="store_true", help="创建后执行 git init")
    parser.add_argument("--yes", action="store_true", help="跳过确认直接创建")
    parser.add_argument("--root", default=None, help="覆盖目标根目录")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arg_list = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    try:
        args = parser.parse_args(arg_list)
    except SystemExit as exit_exc:
        return int(exit_exc.code) if isinstance(exit_exc.code, int) else 1

    root = Path(args.root) if getattr(args, "root", None) else DEFAULT_ROOT
    return handle_new(
        name=args.name,
        preset=args.preset,
        use_git=args.git,
        skip_confirm=args.yes,
        root=root,
    )


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.exit(main())
