# ZBY 编程语言

ZBY（ZBY Programming Language）是一门面向编程初学者与 AI 编程 Agent 协作开发的轻量级解释型脚本语言。
设计遵循 **Simplicity（简洁性）、Explicitness（明确性）、Explainability（可解释性）**。

> **状态**：V0.1.0 为项目基线。本仓库包含 V0.2 解释器、冻结的语言规则和课程交付材料。尚未发布 `v0.2.0`。

## 快速开始

需要 Python 3.10 或更新版本。运行时不依赖第三方 Python 包。

从仓库根目录运行 ZBY 程序：

```bash
PYTHONPATH=src python -m zby examples/scorebook.zby
```

在 Windows PowerShell 中：

```powershell
$env:PYTHONPATH = "src"
python -m zby examples/scorebook.zby
```

也可选择安装可编辑命令行入口（需要 Python 打包工具）：

```bash
python -m pip install -e .
zby examples/scorebook.zby
```

运行交互式成绩管理程序：

```bash
zby examples/scorebook_app.zby
```

成绩管理程序支持新增学生、改名、删除学生及其成绩、录入、查询、列名单、统计全班平均分、按平均分排名和显示最高分与最低分。输入 `0` 退出。正常、异常及删除与并列排名的完整演示见[开发指南](docs/developer-guide.md#13-完整示例学生成绩管理)。

调试 Token 或 AST：

```bash
PYTHONPATH=src python -m zby.lexer examples/lexer_demo.zby
PYTHONPATH=src python -m zby.parser examples/parser_demo.zby --show-ast
```

## 运行测试

在项目根目录：

```bash
PYTHONPATH=src python -m unittest discover -s tests -q
```

PowerShell：

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -q
```

自动化测试既有 Lexer/Parser/Interpreter 单元测试，也有通过子进程调用解释器的端到端测试。GitHub Actions 配置在推送到 `main` 或创建拉取请求时运行，矩阵包含 Python 3.10、3.11、3.13 和 Linux、Windows、macOS。各平台的通过状态以对应 CI 记录为准。

从仓库根目录可单独运行 78 个 CLI 黑盒案例并生成 JSON 报告：

```text
python blackbox/run.py --report blackbox-report.json
```

黑盒验收覆盖词法、语法、类型、函数、控制流、复合数据、内置函数、数值、I/O、CLI 与资源限制。逐项预期和规范追踪见[黑盒测试说明](blackbox/README.md)。

## 项目目录

- `src/zby/`：Lexer、Parser、AST、解释执行器与诊断模块。
- `tests/`：单元测试、语法验证案例及命令行黑盒测试。
- [blackbox/](blackbox/)：独立 CLI 黑盒验收、案例清单和规则追踪矩阵。
- `examples/`：可运行的 `.zby` 示例及错误演示。
- `docs/language-spec.md`：V0.2 语言规范。
- `docs/type-system.md`：类型规则、内置函数与转换语义。
- `docs/grammar.ebnf`：与 Parser 案例对照的 V0.2 默认语法。
- `docs/design-decisions.md`：设计历史、备选方案、取舍与测试。
- `docs/open-questions.md`：待决的语言和实现细节。
- `docs/development/`：各阶段工程与解析器审查记录。
- [应用开发记录](docs/agent-development-record.md)：课程冲刺指令、实现取舍和实际验证结果。
- [benchmarks/](benchmarks/)：ZBY 与 Python 的对照程序、运行脚本、原始数据和实验报告。

## 当前边界

- 空结构体定义和四种列表的尾随逗号在默认语法下均被拒绝。
- 全局名称冲突优先级、诊断截断和部分输出格式细节见[待决事项](docs/open-questions.md)。
- 不提供完整的静态类型检查器；词法与语法在执行前检查，运行时按实际执行路径检查类型和名称。
- `++`、`--`、`+=`、`-=` 按 DD-048 暂缓。

本轮工程整合的验证记录见 `docs/development/integration-audit.md`。不应将开发包直接视为正式发行版本。
