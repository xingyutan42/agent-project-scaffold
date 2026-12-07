# 参与贡献（Contributing）

感谢对 **Agent Project Scaffold** 的关注与贡献！

## 开发环境要求
- Python 3.10 及以上版本（**严禁引入任何第三方依赖**，保持纯标准库）。

## 代码规范
- 保持清晰具名的变量、参数与异常标识（不使用单字母变量名）。
- 遵守 `AGENTS.md` 与 `docs/INDEX.md` 的文档职责边界。
- 任何改动不得破坏已有项目目录的只增不破安全原则。

## 提交前必跑校验
在提交 Pull Request 前，请确保以下命令均返回退出码 `0`：

```bash
python scripts/verify.py
python scripts/lint_layout.py
```
