# Agent Project Scaffold — 当前交接（HANDOFF）

更新时间：2026-11-21

## 当前状态
- 已按精简要求收敛 `src/project_tool.py`，仅保留「新建项目」单一主流程（无参直接交互新建，CLI 支持 `[name] [--preset lite|full] [--git] [--yes] [--root DIR]`）。
- 已将原 `check`（只读体检）、`adopt`（只增不移补齐）规范及典型目录分类模式整理为 `outputs/存量项目体检与增量改造指南.md`。
- 已完成 `scripts/verify.py`、`scripts/lint_layout.py` 与隔离单元测试更新。

## 下一步动作
- [x] 完善并执行 `tests/` 全部隔离单元测试
- [x] 运行 `python scripts/verify.py` 验证通过

## 已知阻塞
- 无
