from __future__ import annotations

import datetime
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import project_tool


def run_cli(
    args: list[str], stdin_text: str | None = None
) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    if stdin_text is None:
        with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            code = project_tool.main(args)
    else:
        with (
            mock.patch.object(sys, "stdin", io.StringIO(stdin_text)),
            redirect_stdout(stdout_buf),
            redirect_stderr(stderr_buf),
        ):
            code = project_tool.main(args)
    return code, stdout_buf.getvalue(), stderr_buf.getvalue()


class ValidationTests(unittest.TestCase):
    def test_valid_names_and_six_digit_codes(self) -> None:
        valid_names = (
            "项目工具",
            "my-app_v2",
            "工单123456",
            "项目202601",
            "123456",
            "port808000",
            "编号12345678",
        )
        for candidate in valid_names:
            with self.subTest(candidate=candidate):
                self.assertEqual(project_tool.validate(candidate), [])

    def test_real_dates_rejected(self) -> None:
        date_names = (
            "20261121",
            "项目20261121",
            "2026-11-21",
            "2026.11.21",
            "2026_11_21",
            "26-11-21",
            "2026年11月",
            "2026年11月21日",
        )
        for candidate in date_names:
            with self.subTest(candidate=candidate):
                errors = project_tool.validate(candidate)
                self.assertTrue(any("日期" in item for item in errors), errors)

    def test_reserved_names_and_extensions_rejected(self) -> None:
        reserved_cases = ("CON", "CON.txt", "nul.md", "LPT1.log", "com9.json", "aux")
        for candidate in reserved_cases:
            with self.subTest(candidate=candidate):
                errors = project_tool.validate(candidate)
                self.assertTrue(any("保留名" in item for item in errors), errors)

    def test_other_validation_rules(self) -> None:
        self.assertTrue(project_tool.validate(""))
        self.assertTrue(project_tool.validate("   "))
        self.assertTrue(project_tool.validate("a b"))
        self.assertTrue(project_tool.validate("a\tb"))
        self.assertTrue(project_tool.validate("a\u3000b"))
        self.assertTrue(project_tool.validate("项目(1)"))
        self.assertTrue(project_tool.validate("工具（2）"))
        self.assertTrue(project_tool.validate("bad<name"))
        self.assertTrue(project_tool.validate("bad\x01name"))
        self.assertTrue(project_tool.validate(".hidden"))
        self.assertTrue(project_tool.validate("trailing."))
        self.assertTrue(project_tool.validate("x" * 51))
        self.assertTrue(project_tool.validate("新建文件夹"))
        self.assertTrue(project_tool.validate("TEMP"))

    def test_suggest_revalidates_and_filters_existing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            (root / "测试项目").mkdir()
            for raw_name in (
                "测试 项目(1)",
                "CON.txt",
                "新建文件夹",
                "2026-11-21 测试",
            ):
                suggestions = project_tool.suggest(raw_name, root)
                self.assertGreaterEqual(len(suggestions), 1)
                self.assertLessEqual(len(suggestions), 3)
                for item in suggestions:
                    self.assertEqual(project_tool.validate(item), [])
                    self.assertFalse((root / item).exists())


