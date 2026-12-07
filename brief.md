# Agent Project Scaffold（多 Agent 新建项目工具）

创建日期：2026-11-21

## 定位
面向多 Agent 协作场景的纯 Python 3 标准库新建项目脚手架工具（`agent-project-scaffold`），开箱即用、零第三方依赖，支持交互式向导与 CLI 一键建仓。

## 目标范围
- 新建项目：9 条修复后的项目名校验、二次校验建议名、`lite`/`full` 双预设模板（融合五件套与 `AGENTS.md`/`CLAUDE.md`/`HANDOFF.md`/`docs/INDEX.md`/`scripts/verify.py`）、异常自动回滚、可选 `--git`、`--yes`、侧边栏 3 行指引。
- 存量体检与增量改造：已沉淀为规范文档 `outputs/存量项目体检与增量改造指南.md`，不内置于工具交互菜单中。
- 入口：`src/project_tool.py`（跨平台 CLI）与 `项目工具.bat`（Windows 纯 ASCII + CRLF 启动器）。

## 技术栈
- Python 3（仅标准库，零第三方依赖）
- `unittest` 自动化单元测试
- Windows Batch 启动器（`.bat`）

## 目录结构
- `src/` 核心工具源码（`src/project_tool.py`）
- `docs/` 文档索引与报错台账
- `scripts/` 自检、布局检查与发布同步脚本
- `tests/` 隔离单元测试
- `work/` 中间产物（随时可丢）
- `outputs/` 交付物（**唯一算交付**）

## 不做项
- 不读写 `workbuddy.db`
- 不移动、重命名、删除或覆盖存量项目已有文件
- 不修改宿主机工作区下的其他目录作为测试对象

## 待办
- [x] 实现 `src/project_tool.py`
- [x] 跑通 `python scripts/verify.py` 全部自检与单测
