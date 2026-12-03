# ZBY V0.3 诊断协议

执行程序时默认使用面向读者的文本诊断。需要程序消费诊断时，使用 `--diagnostic-format json` 或 `--diagnostic-format=json`。已安装的 `zby` 命令和 `python -m zby` 使用同一个入口。

```text
python -m zby experiments/diagnostic-quality/cases/C11/program.zby
python -m zby --diagnostic-format json experiments/diagnostic-quality/cases/C11/program.zby
python examples/diagnostic_json_demo.py experiments/diagnostic-quality/cases/C11/program.zby
```

从源码执行前，在 Unix shell 设置 `export PYTHONPATH=src`，在 PowerShell 设置 `$env:PYTHONPATH = "src"`。第三条命令直接从工作区启动解释器，解析 JSON 并生成修复任务描述。

## 输出边界

- 程序输出和交互提示仍写 stdout。一次失败保留已经输出的内容，退出码为 1。成功退出码为 0，诊断流为空。
- JSON 模式下，每次失败在 stderr 写一个 UTF-8 JSON 对象和一个终止 LF。对象前后无普通诊断文本、宿主 traceback 或原始 ANSI 控制字符。已明确使用上述选项选择 JSON 时，命令行用法错误也采用该协议。
- 纯命令行或 I/O 错误如果没有可用源码位置，`source.start` 和 `source.end` 都为 `null`。已知的文件名仍可提供。帮助命令的正常输出仍在 stdout。
- Lexer 的 Token 查看命令与 Parser 的 AST 导出命令是独立的调试工具。此选项属于解释器 CLI。

## 版本 1 对象

所有顶层字段始终存在。读取端应先检查 `schema_version`，再按字段名读取数据。

| 字段 | JSON 类型 | 含义 |
|---|---|---|
| `schema_version` | integer | 协议版本，当前为 `1` |
| `kind` | string | ZBY 错误类别，例如 `LexError`、`SyntaxError`、`TypeError`、`ResourceError`、`ArgumentError`、`InputError` |
| `message` | string | 错误原因，适合直接向读者呈现 |
| `source` | object | 主诊断位置 |
| `expected_type` | string 或 null | 已知的期望类型或允许的类型集合描述 |
| `actual_type` | string 或 null | 已知的实际类型描述，多操作数时可包含多个类型 |
| `help` | string 或 null | 有依据的修复提示 |
| `related` | array | 关联位置列表，每项含 `message: string` 和 `source: object` |
| `call_stack` | array | 活跃 ZBY 调用帧，从外到内。每项含 `function: string` 和 `source: object` |

每个 `source` 都有 `file: string 或 null`、`start: object 或 null`、`end: object 或 null`。位置对象含 `line`、`column`、`offset` 三个整数：

- 行、列均从 **1** 开始。列以 Unicode 码点计数，Tab 占一个源码列。终端展开宽度只用于文本显示。
- `offset` 从 **0** 开始，计量单位是原始 UTF-8 文件解码后的 Unicode 码点。CRLF 占两个偏移单位并前进一行。开头的 BOM 占一个偏移单位，首个可见字符仍在第 1 行第 1 列。
- 范围为 **`[start, end)`**，结束位置不包含在内。插入点满足 `start == end`。无效 UTF-8 文件的词法错误标在可解码前缀末尾的零宽边界。
- 缺少关联位置或调用帧时输出空数组。JSON 中的调用栈由真实 ZBY 帧生成，文本界面可截断长调用路径。

以实验 B 的 C11 为例，错误范围是 `len(3)` 的参数 `3`。若 CLI 接收的文件名是 `program.zby`，解析后的 JSON 如下。实际 stderr 将其写成一行。

```json
{
  "schema_version": 1,
  "kind": "TypeError",
  "message": "len 仅接受 string 或数组",
  "source": {
    "file": "program.zby",
    "start": {"line": 2, "column": 5, "offset": 21},
    "end": {"line": 2, "column": 6, "offset": 22}
  },
  "expected_type": "string 或数组",
  "actual_type": "int",
  "help": null,
  "related": [],
  "call_stack": []
}
```

调用方可以按 `kind` 分类，使用 `source` 高亮，再将 `message`、类型和关联位置交给人或工具。控制字符在 JSON 字节流上以转义形式表示，消费端应将解码后的字符串视为数据。 [位置选择和实验方法](diagnostic-design.md)