class NewCommandTests(unittest.TestCase):
    def test_new_lite_preset_and_verify_script(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            code, stdout_text, stderr_text = run_cli(
                ["示例项目", "--yes", "--root", str(root)]
            )
            self.assertEqual(code, 0, stderr_text)
            self.assertIn("分组名称：示例项目", stdout_text)
            self.assertIn(f"主文件夹：{root / '示例项目'}", stdout_text)

            target = root / "示例项目"
            for rel_dir in ("src", "docs", "work", "outputs", "scripts"):
                self.assertTrue((target / rel_dir).is_dir(), rel_dir)
            for rel_file in (
                "AGENTS.md",
                "CLAUDE.md",
                "HANDOFF.md",
                "brief.md",
                "README.md",
                ".gitignore",
                "docs/INDEX.md",
                "docs/ERROR-LEDGER.md",
                "scripts/verify.py",
            ):
                self.assertTrue((target / rel_file).is_file(), rel_file)

            self.assertFalse((target / ".git").exists())
            self.assertFalse((target / "MEMORY.md").exists())

            agents_text = (target / "AGENTS.md").read_text(encoding="utf-8")
            for keyword in (
                "每次开工必读顺序",
                "职责边界与禁区",
                "开发与验证闭环",
                "python scripts/verify.py",
                "记忆与台账职责四分法",
                "服从用户级全局策略",
            ):
                self.assertIn(keyword, agents_text)

            claude_lines = (target / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
            self.assertEqual(claude_lines[0], "@AGENTS.md")

            index_text = (target / "docs" / "INDEX.md").read_text(encoding="utf-8")
            self.assertIn("../brief.md", index_text)
            self.assertIn("ERROR-LEDGER.md", index_text)

            verify_run = subprocess.run(
                [sys.executable, str(target / "scripts" / "verify.py")],
                cwd=str(target),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(verify_run.returncode, 0, verify_run.stderr)

    def test_new_full_preset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            today_str = datetime.date.today().isoformat()
            code, _stdout_text, stderr_text = run_cli(
                ["完整工程", "--preset", "full", "--yes", "--root", str(root)]
            )
            self.assertEqual(code, 0, stderr_text)
            target = root / "完整工程"
            for rel_dir in ("memory", ".agents/skills", ".claude", "tests"):
                self.assertTrue((target / rel_dir).is_dir(), rel_dir)
            for rel_file in (
                "MEMORY.md",
                f"memory/{today_str}.md",
                "docs/PRD.md",
                "docs/UI-DESIGN.md",
                "docs/MODULE-MAP.md",
                "docs/MILESTONES.md",
                ".claude/settings.json",
                "scripts/lint_layout.py",
                "scripts/release_sync.py",
            ):
                self.assertTrue((target / rel_file).is_file(), rel_file)

            settings_data = json.loads(
                (target / ".claude" / "settings.json").read_text(encoding="utf-8")
            )
            self.assertIsInstance(settings_data, dict)

            index_text = (target / "docs" / "INDEX.md").read_text(encoding="utf-8")
            for doc_name in ("PRD.md", "UI-DESIGN.md", "MODULE-MAP.md", "MILESTONES.md"):
                self.assertIn(doc_name, index_text)

            lint_text = (target / "scripts" / "lint_layout.py").read_text(
                encoding="utf-8"
            )
            release_text = (target / "scripts" / "release_sync.py").read_text(
                encoding="utf-8"
            )
            self.assertIn("sys.stdout.reconfigure", lint_text)
            self.assertIn("sys.stderr.reconfigure", lint_text)
            self.assertIn("sys.stdout.reconfigure", release_text)
            self.assertIn("sys.stderr.reconfigure", release_text)

            lint_run = subprocess.run(
                [sys.executable, str(target / "scripts" / "lint_layout.py")],
                cwd=str(target),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(lint_run.returncode, 0, lint_run.stderr)

            release_run = subprocess.run(
                [sys.executable, str(target / "scripts" / "release_sync.py")],
                cwd=str(target),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(release_run.returncode, 0, release_run.stderr)

    def test_new_git_flag_and_missing_git_graceful(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            with mock.patch.object(
                subprocess, "run", side_effect=FileNotFoundError("git")
            ):
                code, stdout_text, _stderr_text = run_cli(
                    ["无Git环境", "--git", "--yes", "--root", str(root)]
                )
            self.assertEqual(code, 0)
            self.assertIn("未安装 git", stdout_text)
            self.assertTrue((root / "无Git环境" / "brief.md").is_file())

            code_ok, stdout_ok, stderr_ok = run_cli(
                ["带Git仓库", "--git", "--yes", "--root", str(root)]
            )
            self.assertEqual(code_ok, 0, stderr_ok)
            if "已完成 git init" in stdout_ok:
                self.assertTrue((root / "带Git仓库" / ".git").is_dir())

    def test_new_rollback_on_exception(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            with mock.patch.object(
                Path, "write_text", side_effect=OSError("disk full")
            ):
                code, _stdout_text, stderr_text = run_cli(
                    ["回滚测试", "--yes", "--root", str(root)]
                )
            self.assertEqual(code, 3)
            self.assertIn("创建失败", stderr_text)
            self.assertFalse((root / "回滚测试").exists())

    def test_new_exit_codes_and_cancel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            missing_root = root / "不存在目录"
            code_missing, _out, _err = run_cli(
                ["正常名", "--yes", "--root", str(missing_root)]
            )
            self.assertEqual(code_missing, 3)

            code_bad_name, _out, _err = run_cli(
                ["CON.txt", "--yes", "--root", str(root)]
            )
            self.assertEqual(code_bad_name, 1)

            code_bad_arg, _out, _err = run_cli(["--unknown-flag"])
            self.assertEqual(code_bad_arg, 1)

            code_cancel, stdout_cancel, _err = run_cli(
                ["取消创建", "--root", str(root)], stdin_text="n\n"
            )
            self.assertEqual(code_cancel, 0)
            self.assertIn("已取消", stdout_cancel)
            self.assertFalse((root / "取消创建").exists())

            existing = root / "已存在项目"
            existing.mkdir()
            for index in range(10):
                (existing / f"item_{index}.txt").write_text("x", encoding="utf-8")
            code_exists, _out, stderr_exists = run_cli(
                ["已存在项目", "--yes", "--root", str(root)]
            )
            self.assertEqual(code_exists, 2)
            self.assertIn("10 项", stderr_exists)
            self.assertIn("…", stderr_exists)

    def test_interactive_new_flows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            with mock.patch.object(project_tool, "DEFAULT_ROOT", root):
                code_eof, stdout_eof, _err_eof = run_cli([], stdin_text="")
                self.assertEqual(code_eof, 0)
                self.assertIn("已取消", stdout_eof)

                code_bad_preset, _out_bad, err_bad = run_cli(
                    [], stdin_text="交互失败项目\ninvalid\n"
                )
                self.assertEqual(code_bad_preset, 1)
                self.assertIn("未知预设", err_bad)

                code_lite, _stdout_lite, err_lite = run_cli(
                    [], stdin_text="交互轻量项目\n\n\n"
                )
                self.assertEqual(code_lite, 0, err_lite)
                self.assertTrue((root / "交互轻量项目" / "brief.md").is_file())
                self.assertFalse((root / "交互轻量项目" / "MEMORY.md").exists())

                code_full, _stdout_full, err_full = run_cli(
                    [], stdin_text="交互完整项目\n1\n\n"
                )
                self.assertEqual(code_full, 0, err_full)
                self.assertTrue((root / "交互完整项目" / "MEMORY.md").is_file())

                code_num_lite, _stdout_num_lite, err_num_lite = run_cli(
                    [], stdin_text="数字轻量项目\n2\n\n"
                )
                self.assertEqual(code_num_lite, 0, err_num_lite)
                self.assertFalse((root / "数字轻量项目" / "MEMORY.md").exists())


if __name__ == "__main__":
    unittest.main()
