# ZBY V0.2 开发指南

## 1. ZBY 语言介绍

ZBY 是一门轻量级解释型脚本语言。程序使用 UTF-8 的 `.zby` 文件，顶层语句从上到下执行。解释器先检查整个文件的词法与语法，类型和名称通常在执行时检查。[语言规范](language-spec.md)列出了规则和开放事项。

## 2. 环境安装

安装 Python 3.10 或以上版本。在仓库根目录执行以下命令。可编辑安装会创建 `zby` 命令，并使用工作区中的源码。

```sh
python -m pip install -e .
python -m zby --help
```

也可以直接运行仓库源码。在命令前设置 `PYTHONPATH=src`，PowerShell 中则先执行 `$env:PYTHONPATH = "src"`。

## 3. 第一个 ZBY 程序

将以下内容保存为 `hello.zby`，运行 `zby hello.zby`。执行结果为 `你好，ZBY！`。

```zby
// 字符串与注释可使用中文。
print("你好，ZBY！");
```

## 4. 变量和数据类型

用 `let` 声明类型并提供初始值。变量可重新赋值，赋值必须保持声明的类型。基本类型为 `int`、`float`、`string`、`bool`。复合类型为一维同质数组和结构体。无返回值的函数声明为 `void`。

```zby
let count: int = 2;
let weight: float = 1.5;
let name: string = "小明";
let enabled: bool = true;
count = count + 1;
print(name, count, weight, enabled);
```

## 5. 运算符与表达式

支持算术、比较及 `and`、`or`、`not`。`and` 和 `or` 会短路。不同数值类型需要显式转换，两个整数用 `/` 相除得到 `float`。整除用 `int_div`。比较多个条件时，可用逻辑运算组合。

```zby
let points: int = 91;
let enough: bool = points >= 60 and points <= 100;
print(enough, points / 2, int_div(points, 2));
print(to_float(points) * 0.5);
```

## 6. 条件和循环

用括号包裹条件，用花括号包裹语句块。条件必须为 `bool`。`for` 包含初始化、条件和更新三段，更新段使用普通赋值。`break` 结束当前循环，`continue` 跳到下一轮，`for` 仍执行本轮更新。

```zby
let total: int = 0;
for (let i: int = 0; i < 5; i = i + 1) {
    if (i == 2) {
        continue;
    } else if (i > 3) {
        break;
    } else {
        total = total + i;
    }
}
while (total > 0) {
    print(total);
    total = total - 1;
}
```

## 7. 函数

用 `fn` 定义函数。调用前须先执行其定义，按声明传入参数，通过函数名直接调用。函数可以返回结构体和数组。返回 `void` 的函数可以用 `return;` 提前结束。

```zby
fn doubled(value: int) -> int {
    return value * 2;
}
fn announce() -> void {
    print("计算完成");
}
print(doubled(21));
announce();
```

## 8. 数组

使用 `T[]` 声明数组，元素类型一致，首个元素下标为 0。空数组需要明确的数组类型。数组变量和函数参数共享对象，可用 `clone` 获得独立副本。

```zby
let scores: int[] = [];
push(scores, 80);
push(scores, 95);
let copy: int[] = clone(scores);
copy[0] = 90;
print(scores[0], pop(copy), len(copy));
```

## 9. 结构体

结构体至少声明一个字段。构造时按名称初始化全部字段，可用点号读取及更新。字段可以是数组或已经注册的非递归结构体。

```zby
struct Student {
    name: string;
    scores: int[];
}
let item: Student = Student { name: "阿明", scores: [] };
push(item.scores, 92);
item.name = "小明";
print(item.name, item.scores[0]);
```

## 10. 内置函数

| 函数 | 用途 |
|---|---|
| `print`、`input` | 打印值，读取一行文本。向 `input` 传入字符串可显示提示 |
| `len` | 计算数组元素数或字符串 Unicode 码点数 |
| `push`、`pop` | 从数组尾部追加或删除元素，`pop` 返回被删除的值 |
| `clone` | 深拷贝数组或结构体 |
| `to_int`、`to_float`、`to_string` | 显式转换，按各自签名检查输入类型和格式 |
| `int_div` | 对两个整数执行向负无穷取整的除法 |

```zby
let line: string = input("整数: ");
let number: int = to_int(line);
print("两倍是 " + to_string(number * 2));
```

运行此例时输入 `21`。转换前需要按应用规则判断输入是否合法。输入结束或遇到非法 UTF-8 时，`input` 报 `InputError`。

## 11. 错误诊断

以下示例在第 2 行报告 `TypeError`，诊断包含期望的 `int` 和实际的 `string`。stdout 保留 `开始`，最后一行不执行。

