# ZBY V0.2 独立 CLI 黑盒验收

## 完整自动测试

从仓库根目录运行，需要 Python 3.10 或更新版本。

```text
python blackbox/run.py
python blackbox/run.py --report blackbox-report.json
```

运行器仅用 Python 标准库，通过子进程环境中的 `PYTHONPATH` 指定仓库源码。先运行 `python -m zby --help` 验证 CLI 能否启动，再为每个案例单独启动 `python -m zby`。两条命令在 Windows、Linux 和 macOS 上写法相同。第二条把预检状态、分类统计和每个案例的结果保存为 UTF-8 JSON，报告可写到仓库外。

每个案例在 [cases](cases/) 中有独立的 ZBY 文件，与 [cases.json](cases.json) 中的编号一一对应。清单包含用例说明、输入、退出码、完整 stdout 和超时。空 `stdin` 表示开始时即 EOF。有非法 UTF-8 的案例用 `stdin_hex` 保存原始字节。

成功案例精确比较 stdout 的 UTF-8 字节并要求 stderr 为空。源码错误案例核对 stderr 首条诊断的文件、行、列和错误类别，同时核对原因及已列出的类型和调用路径信息。CLI 用法错误核对 usage 和原因，因为该阶段没有 ZBY 源码位置。所有案例均检查宿主异常泄漏。

| 运行器退出码 | 含义 |
|---|---|
| `0` | 预检成功，80 个案例全部通过。报告中案例状态为 `passed`。 |
| `1` | 已执行案例有断言失败 `failed` 或超时 `timeout`。 |
| `2` | 预检失败、预检超时或发生基础设施错误。预检状态区分 `startup_failed`、`timeout` 和 `infrastructure_error`，案例执行期间的基础设施错误也会记录。 |

汇总中的 `failed` 统计所有已运行但未通过的案例。报告另列 `timed_out`、`infrastructure_errors` 和 `not_run`。启动预检失败时，案例标为未运行。

预期值由规范、程序的手工求值和独立的数值推导确定。例如 `num-binary64-ties` 使用 (2^{53}) 之后相邻双精度数的间距推得中点舍入结果。测试运行器只读取和比较预期值。

## 现场验收演示

[验收演示手册](acceptance-demo.md) 提供环境预检和六组可单独运行的案例。现场可以先运行完整套件，再用代表性案例展示源码、输出和诊断。

## 规范追踪矩阵

表中的短标题用于查找测试。现行语言规则以 [语言规范](../docs/language-spec.md) 为准，DD 编号用于追溯 [设计决策](../docs/design-decisions.md)。按案例编号在 [案例清单](cases.json) 查询输入、预期和诊断位置。

