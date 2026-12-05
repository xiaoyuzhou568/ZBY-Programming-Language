# ZBY 使用与程序开发指南

本指南面向第一次用 ZBY 写程序的人。读者只需会保存文本文件、在终端切换目录。不熟悉编程时，可以逐节输入示例，每次先预测输出，再运行核对。

| 内容 | 适用版本 |
| --- | --- |
| 语言语法与运行语义 | V0.2，已冻结 |
| 结构化 JSON 诊断 | V0.3 |
| 实验工具及数据 | 以各实验自己的说明为准 |

## 1. 认识 ZBY

ZBY 适合编写教学练习、命令行小工具和处理结构化数据的脚本。程序从顶层第一条语句开始执行，无需定义 `main()`。类型声明让读者能从源码知道数据的形态，错误诊断会指出解释器在哪里发现了问题。

| 想做什么 | 本指南从哪里开始 |
| --- | --- |
| 保存和计算金额、数量或文本 | §3 的变量与表达式 |
| 根据条件判断、重复处理输入 | §4 的分支、循环与函数 |
| 保存多条记录并查询字段 | §5 的数组与结构体 |
| 编写可交互的命令行应用 | §6 的输入输出和 §8 的成绩管理 |

### 当前版本支持与限制

| 能力 | V0.2 语言能力 |
| --- | --- |
| 整数、浮点数、字符串、布尔值 | 支持，变量声明需要显式类型与初始值。 |
| 一维同质数组和结构体 | 支持，结构体字段可保存数组。 |
| 条件、循环和函数 | 支持，通过函数名直接调用。 |
| 基本输入输出 | 支持，从标准输入读取并向标准输出打印。 |
| 文件持久化、第三方库和图形界面 | 当前语言没有对应的内置接口。 |
| 多维数组类型 | 不支持 `int[][]` 等写法。 |
| 对象方法调用和函数值 | 不支持。可以把对象作为实参传给具名函数。 |
| 异常捕获与字符串切片 | 不支持 `try/catch` 和切片。字符串可用下标读取单个码点。 |