```zby
print("开始");
let score: int = "九十";
print(score);
```

诊断写入 stderr，含源码位置、类别和原因。有可用信息时也会显示源码片段、类型或 ZBY 调用路径。正常执行退出码 0，出错退出码 1。

## 12. CLI 使用

```sh
zby --help
zby examples/scorebook.zby
python -m zby --max-call-depth 64 examples/scorebook.zby
python -m zby.lexer examples/lexer_demo.zby
python -m zby.parser examples/parser_demo.zby --show-ast
```

前两个示例在你的环境中使用已安装的 `zby` 命令。后三个也可在配置 `PYTHONPATH` 后直接从源码运行。Lexer 和 Parser 命令分别用于查看 Token 和 AST。

## 13. 完整示例：学生成绩管理

运行交互应用后，根据菜单输入数字和相应数据。学号唯一，学号和姓名必须非空。成绩必须是 `0` 到 `100` 的十进制整数，不能有空格、正负号或多余的前导零。全班平均分按录入的每条成绩计权。数据保存在本次进程的内存中，以 `0` 正常结束。

| 菜单 | 操作 |
|---|---|
| 1、2 | 新增学生或修改姓名 |
| 3、4 | 录入一条成绩，或查询学生、成绩和个人平均分 |
| 5、6 | 查看全班学生数、成绩条数和平均分，或列出全体学生 |
| 7 | 按学号删除学生及其全部成绩，保留其余学生的登记顺序 |
| 8 | 按个人平均分从高到低排名。同分并列且保留登记顺序，名次如 `1, 1, 3`。无成绩学生不参加排名 |
| 9 | 查看单条成绩的最高分、最低分及所有对应学生。同一学生拥有多条相同极值时，在每个极值下只列一次 |
| 0 | 退出 |

```sh
zby examples/scorebook_app.zby
zby examples/scorebook_app.zby < tests/fixtures/scorebook/normal-input.txt
zby examples/scorebook_app.zby < tests/fixtures/scorebook/invalid-input.txt
zby examples/scorebook_app.zby < tests/fixtures/scorebook/edge-input.txt
```

Windows PowerShell 可以调用 `cmd`，直接重定向 UTF-8 文件字节。

```powershell
cmd /c "zby examples\scorebook_app.zby < tests\fixtures\scorebook\normal-input.txt"
cmd /c "zby examples\scorebook_app.zby < tests\fixtures\scorebook\invalid-input.txt"
cmd /c "zby examples\scorebook_app.zby < tests\fixtures\scorebook\edge-input.txt"
```

正常演示新增两名学生、修改姓名、录入三项成绩，输出个人平均分 `85.0`、全班平均分 `90.0`、最高分 `100` 和最低分 `80`。异常演示验证未知选项、空值、重复或不存在的学号、非法成绩和暂无成绩的提示，随后成功录入 `0`。边界演示输出并列名次 `1, 1, 3, 3`，然后删除首项、中间项、末项及最后剩余学生，重新核对统计。三组均退出 `0`，stderr 为空。

| 流程 | 输入 | 完整 stdout |
|---|---|---|
| 正常 | [正常演示输入](../tests/fixtures/scorebook/normal-input.txt) | [正常演示输出](../tests/fixtures/scorebook/normal-output.txt) |
| 异常 | [异常演示输入](../tests/fixtures/scorebook/invalid-input.txt) | [异常演示输出](../tests/fixtures/scorebook/invalid-output.txt) |
| 边界 | [边界演示输入](../tests/fixtures/scorebook/edge-input.txt) | [边界演示输出](../tests/fixtures/scorebook/edge-output.txt) |

## 14. 项目目录与测试方法

- [src/zby](../src/zby/) 包含词法、语法、AST、解释器和诊断。
- [tests](../tests/) 包含单元测试、语法案例和真实 CLI 测试。
- [examples](../examples/) 包含示例程序及预期报错示例。
- [benchmarks](../benchmarks/) 包含三类性能实验、运行脚本和实测结果。
- [blackbox](../blackbox/) 包含独立用例和规范追踪矩阵。

在仓库根目录完成安装后运行全部测试。

```sh
python -m unittest discover -s tests -v
```

也可直接从仓库运行独立的黑盒验收，无需安装额外依赖。

```text
python blackbox/run.py
python blackbox/run.py --report blackbox-report.json
```

78 个案例按词法、语法、类型、函数、控制流、复合数据、内置函数、数值、输入输出及 CLI 和资源分类。运行器启动真实 CLI，核对退出码、完整 stdout、stderr 及源码诊断位置，并按分类生成汇总。[规则与用例追踪表](../blackbox/README.md#规范追踪矩阵)
