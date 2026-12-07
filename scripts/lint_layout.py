from __future__ import annotations

import ast
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def find_single_letter_identifiers(py_file: Path) -> list[str]:
    tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and len(node.id) == 1:
            hits.append(f"{py_file.name}:{node.lineno} 变量 {node.id}")
        elif isinstance(node, ast.arg) and len(node.arg) == 1:
            hits.append(f"{py_file.name}:{node.lineno} 参数 {node.arg}")
        elif isinstance(node, ast.ExceptHandler) and node.name and len(node.name) == 1:
            hits.append(f"{py_file.name}:{node.lineno} 异常变量 {node.name}")
    return hits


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

    for folder in ("src", "scripts", "tests"):
        folder_path = PROJECT_ROOT / folder
        if folder_path.is_dir():
            for py_file in sorted(folder_path.glob("*.py")):
                issues.extend(find_single_letter_identifiers(py_file))

    if issues:
        for issue in issues:
            print(f"[lint] {issue}", file=sys.stderr)
        return 1
    print("[lint] 布局与代码规范检查通过。")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    sys.exit(main())
