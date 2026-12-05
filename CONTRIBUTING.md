# 维护 ZBY 解释器

本指南面向修改解释器、语言规范或测试的贡献者。学习用 ZBY 编写应用从 [使用与程序开发指南](docs/developer-guide.md) 开始。

## 代码入口

| 位置 | 职责 |
| --- | --- |
| `src/zby/lexer.py` 与 `tokens.py` | 解码后源码的词法分析和 Token 定义。 |
| `src/zby/parser.py`、`parser_errors.py` 与 `ast_nodes.py` | 消费 Token，构建带位置的 AST，检查语法及结构上下文。 |
| `src/zby/interpreter.py` | 注册定义、管理作用域、求值、检查类型、执行内置函数及解释器 CLI。 |
| `src/zby/diagnostics.py` 与 `cli.py` | 诊断数据、文本和 JSON 渲染、CLI 的公共输出处理。 |
| `tests/` | 单元测试、语法示例、CLI 子进程测试及应用演示输入输出。 |
| `blackbox/` | 通过真实 CLI 执行的独立验收用例及规范追踪。 |
| `examples/` 与 `benchmarks/` | 可运行示例、课程应用和可复现的性能对照。 |

V0.2 语法与运行语义、V0.3 JSON 诊断统一以语言规范为准。涉及语言行为的变动，先定位规范章节和开放边界，再核对代码、符合性案例与测试。设计取舍及候选方案分别记录在设计决策和待决清单中。[语言规范](docs/language-spec.md) · [符合性案例](docs/conformance-cases.md) · [设计决策](docs/design-decisions.md) · [待决跟踪](docs/open-questions.md)

## 本地开发与测试

需要 Python 3.10 或更新版本。运行时无需第三方 Python 依赖。可以用 `python -m pip install -e .` 安装本地命令，也可直接从源码运行。下面的 PowerShell 命令与 CI 的测试入口一致。

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
python -m unittest discover -s tests -v
python blackbox/run.py
git diff --check
```

Bash 可用 `export PYTHONPATH=src PYTHONIOENCODING=utf-8` 后运行相同测试命令。可用 `python blackbox/run.py --report blackbox-report.json` 生成本地报告。报告是执行产物。

语法调试时可用以下命令观察输入经过词法分析和语法分析后的形态。

```sh
python -m zby.lexer examples/lexer_demo.zby
python -m zby.parser examples/parser_demo.zby --show-ast
```

单元测试用于定位内部规则或状态的回归。独立黑盒测试运行真实 CLI 并核对 stdout、stderr、退出码和适用的诊断位置。修改应用时，使用真实解释器复现正常、异常和边界演示。GitHub Actions 覆盖 Ubuntu、Windows、macOS 与 Python 3.10、3.11、3.13。[独立黑盒说明](blackbox/README.md) · [CI 工作流](.github/workflows/ci.yml)

诊断回归测试通过实验 B 的对照脚本读取案例源码、V0.2 基准和人工范围标注。整理文档时应保留这些数据及其路径。[诊断回归](tests/test_diagnostic_protocol.py) · [实验 B](experiments/diagnostic-quality/README.md)

## 提交与评审

先确认当前工作分支，并保留已有修改。对缺陷先复现，再改动责任代码，同时补充能区分修复前后行为的回归检查。审查完整差异和测试结果，按主题组织提交。提交评审时说明修改范围、测试命令、实际结果和仍待确认的边界。
