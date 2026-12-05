# ZBY 仓库 Agent 入口

- 编写、修改、调试或验证 `.zby` 程序前，先读 [ZBY Agent 编码与修复指南](docs/agent-guide.md)，按其中的编码、Git 和验证流程执行。
- 词法、语法、类型、运行语义与诊断统一以 [语言规范](docs/language-spec.md) 为准。消费 JSON 时查阅 [规范 §11.3](docs/language-spec.md#113-v03-json-诊断协议)。
- 修改解释器或测试时，参阅 [贡献指南](CONTRIBUTING.md) 中的代码入口和回归命令。
