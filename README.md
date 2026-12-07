# ZBY 编程语言

ZBY（ZBY Programming Language）是一门面向编程初学者与 AI 编程 Agent 协作开发的轻量级解释型脚本语言。
设计遵循 **Simplicity（简洁性）、Explicitness（明确性）、Explainability（可解释性）**。

> **课程交付版本**。语言语法与运行语义按 V0.2 冻结，解释器提供 V0.3 精确源码范围与结构化 JSON 诊断（协议对象版本 1）。Python 包版本为 `0.2.0.dev0`。[版本记录](CHANGELOG.md)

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

成绩管理程序支持新增学生、改名、删除学生及其成绩、录入、查询、列名单、统计全班平均分、按平均分排名和显示最高分与最低分。输入 `0` 退出。正常、异常及删除与并列排名的完整演示见[开发指南](docs/developer-guide.md#8-综合项目学生成绩管理)。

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

从仓库根目录可用一个命令运行 80 个独立 CLI 黑盒案例。需要保存 JSON 验收记录时可使用第二条命令。

```text
python blackbox/run.py
python blackbox/run.py --report blackbox-report.json
```

黑盒验收覆盖词法、语法、类型、函数、控制流、复合数据、内置函数、数值、I/O、CLI 与资源限制。[黑盒测试说明](blackbox/README.md) · [现场演示手册](blackbox/acceptance-demo.md)

## 核心文档

| 文档 | 用途 |
| --- | --- |
| [ZBY 语言规范](docs/language-spec.md) | 唯一权威规则。查阅词法、完整 EBNF、类型、运行语义、内置函数、I/O、错误与 JSON 诊断。 |
| [ZBY 使用与程序开发指南](docs/developer-guide.md) | 面向人类开发者。从安装和第一个程序开始，逐步练习并运行成绩管理应用。 |
| [ZBY Agent 编码与修复指南](docs/agent-guide.md) | 面向编程 Agent。按任务契约完成编码、修复、验证和交付。 |

现行开放边界集中在[规范 §12](docs/language-spec.md#12-尚未冻结的边界)。维护解释器从[贡献指南](CONTRIBUTING.md)开始，查阅 [设计决策](docs/design-decisions.md) 或 [阶段审查档案](docs/development/) 可了解工程沿革。

## 课程验收与实验

- **独立 Agent 应用 DUSK 2048**。桌面 2048 游戏由 Python/Tk 窗口通过 UTF-8 标准流驱动独立的 ZBY 游戏引擎。ZBY 实现移动、合并、计分、种子生成、撤销和胜负判断。游戏核心共 357 个物理行，按项目记录的口径，包含可执行语句或控制条件的有效行有 203 个。应用仓库保留四阶段 Agent 开发记录和 10 个提交，最终开发记录报告 29 项自动化测试全部通过。[应用仓库](https://github.com/xiaoyuzhou568/DUSK-2048) · [ZBY 游戏核心](https://github.com/xiaoyuzhou568/DUSK-2048/blob/70f4c17a756c053b676ff2c82449532b9591d3b2/game/dusk2048.zby) · [Agent 开发记录](https://github.com/xiaoyuzhou568/DUSK-2048/blob/70f4c17a756c053b676ff2c82449532b9591d3b2/docs/agent-development-record.md) · [Git 历史](https://github.com/xiaoyuzhou568/DUSK-2048/commits/main/)
- **解释器与示例**。解释器源码在 `src/zby/`，示例与交互式成绩管理程序在 `examples/`。[解释器源码](src/zby/) · [成绩管理源码](examples/scorebook_app.zby) · [成绩管理开发记录](docs/agent-development-record.md)
- **黑盒和性能**。黑盒说明给出规范到案例的追踪表。性能报告记录三个 ZBY/Python 对照场景、复现命令和原始耗时。[黑盒验收](blackbox/README.md) · [性能报告](benchmarks/README.md)
- **诊断实验**。实验 B 保存实际错误诊断与 V0.3 范围对照。[诊断质量对比](experiments/diagnostic-quality/README.md)
