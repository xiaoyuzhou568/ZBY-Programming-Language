# ZBY V0.2 规范一致性测试清单（设计稿）

> 以下记录预期行为。DD-079 用例对应 `tests/test_parser.py`、`tests/grammar_cases.json` 和 `tests/test_e2e_cli.py`。
> 每条用例应检查退出码、stdout、stderr 和相应的错误类别；规范未冻结的字节级细节不应伪造黄金输出。

| ID | 覆盖规则 | 输入/操作 | 预期结果 |
|---|---|---|---|
| LEX-01 | DD-052 | `let a: int = 012;` | 词法失败，执行前终止 |
| LEX-02 | DD-053 | `let 学生: int = 1;` | 非法标识符 |
| LEX-03 | DD-056 | 字符串包含 `\q` | 未知转义，执行前终止 |
| LEX-04 | DD-055 | UTF-8 中文注释及字符串中的 `https://` | 正常扫描，字符串内 `//` 不作为注释 |
| PAR-01 | DD-057 | 空文件 / 空代码块 | 合法，退出码0 |
| PAR-02 | DD-075 | `if (true) print(1);` | 缺少代码块，语法失败 |
| PAR-03 | DD-046 | `1 < x < 10` | 无括号比较链，语法失败 |
| PAR-04 | DD-047 | `a = b = 5;` | 赋值不能构成表达式，语法失败 |
| PAR-05 | DD-076 | `make().age = 1;` | 非法直接赋值目标 |
| PAR-06 | DD-067 | `print("Start"); break;` | 执行前结构性错误，stdout 为空 |
| NUM-01 | DD-016 | `999999999999999999999 + 1` | 任意精度结果准确 |
| NUM-02 | DD-049 | `int_div(-7, 3)` 与 `-7 % 3` | -3 与 2 |
| NUM-03 | DD-072 | `9007199254740993 / 1` | 有限 float 值 `9007199254740992.0` |
| NUM-04 | DD-072 | 两个相同的超大整数相除 | `1.0`（不得先将两个操作数转 float） |
| NUM-05 | DD-050 | `1.0 / 0.0` | ZeroDivisionError，退出码1 |
| NUM-06 | DD-073 | `to_float("3")`, `to_float("-0")` | 3.0 与负零 |
| NUM-07 | DD-073 | `to_float("03")` 与 `to_float("1e309")` | 格式错误与数值范围错误分类不同 |
| ARR-01 | DD-058 | `let xs: int[] = [];` | 合法，数组长度0 |
| ARR-02 | DD-058 | `print([]);` | 无法确定元素类型，拒绝 |
| ARR-03 | DD-060 | `push(a, 4); pop(a);` | 就地添加、移除并返回元素 |
| ARR-04 | DD-059 | `a[-1]` / `a[len(a)]` | IndexError |
| ARR-05 | DD-025/062 | 克隆含两个共享子数组字段的结构体 | 副本内共享保留，源对象独立 |
| ARR-06 | DD-047 | 下标越界时 RHS 有副作用 | RHS 不执行 |
| STR-01 | DD-029/061 | 命名字段乱序构造结构体 | 合法，语义由字段名决定 |
| STR-02 | DD-077 | 结构体引用尚未注册的字段类型 | 定义注册失败 |
| STR-03 | DD-077/038 | 两函数签名合法，相互递归，最后调用 | 支持相互递归 |
| CALL-01 | DD-065 | 错误参数数量 + 有副作用实参 | 实参全部不执行 |
| CALL-02 | DD-065 | 第一个参数类型不匹配，第二个含打印副作用 | 第二个实参不执行 |
| CALL-03 | DD-026 | 形参重绑定数组 vs 修改元素 | 重绑定不改外部绑定，修改元素影响共享对象 |
| CALL-04 | DD-079 | `calculate(10)` 与 `calculate(add(1, 2))` | 允许直接调用和实参内嵌套调用，结果符合函数定义 |
| CALL-05 | DD-079/028 | 按合法返回类型分别读取 `get_student().name`、`get_student()[0]`、`get_student()[0].name` | 读取字段、数组元素及元素字段，原有类型与下标检查生效 |
| CALL-06 | DD-079/044 | 在 `print("before");` 后使用 `student.name()`、`function_name()()`、`(function_name)(10)` 或 `get_student().method()` | 作为表达式或独立语句均报告 `SyntaxError`，退出码1，stdout 为空 |
| CALL-07 | DD-079/038 | 已注册 `calculate` 后以裸函数名初始化变量、重新赋值或传参 | 求值时报 `NameError`，退出码1，保留错误前已完成的输出 |
| CTRL-01 | DD-040/041 | `for` 中 `continue` | 仍执行更新步骤 |
| CTRL-02 | DD-043 | `false and (1 / 0 > 0.0)` | false；右侧不执行 |
| CTRL-03 | DD-035 | 非 void 函数无 return 执行至末尾 | 运行时错误 |
| IO-01 | DD-063/074 | `print(42, true);` | UTF-8 bytes `42 true\n` |
| IO-02 | DD-074 | `print(-0.0);` | UTF-8 bytes `-0.0\n` |
| IO-03 | DD-074 | 数组 / 结构体 / 中文字符串格式化 | 固定递归格式；完整 golden bytes 待冻结 |
| IO-04 | DD-064 | `input()` 读取空行与 EOF | 分别返回空串、抛输入错误 |
| IO-05 | DD-066 | `input()` 读取含非法 UTF-8 的 stdin，如 `b"\xff\n"`、`b"Ada\xff\n"` 或 `b"\xe4"` | 退出码 1，stderr 在调用处报告 `InputError` 和「标准输入不是有效的 UTF-8」。stdout 保留已输出的提示，程序停止，stderr 无宿主异常名称或 Python traceback |
| ERR-01 | DD-044/069 | 首次成功打印后发生除零 | stdout 保留已打印内容，stderr 报错，退出1 |
| ERR-02 | DD-068/078 | 函数嵌套中触发类型错误 | 显示 ZBY 级调用路径及源码定位 |
| ERR-03 | DD-071 | 递归超过设置的深度上限 | ResourceError，退出1 |
| ERR-04 | DD-078 | 分别执行 `len(1);` 和 `print(1[0]);` | 退出码 1，stdout 为空。stderr 分别在第 1 行第 5 列和第 1 行第 7 列报告 `TypeError`，期望类型为 `string 或数组`，实际类型为 `int`，无 Python traceback |

## 验收方法

1. Lexer/Parser：生成 Token/AST 快照测试，核对拒绝非法词法和语法。
2. 执行器：依规范建立 stdout、stderr、退出码与状态副作用的黄金测试。
3. 类型系统：覆盖值类型、数组/结构体共享、转换和运行期参数类型错误。
4. 属性测试：`int_div`/`%` 的商余恒等式；`clone` 的无外部共享与内部别名映射。
5. 数值边界：用独立的精确有理数基准验证 binary64 舍入；重点测试中点、溢出、负零和下溢。
6. 规范审查：每条测试关联至少一个决策编号，每个 P0 待决项完成验证后方可关闭。

> 用例的通过情况以对应测试的实际运行结果为准。
