from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

REQUIRED_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "HANDOFF.md",
    "brief.md",
    "README.md",
    ".gitignore",
    "docs/INDEX.md",
    "docs/ERROR-LEDGER.md",
    "scripts/verify.py",
    "scripts/lint_layout.py",
    "scripts/release_sync.py",
    "src/project_tool.py",
    "项目工具.bat",
)

REQUIRED_DIRS = (
    "src",
    "docs",
    "work",
    "outputs",
    "scripts",
    "tests",
)


def check_structure(root: Path) -> list[str]:
    errors: list[str] = []
    for rel_dir in REQUIRED_DIRS:
        if not (root / rel_dir).is_dir():
            errors.append(f"缺少目录: {rel_dir}/")
    for rel_file in REQUIRED_FILES:
        if not (root / rel_file).is_file():
            errors.append(f"缺少文件: {rel_file}")
    claude_file = root / "CLAUDE.md"
    if claude_file.is_file():
        lines = claude_file.read_text(encoding="utf-8").splitlines()
        if not lines or lines[0].strip() != "@AGENTS.md":
            errors.append("CLAUDE.md 首行必须为 @AGENTS.md")
    return errors


def run_tests(root: Path) -> int:
    tests_dir = root / "tests"
    if not tests_dir.is_dir():
        print("[verify] 缺少 tests/ 目录。", file=sys.stderr)
        return 1
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(tests_dir))
    if suite.countTestCases() == 0:
        print("[verify] tests/ 下未发现测试用例。", file=sys.stderr)
        return 1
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
    print("[verify] 本项目核心结构检查通过。")
    return run_tests(PROJECT_ROOT)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.exit(main())
