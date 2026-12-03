# 诊断评分材料

按下列顺序独立阅读。系统代码为 A、B。评分依据见评分说明。

## Q01 · B

```text
source:2:7: TypeError: 运算符 - 不支持 string
  2 | print("4" - "1");
    |       ^^^^^^^^^
期望类型：int 或 float
实际类型：string
```

## Q02 · A

```text
Traceback (most recent call last):
  File "source", line 6, in <module>
    read_local()
    ~~~~~~~~~~^^
  File "source", line 3, in read_local
    print(value)
          ^^^^^
UnboundLocalError: cannot access local variable 'value' where it is not associated with a value
```

## Q03 · A

```text
  File "source", line 2
    ?
    ^
SyntaxError: invalid syntax
```

## Q04 · B

```text
source:2:1: LexError: 非法字符 U+003F
  2 | ?
    | ^
```

## Q05 · A

```text
Traceback (most recent call last):
  File "source", line 5, in <module>
    print(add(2, 3, 4))
          ~~~^^^^^^^^^
TypeError: add() takes 2 positional arguments but 3 were given
```

## Q06 · B

```text
source:3:1: TypeError: 字符串不可变，不能对字符位置赋值
  3 | text[0] = "x";
    | ^^^^^^^
期望类型：数组
实际类型：string
```

## Q07 · A

```text
  File "source", line 2
    print(42
         ^
SyntaxError: '(' was never closed
```

## Q08 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    value()
    ~~~~~^^
TypeError: 'int' object is not callable
```

## Q09 · B

```text
source:3:21: ValueError: 结构体字段不完整或非法；缺少 ['score']，未知 []
  3 | let item: Student = Student { name: "Ada" };
    |                     ^^^^^^^^^^^^^^^^^^^^^^^
```

## Q10 · B

```text
source:3:1: NameError: 函数 'announcee' 在调用时尚未注册
  3 | announcee();
    | ^^^^^^^^^^^
```

## Q11 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    len(3)
    ~~~^^^
TypeError: object of type 'int' has no len()
```

## Q12 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    values.pop()
    ~~~~~~~~~~^^
IndexError: pop from empty list
```

## Q13 · A

```text
Traceback (most recent call last):
  File "source", line 9, in <module>
    print(item.nmae)
          ^^^^^^^^^
AttributeError: 'Student' object has no attribute 'nmae'
```

## Q14 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    text[0] = "x"
    ~~~~^^^
TypeError: 'str' object does not support item assignment
```

## Q15 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    input()
    ~~~~~^^
EOFError: EOF when reading a line
```

## Q16 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    values[2] = 7
    ~~~~~~^^^
IndexError: list assignment index out of range
```

## Q17 · B

```text
source:2:20: LexError: 字符串不能直接跨行；请使用 \n 转义
  2 | print("unfinished);
    |                    ^
```

## Q18 · B

```text
source:3:7: IndexError: 数组下标越界
  3 | print(values[2]);
    |       ^^^^^^^^^
```

## Q19 · B

```text
source:3:14: TypeError: 期望 int，实际 string；不允许隐式转换
  3 | print(values["0"]);
    |              ^^^
期望类型：int
实际类型：string
```

## Q20 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    print(values[2])
          ~~~~~~^^^
IndexError: list index out of range
```

## Q21 · B

```text
source:3:7: ArgumentError: 期望 2 个参数，实际 1 个
  3 | print(add(2));
    |       ^^^^^^
```

## Q22 · B

```text
source:2:1: ValueError: 整数文本格式非法
  2 | to_int("12x");
    | ^^^^^^^^^^^^^