| 规则 | 规范依据 | 黑盒案例 |
|---|---|---|
| 整文件分析先于执行，语法或词法错误不执行前置语句 | §1、§11，DD-044、DD-067 | `lex-invalid-character`、`lex-mid-bom`、`control-break-outside` |
| BOM、注释、ASCII 标识符、非法源码回车 | §2.1–2.2，DD-053、DD-055 | `lex-bom-comments`、`lex-mid-bom`、`lex-non-ascii-id`、`lex-source-cr`、`type-declare-reassign` |
| 数字字面量和字符串转义 | §2.3–2.4，DD-052、DD-056 | `lex-leading-zero`、`lex-incomplete-exponent`、`lex-unknown-escape`、`io-print-format` |
| 显式类型声明、固定绑定类型、禁止隐式转换及保留名称 | §3，DD-009–012、DD-036、DD-054 | `type-declare-reassign`、`type-implicit-conversion`、`type-bool-is-not-int`、`type-duplicate-name`、`type-void-variable`、`type-builtin-reserved` |
| 运算符优先级、结合性、短路及连续比较拒绝 | §4.1，DD-043、DD-045–046 | `syntax-arithmetic`、`syntax-logic`、`syntax-comparison-chain`、`control-short-circuit`、`type-mixed-add` |
| 赋值语句、位置复查、字符串不可变 | §5，DD-047、DD-059、DD-076 | `syntax-assignment-expression`、`syntax-missing-semicolon`、`data-index-invalidated`、`data-string-readonly` |
| 一维数组、空数组上下文（函数返回与赋值）、负下标 | §6，DD-058–060 | `data-empty-context`、`data-empty-assignment`、`data-empty-ambiguous`、`data-negative-index`、`builtin-push-element` |
| 引用共享、深拷贝隔离与内部别名 | §3、§6–7，DD-024–028、DD-062 | `data-alias`、`data-clone-internal-alias`、`fn-access-return` |
| 结构体字段完整性、字段和内置同名、打印字段顺序 | §7、§10，DD-029、DD-061、DD-063 | `data-empty-struct`、`data-missing-field`、`data-field-order-name` |
| 函数注册、词法作用域、递归和返回 | §8，DD-030–035、DD-038 | `fn-before-registration`、`fn-lexical-scope`、`fn-recursion`、`fn-missing-return` |
| 直接调用、空实参列表与列表边界 | §8.3、§13.3，DD-065、DD-079、冻结 §24 | `fn-zero-and-nested`、`fn-access-return`、`fn-no-function-value`、`syntax-member-call`、`syntax-group-call`、`syntax-trailing-comma` |
| 参数检查顺序及副作用 | §8，DD-042、DD-065 | `fn-arity-before-effects`、`fn-type-before-next-arg`、`builtin-print-void` |
| 条件、循环、跳转及复合更新目标 | §9，DD-040–041、DD-070、DD-075 | `control-if-elif`、`control-else-fallback`、`control-while-continue`、`control-for-continue`、`control-nested-break`、`control-break-outside`、`control-condition-type` |
| `len`、`push`、`pop`、`clone` | §10，DD-060、DD-062 | `builtin-len`、`builtin-len-type`、`builtin-push-element`、`builtin-pop-empty`、`builtin-clone-scalar`、`data-alias`、`data-clone-internal-alias` |
| `int_div`、任意精度整数、商余符号 | §4.2、§10，DD-016、DD-049 | `num-big-int`、`num-floor-remainder`、`builtin-int-div-zero` |
| binary64 舍入、上下溢、除零、浮点打印 | §4.2、§10，DD-050、DD-072–074 | `num-binary64-ties`、`num-underflow-zero`、`num-float-division-zero`、`num-float-multiply-overflow` |
| `to_int`、`to_float`、`to_string` 的显式转换 | §10，DD-022、DD-051、DD-073 | `num-explicit-conversions`、`builtin-to-int-format`、`builtin-to-float-overflow`、`builtin-to-string-type` |
| `print` 格式、编码、无参调用和 void 错误 | §10，DD-063、DD-074 | `io-print-format`、`data-field-order-name`、`builtin-print-void` |
| `input` 类型和提示、逐行解码、空行、EOF、LF/CRLF 和孤立 CR | §10，DD-064、DD-066、DD-074 | `builtin-input-prompt`、`io-empty-and-unicode`、`io-isolated-cr`、`io-valid-first-line`、`io-invalid-second-line`、`io-eof-after-record` |
| CLI 参数及退出、诊断位置、类型字段、资源限制和调用路径 | §11，DD-066、DD-068–069、DD-071、DD-078 | `cli-unknown-option`、`cli-positive-depth`、`cli-configured-depth-limit`、`cli-host-recursion-limit`、`cli-first-error-keeps-output`、`type-implicit-conversion` |

成绩管理的多步交互另外通过 [开发指南中的三组演示](../docs/developer-guide.md#8-综合项目学生成绩管理) 验收。解释器内部的状态清理、交互提示刷新时机和 AST 结构仍由项目的 `unittest` 测试覆盖。
