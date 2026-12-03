# 24 组诊断对照

位置为实际报告行:列。CPython 列号由源码标记换算，— 表示没有标记列。参照位置为运行前从源码选定的故障点。完整 stderr 保留在原始文件中。

| 案例 | ZBY | CPython |
|---|---|---|
| A01 未闭合字符串 | LexError · 2:20（参照 2:7）<br>字符串不能直接跨行；请使用 \n 转义 · [原始](raw/A01.zby.stderr.txt) | SyntaxError · 2:7（参照 2:7）<br>unterminated string literal (detected at line 2) · [原始](raw/A01.python.stderr.txt) |
| A02 缺少右括号 | SyntaxError · 3:1（参照 2:6）<br>期望 ')'，实际为 文件结束 · [原始](raw/A02.zby.stderr.txt) | SyntaxError · 2:6（参照 2:6）<br>'(' was never closed · [原始](raw/A02.python.stderr.txt) |
| A03 运算符缺少右操作数 | SyntaxError · 2:11（参照 2:11）<br>此处期望表达式，实际为 ')' · [原始](raw/A03.zby.stderr.txt) | SyntaxError · 2:11（参照 2:11）<br>invalid syntax · [原始](raw/A03.python.stderr.txt) |
| A04 非法字符 | LexError · 2:1（参照 2:1）<br>非法字符 U+003F · [原始](raw/A04.zby.stderr.txt) | SyntaxError · 2:1（参照 2:1）<br>invalid syntax · [原始](raw/A04.python.stderr.txt) |
| B05 使用未定义变量 | NameError · 3:7（参照 3:7）<br>未定义变量 'totl' · [原始](raw/B05.zby.stderr.txt) | NameError · 3:7（参照 3:7）<br>name 'totl' is not defined. Did you mean: 'total'? · [原始](raw/B05.python.stderr.txt) |
| B06 调用未定义函数 | NameError · 3:1（参照 3:1）<br>函数 'announcee' 在调用时尚未注册 · [原始](raw/B06.zby.stderr.txt) | NameError · 5:1（参照 5:1）<br>name 'announcee' is not defined. Did you mean: 'announce'? · [原始](raw/B06.python.stderr.txt) |
| B07 访问不存在的结构体字段 | NameError · 4:7（参照 4:7）<br>结构体 Student 不存在字段 'nmae' · [原始](raw/B07.zby.stderr.txt) | AttributeError · 9:7（参照 9:7）<br>'Student' object has no attribute 'nmae' · [原始](raw/B07.python.stderr.txt) |
| B08 函数局部变量声明前被读取 | NameError · 3:11（参照 3:11）<br>未定义变量 'value' · [原始](raw/B08.zby.stderr.txt) | UnboundLocalError · 3:11（参照 3:11）<br>cannot access local variable 'value' where it is not associated with a value · [原始](raw/B08.python.stderr.txt) |
| C09 整数与字符串相加 | TypeError · 2:7（参照 2:7）<br>+ 不支持 int 与 string 混合运算 · [原始](raw/C09.zby.stderr.txt) | TypeError · 2:7（参照 2:7）<br>unsupported operand type(s) for +: 'int' and 'str' · [原始](raw/C09.python.stderr.txt) |
| C10 字符串执行减法 | TypeError · 2:7（参照 2:7）<br>运算符 - 不支持 string · [原始](raw/C10.zby.stderr.txt) | TypeError · 2:7（参照 2:7）<br>unsupported operand type(s) for -: 'str' and 'str' · [原始](raw/C10.python.stderr.txt) |
| C11 对整数调用 len | TypeError · 2:5（参照 2:5）<br>len 仅接受 string 或数组 · [原始](raw/C11.zby.stderr.txt) | TypeError · 2:1（参照 2:5）<br>object of type 'int' has no len() · [原始](raw/C11.python.stderr.txt) |
| C12 使用字符串作为数组下标 | TypeError · 3:14（参照 3:14）<br>期望 int，实际 string；不允许隐式转换 · [原始](raw/C12.zby.stderr.txt) | TypeError · 3:7（参照 3:14）<br>list indices must be integers or slices, not str · [原始](raw/C12.python.stderr.txt) |
| C13 修改字符串下标 | TypeError · 3:1（参照 3:1）<br>字符串不可变，不能对字符位置赋值 · [原始](raw/C13.zby.stderr.txt) | TypeError · 3:1（参照 3:1）<br>'str' object does not support item assignment · [原始](raw/C13.python.stderr.txt) |
| D14 用户函数参数不足 | ArgumentError · 3:7（参照 3:7）<br>期望 2 个参数，实际 1 个 · [原始](raw/D14.zby.stderr.txt) | TypeError · 5:7（参照 5:7）<br>add() missing 1 required positional argument: 'b' · [原始](raw/D14.python.stderr.txt) |
| D15 用户函数参数过多 | ArgumentError · 3:7（参照 3:7）<br>期望 2 个参数，实际 3 个 · [原始](raw/D15.zby.stderr.txt) | TypeError · 5:7（参照 5:7）<br>add() takes 2 positional arguments but 3 were given · [原始](raw/D15.python.stderr.txt) |
| D16 将整数变量作为函数调用 | TypeError · 3:1（参照 3:1）<br>变量 'value' 不是可调用函数 · [原始](raw/D16.zby.stderr.txt) | TypeError · 3:1（参照 3:1）<br>'int' object is not callable · [原始](raw/D16.python.stderr.txt) |
| E17 数组读取越界 | IndexError · 3:7（参照 3:7）<br>数组下标越界 · [原始](raw/E17.zby.stderr.txt) | IndexError · 3:7（参照 3:7）<br>list index out of range · [原始](raw/E17.python.stderr.txt) |
| E18 数组赋值越界 | IndexError · 3:1（参照 3:1）<br>数组赋值下标越界 · [原始](raw/E18.zby.stderr.txt) | IndexError · 3:1（参照 3:1）<br>list assignment index out of range · [原始](raw/E18.python.stderr.txt) |
| E19 对空数组执行 pop | ValueError · 3:1（参照 3:1）<br>不能从空数组中 pop 元素 · [原始](raw/E19.zby.stderr.txt) | IndexError · 3:1（参照 3:1）<br>pop from empty list · [原始](raw/E19.python.stderr.txt) |
| E20 结构体初始化缺少必需字段（补充） | ValueError · 3:21（参照 3:21）<br>结构体字段不完整或非法；缺少 ['score']，未知 [] · [原始](raw/E20.zby.stderr.txt) | TypeError · 9:—（参照 9:8）<br>Student.__init__() missing 1 required positional argument: 'score' · [原始](raw/E20.python.stderr.txt) |
| F21 非法整数文本转换 | ValueError · 2:1（参照 2:1）<br>整数文本格式非法 · [原始](raw/F21.zby.stderr.txt) | ValueError · 2:1（参照 2:1）<br>invalid literal for int() with base 10: '12x' · [原始](raw/F21.python.stderr.txt) |
| F22 非法浮点文本转换 | ValueError · 2:1（参照 2:1）<br>浮点文本格式非法 · [原始](raw/F22.zby.stderr.txt) | ValueError · 2:1（参照 2:1）<br>could not convert string to float: '1.2.3' · [原始](raw/F22.python.stderr.txt) |
| F23 除零 | ZeroDivisionError · 2:7（参照 2:7）<br>除数不能为零 · [原始](raw/F23.zby.stderr.txt) | ZeroDivisionError · 2:7（参照 2:7）<br>division by zero · [原始](raw/F23.python.stderr.txt) |
| F24 输入流 EOF | InputError · 2:1（参照 2:1）<br>输入流已结束（EOF） · [原始](raw/F24.zby.stderr.txt) | EOFError · 2:1（参照 2:1）<br>EOF when reading a line · [原始](raw/F24.python.stderr.txt) |