```

## Q23 · A

```text
  File "source", line 2
    print("unfinished)
          ^
SyntaxError: unterminated string literal (detected at line 2)
```

## Q24 · B

```text
source:4:7: NameError: 结构体 Student 不存在字段 'nmae'
  4 | print(item.nmae);
    |       ^^^^^^^^^
```

## Q25 · B

```text
source:2:5: TypeError: len 仅接受 string 或数组
  2 | len(3);
    |     ^
期望类型：string 或数组
实际类型：int
```

## Q26 · B

```text
source:2:11: SyntaxError: 此处期望表达式，实际为 ')'
  2 | print(1 + );
    |           ^
```

## Q27 · B

```text
source:2:7: TypeError: + 不支持 int 与 string 混合运算
  2 | print(3 + "2");
    |       ^^^^^^^
期望类型：同类型的 int 或 float 或 string
实际类型：int 与 string
```

## Q28 · B

```text
source:3:11: NameError: 未定义变量 'value'
  3 |     print(value);
    |           ^^^^^
调用路径（外层 → 内层）：
  read_local() @ 6:1
```

## Q29 · B

```text
source:3:1: TypeError: 变量 'value' 不是可调用函数
  3 | value();
    | ^^^^^^^
期望类型：函数
实际类型：int
```

## Q30 · A

```text
Traceback (most recent call last):
  File "source", line 9, in <module>
    item = Student(name="Ada")
TypeError: Student.__init__() missing 1 required positional argument: 'score'
```

## Q31 · B

```text
source:2:7: ZeroDivisionError: 除数不能为零
  2 | print(1 / 0);
    |       ^^^^^
```

## Q32 · B

```text
source:2:1: InputError: 输入流已结束（EOF）
  2 | input();
    | ^^^^^^^
```

## Q33 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    float("1.2.3")
    ~~~~~^^^^^^^^^
ValueError: could not convert string to float: '1.2.3'
```

## Q34 · B

```text
source:3:1: ValueError: 不能从空数组中 pop 元素
  3 | pop(values);
    | ^^^^^^^^^^^
```

## Q35 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    print(totl)
          ^^^^
NameError: name 'totl' is not defined. Did you mean: 'total'?
```

## Q36 · B

```text
source:3:7: ArgumentError: 期望 2 个参数，实际 3 个
  3 | print(add(2, 3, 4));
    |       ^^^^^^^^^^^^
```

## Q37 · A

```text
Traceback (most recent call last):
  File "source", line 5, in <module>
    print(add(2))
          ~~~^^^
TypeError: add() missing 1 required positional argument: 'b'
```

## Q38 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    int("12x")
    ~~~^^^^^^^
ValueError: invalid literal for int() with base 10: '12x'
```

## Q39 · B

```text
source:2:1: ValueError: 浮点文本格式非法
  2 | to_float("1.2.3");
    | ^^^^^^^^^^^^^^^^^
```

## Q40 · B

```text
source:3:7: NameError: 未定义变量 'totl'
  3 | print(totl);
    |       ^^^^
```

## Q41 · A

```text
Traceback (most recent call last):
  File "source", line 3, in <module>
    print(values["0"])
          ~~~~~~^^^^^
TypeError: list indices must be integers or slices, not str
```

## Q42 · B

```text
source:3:1: IndexError: 数组赋值下标越界
  3 | values[2] = 7;
    | ^^^^^^^^^
```

## Q43 · A

```text
  File "source", line 2
    print(1 + )
              ^
SyntaxError: invalid syntax
```

## Q44 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    print(1 / 0)
          ~~^~~
ZeroDivisionError: division by zero
```

## Q45 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    print(3 + "2")
          ~~^~~~~
TypeError: unsupported operand type(s) for +: 'int' and 'str'
```

## Q46 · A

```text
Traceback (most recent call last):
  File "source", line 2, in <module>
    print("4" - "1")
          ~~~~^~~~~
TypeError: unsupported operand type(s) for -: 'str' and 'str'
```

## Q47 · A

```text
Traceback (most recent call last):
  File "source", line 5, in <module>
    announcee()
    ^^^^^^^^^
NameError: name 'announcee' is not defined. Did you mean: 'announce'?
```

## Q48 · B

```text
source:3:1: SyntaxError: 期望 ')'，实际为 文件结束
  3 | 
    | ^
```