课程应用使用标准输入和标准输出。记录保存在本次运行的内存中，程序退出即丢失。开始设计新应用时，可先查阅 [语言能力边界](language-spec.md#14-语言能力边界)。

## 2. 快速开始

1. 安装 Python 3.10 或以上版本，在终端运行 `python --version` 确认可用。
2. 进入包含 `pyproject.toml` 的 ZBY 仓库根目录，运行 `python -m pip install -e .` 安装本地 CLI。
3. 新建 UTF-8 文件 `hello.zby`，写入下面的程序。

```zby
// 字符串和单行注释可以使用中文。
print("你好，ZBY！");
```

在终端运行 `zby hello.zby`，应输出一行 `你好，ZBY！`。也可以运行 `python -m zby hello.zby`。如果未安装 CLI，可以直接加载仓库源码。

```powershell
$env:PYTHONPATH = "src"
python -m zby hello.zby
```

Bash 中，等价命令为 `PYTHONPATH=src python -m zby hello.zby`。以下章节的代码块均可分别保存为独立的 `.zby` 文件，用同样方式运行。

## 3. 基础语法

### 变量和类型

从记录库存开始。`let stock: int = 12;` 同时说明变量名、类型和初始值。补货时直接给 `stock` 赋新值。

```zby
let stock: int = 12;
let added: int = 5;
stock = stock + added;
print("库存", stock);
print(stock / 2, int_div(stock, 2));
```

```text
库存 17
8.5 8
```

从值的用途选择类型。库存数量用 `int`，平均数可以用 `float`，商品名用 `string`，是否缺货用 `bool`。每个 `let` 都要写类型、初始值和分号。补货改变 `stock` 的值，后续赋值仍须给出整数。[变量和类型](language-spec.md#3-变量和类型)

### 选对运算

库存程序用 `/` 得到每组的浮点平均数量，用 `int_div` 得到完整分组数。拼接文本和数字时，先用 `to_string`。需要让整型和浮点值一起运算时，显式统一类型。[运算符与类型矩阵](language-spec.md#43-合法操作数与结果类型) · [显式转换](language-spec.md#103-显式类型转换)

**练习**。在库存程序后增加一行，用变量计算并输出 `库存=17`。修改补货量后，确认两处库存数字都会随之改变。

补货量改为 `8` 时，参考输出如下。

```text
库存 20
10.0 10
库存=20
```

## 4. 程序控制

为三条成绩判断是否达标。把判断单独放入函数，以后菜单或统计程序也可以调用它。

```zby
fn passed(score: int, threshold: int) -> bool {
    return score >= threshold;
}

for (let score: int = 58; score <= 62; score = score + 2) {
    if (passed(score, 60)) {
        print(score, "达标");
    } else {
        print(score, "待达标");
    }
}
```

```text
58 待达标
60 达标
62 达标
```

条件必须得到 `bool`，用括号和花括号写出条件与块。固定迭代范围可用 `for`，直到某个条件改变才结束时可用 `while`。更新写成 `score = score + 2`。用 `break;` 结束当前循环，用 `continue;` 跳过当前轮余下的代码。

`passed` 的两个参数和返回值都有类型。把函数定义放在第一次调用之前，通过名字直接调用，例如 `passed(58, 60)`。想同时检查分数的上下限时，用 `a <= score and score <= b`。[函数与作用域](language-spec.md#8-函数与作用域) · [控制流](language-spec.md#9-控制流)

**练习**。下面是返回字符串的起始写法。先运行程序，再扩展 `status`，使 90 分及以上返回 `优秀`。

```zby
fn status(score: int) -> string {
    if (score < 60) {
        return "待达标";
    }
    return "达标";
}

print(status(59));
print(status(60));
print(status(89));
print(status(90));
```

扩展后的参考输出如下。留意 60 和 90 是否进入了正确的分支。

```text
待达标
达标
达标
优秀
```

## 5. 数据组织

### 用数组存一组成绩

有多条同类型成绩时，用 `int[]` 保存。下标从 0 开始。对长度未知的数组，先检查是否有元素，再访问首项。

```zby
let scores: int[] = [80, 90, 75];
push(scores, 88);

if (len(scores) > 0) {
    print("首项", scores[0]);
}
let index: int = 0;
while (index < len(scores)) {
    print(scores[index]);
    index = index + 1;
}
```

输出先是 `首项 80`，接着逐行输出 `80`、`90`、`75` 和 `88`。从空数组开始时，使用 `let scores: int[] = [];` 提供元素类型。`push` 向末尾添加，`pop` 删除并返回末尾元素，调用前要确保数组非空。

### 用结构体把相关字段放在一起

当一名学生同时有姓名和一组成绩时，用结构体把两类数据绑定成一条记录。创建记录时按字段名填写，使用点号访问字段。

```zby
struct Student {
    name: string;
    scores: int[];
}

let student: Student = Student { name: "小明", scores: [] };
push(student.scores, 92);
print(student.name, student.scores[0]);
```

完整输出为一行 `小明 92`。要保存多名学生，可以创建 `Student[]`。字段中也能包含数组，因此可以用 `students[index].scores` 找到某人的成绩。

**练习**。加入第二条学生记录，先用 `len` 判断每人是否有成绩。对有成绩的人输出姓名和最新一项，没有成绩的人输出姓名和 `暂无成绩`。

保留小明的 `92` 分，加入暂无成绩的小红，参考输出如下。

```text
小明 92
小红 暂无成绩
```

## 6. 输入输出

让程序读取商品名和数量。`input` 返回字符串。需要算术时，用 `to_int` 把已知合法的数字文本转成整数。

```zby
let product: string = input("商品: ");
let quantity: int = to_int(input("数量: "));
print(product, quantity * 2);
```

交互时先输入 `笔记本`，再输入 `3`。结果行是 `笔记本 6`。若从文件重定向输入，且只看程序自己的 stdout，完整字节对应 `商品: 数量: 笔记本 6\n`。提示写入 stdout 并立即显示，末尾不会自动换行，终端额外回显的输入来自终端本身。

`print` 在参数之间放一个空格，末尾写换行。例如 `print("库存", 12);` 输出 `库存 12`。如果需要精确的其他分隔形式，构造一个字符串，如 `print("库存=" + to_string(12));`。空输入行会返回空字符串，输入结束会产生 `InputError`。程序接受非数字输入时，应在转换前按用途验证文本。

**练习**。把商品程序改成只输出一行 `笔记本=6`，移除输入提示，比较交互输入与文件重定向得到的结果。

再用 `橡皮`、`4` 两行作输入，参考输出为 `橡皮=8`，末尾有一个换行。程序的 stdout 中没有提示文字。

## 7. 错误处理与调试

把下面故意写错的程序存为 `type_error.zby`。

```zby
print("准备");
let score: int = "90";
print(score);
```

程序先向 stdout 输出 `准备`，再在第 2 行向 stderr 报 `TypeError`，提示期望 `int`、实际 `string`，退出码为 1。如果值来自输入，按业务规则验证后用 `to_int` 转换。若是已知整数常量，写成 `90`。修复后既用原场景复测，也换一组数据，避免修复只对某个值有效。

| 看到的错误 | 先检查什么 |
| --- | --- |
| `LexError` | 源码中有非法字符或字面量。检查双引号是否闭合、转义是否支持，也检查数字写法。 |
| `SyntaxError` | `let` 是否包含显式类型，分号和括号是否配对，列表末尾是否多写逗号。语法错误会在任何顶层语句执行前被拦截。 |
| `NameError` | 变量拼写、可见作用域及声明顺序。确认函数在调用之前已注册。 |
| `TypeError` | 比较实际值和期望类型，检查输入转换、形参和返回类型。 |
| `ArgumentError` | 核对函数签名、实参顺序和数量。 |
| `IndexError` | 核对下标与当前数组长度。输入编号如果从 1 开始，应在访问前换算为下标。 |
| `ValueError` | 输入或操作的值不符合要求。数字转换失败时，检查前后空格、字符、前导零和可表示范围。 |
| `ZeroDivisionError` | 除数为零。求平均值时先检查有效记录数量，确认大于零后再做除法。 |
| `InputError` | 检查输入是否已经结束、是否为 UTF-8，或输出管道是否关闭。 |
| `ResourceError` | 检查递归终止条件与实际调用深度。 |

先用默认文本诊断定位错误，再运行修复后的程序核对完整输出。编写接收诊断的工具时，可用 `python -m zby --diagnostic-format json type_error.zby`，从 stderr 读取 JSON。[错误与退出行为](language-spec.md#11-错误与退出行为) · [JSON 诊断协议](language-spec.md#113-v03-json-诊断协议)

## 8. 综合项目：学生成绩管理

### 先做一个能复测的小版本

先实现记录和计算，再增加交互菜单。这个练习的输入依次是姓名、成绩条数、每条成绩各一行。条数和成绩行应是可转换为整数的文本。超出 0～100 的成绩跳过，零条有效成绩时显示 `暂无成绩`。先设计 `Student` 和求和函数，再把输入、筛选、汇总连接起来。

```zby
struct Student {
    name: string;
    scores: int[];
}

fn sum_scores(scores: int[]) -> int {
    let total: int = 0;
    for (let i: int = 0; i < len(scores); i = i + 1) {
        total = total + scores[i];
    }
    return total;
}

let student: Student = Student { name: input(), scores: [] };
let count: int = to_int(input());

if (count < 0) {
    print("成绩条数不能为负");
} else {
    for (let i: int = 0; i < count; i = i + 1) {
        let score: int = to_int(input());
        if (score < 0 or score > 100) {
            print("成绩超出范围");
        } else {
            push(student.scores, score);
        }
    }
    if (len(student.scores) == 0) {
        print("暂无成绩");
    } else {
        print("平均分", student.name, sum_scores(student.scores) / len(student.scores));
    }
}
```

先用 `小明`、`2`、`80`、`100` 四行，得到 `平均分 小明 90.0`。再试零条成绩，以及一条越界成绩和一条合法的 0 分。后两组分别检查除零保护与筛选是否误删有效的零分。

### 读懂完整成绩管理应用

完整应用用 `Student[]` 保存学生，学号是查询、修改、录入和删除的共同入口。阅读源码时，可以按下列顺序跟踪一次录入，再看报表怎样复用同一批数据。[完整应用源码](../examples/scorebook_app.zby)

| 想理解的流程 | 从这里阅读 |
| --- | --- |
| 数据怎么组织 | `Student` 保存学号、姓名和成绩数组，`RankEntry` 保存排名所需的成绩总分和条数。 |
| 一次录入怎么走 | 菜单调用 `record_score`，`select_student` 和 `find_student` 查学号，`valid_score` 检查文本，转换后再追加。 |
| 怎样修改和删除 | `change_name` 更新记录字段，`remove_student` 左移后续元素再弹出尾项，保留剩余名单顺序。 |
| 怎样统计和排名 | `sum_scores` 为个人与全班统计提供总分。`show_ranking` 比较两个平均分时使用整数交叉相乘，保留同分顺序。 |
| 怎样组织交互 | 顶层 `while` 用菜单项分发函数，输入 `0` 退出。数据只保存在本次运行中。 |

菜单包括新增和改名（1、2）、录入和查询（3、4）、全班统计和名单（5、6）、删除（7）、平均分排名（8）、最高与最低成绩（9）。从仓库根目录运行 `zby examples/scorebook_app.zby`。要复现完整演示，可把下面命令中的文件名换成对应的输入文件。

```sh
zby examples/scorebook_app.zby < tests/fixtures/scorebook/normal-input.txt
```

```powershell
cmd /c "zby examples\scorebook_app.zby < tests\fixtures\scorebook\normal-input.txt"
```

| 演示 | 可以观察到的行为 | 复现材料 |
| --- | --- | --- |
| 正常 | 新增、改名、录入、查询。个人平均分 `85.0`，全班平均分 `90.0`。 | [输入](../tests/fixtures/scorebook/normal-input.txt) · [完整 stdout](../tests/fixtures/scorebook/normal-output.txt) |
| 异常 | 拒绝非法菜单、空值、重复学号和错误成绩，随后仍可录入 `0`。 | [输入](../tests/fixtures/scorebook/invalid-input.txt) · [完整 stdout](../tests/fixtures/scorebook/invalid-output.txt) |
| 边界 | 并列名次 `1, 1, 3, 3`，删除首项、中间项、末项后重新统计。 | [输入](../tests/fixtures/scorebook/edge-input.txt) · [完整 stdout](../tests/fixtures/scorebook/edge-output.txt) |

## 9. 进阶参考

**作用域。** 当菜单函数里也有 `name` 或 `score` 时，追踪当前读到的是形参、块内变量还是全局变量。[词法作用域与名称](language-spec.md#82-词法作用域与名称)

**共享对象。** 在成绩数组上直接修改会影响持有同一对象的记录。若要试算并保留原记录，用 `clone` 得到独立副本，再修改副本。[变量与共享引用](language-spec.md#3-变量和类型) · [深拷贝契约](language-spec.md#101-签名结果和错误)

**数值边界。** 需要比较成绩平均值是否相等时，可沿用完整应用的做法，用整数交叉相乘。需要了解浮点计算和显示的边界时，查阅规范中的数值语义、值显示和转换规则。[数值语义](language-spec.md#42-数值和比较语义) · [值的显示](language-spec.md#102-字节流与值的显示)

## 10. 参考资料

- 查完整正式规则和默认文法。[语言规范](language-spec.md) · [规范 §13](language-spec.md#13-完整默认文法)
- 查目前仍开放的规则、设计理由和验收用例。[规范 §12](language-spec.md#12-尚未冻结的边界) · [设计决策](design-decisions.md) · [符合性案例](conformance-cases.md)
- 查完整应用的开发过程和实际验证记录。[应用开发记录](agent-development-record.md)
- 为编程 Agent 提供规则和验证流程，或了解解释器如何维护。[Agent 编码与修复指南](agent-guide.md) · [解释器贡献指南](../CONTRIBUTING.md)
