# ZBY 黑盒现场验收演示

建议用 8–10 分钟完成。用约 2 分钟准备环境、运行完整套件，再用 5–7 分钟展示六组短程序及其预期结果，最后用约 1 分钟总结。完整覆盖范围见[自动测试说明](README.md#规范追踪矩阵)。

## 1. 环境准备与启动预检

从仓库根目录打开 PowerShell。使用 Python 3.10 或更新版本，在同一个终端执行以下命令。`PYTHONPATH` 让后续命令直接运行仓库内的解释器。

```powershell
$env:PYTHONPATH = "src"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONDONTWRITEBYTECODE = "1"
python --version
python -m zby --help
```

预期显示 Python 版本及 ZBY 的 CLI 帮助，帮助中包含 `--max-call-depth`。帮助命令退出码为 `0`，stderr 为空。

## 2. 一键运行完整黑盒套件

```powershell
python blackbox/run.py
```

成功时最后一行为 `TOTAL: 80/80 passed, 0 failed`，退出码为 `0`。套件包括 30 个正常案例和 50 个预期报错的案例。预期报错的案例同样要满足输出、退出码和诊断断言。运行器先执行 CLI 启动预检，再逐个运行独立的 ZBY 源程序。

## 3. 六组代表性案例

以下命令均从仓库根目录执行。除特别注明外，案例无需输入，预期退出码为 `0`，stderr 为空。各文本输出示例的末行均以换行符结束。

### A. 基本类型与表达式

源码见 [syntax-arithmetic.zby](cases/syntax-arithmetic.zby) 和 [num-explicit-conversions.zby](cases/num-explicit-conversions.zby)。

```powershell
python -m zby blackbox/cases/syntax-arithmetic.zby
python -m zby blackbox/cases/num-explicit-conversions.zby
```

两条命令分别输出一行。

```text
12 14 -6
-3 42 25.0 true
```

先指着第一份程序手算乘法优先、减法左结合和一元负号，再用第二份程序讲解显式转换、向零截断和指数文本转换。

### B. 数组与结构体

源码见 [data-clone-internal-alias.zby](cases/data-clone-internal-alias.zby)。

```powershell
python -m zby blackbox/cases/data-clone-internal-alias.zby
```

```text
1 8
```

两个结构体字段最初共享同一个数组。复制后写入副本的 `left[0]`，原结构体的 `right[0]` 仍为 `1`，副本的 `right[0]` 读到 `8`。这两次读取展示了 `clone` 隔离原对象、同时保留副本内部共享关系的语义。

### C. 输入输出

源码见 [io-empty-and-unicode.zby](cases/io-empty-and-unicode.zby)。先送入一个空行（LF），再送入一行前后各有一个 ASCII 空格的 `中文`（CRLF）。下面的命令用 Python 标准库向真实 CLI 传递对应字节。

```powershell
@'
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "zby", "blackbox/cases/io-empty-and-unicode.zby"],
    input=b"\n \xe4\xb8\xad\xe6\x96\x87 \r\n",
)
raise SystemExit(result.returncode)
'@ | python -
```

```text
A> B> [] [ 中文 ]
```

讲解 `input` 如何显示提示、识别空行、去掉行终止符并保留普通空格。自动套件还检查 EOF、孤立 CR、非法 UTF-8 和后续行解码失败。

### D. 分支与循环

源码见 [control-if-elif.zby](cases/control-if-elif.zby) 和 [control-for-continue.zby](cases/control-for-continue.zby)。

```powershell
python -m zby blackbox/cases/control-if-elif.zby
python -m zby blackbox/cases/control-for-continue.zby
```

第一条命令只输出 `2`。第二条命令输出四行。

```text
0
1
3
4
```

第一份程序展示条件链只执行第一个满足条件的分支。第二份程序跳过 `2`，讲解 `continue` 如何跳过循环体的剩余语句并继续执行 `for` 的更新语句。

### E. 函数定义和直接调用

源码见 [fn-zero-and-nested.zby](cases/fn-zero-and-nested.zby) 和 [fn-access-return.zby](cases/fn-access-return.zby)。

```powershell
python -m zby blackbox/cases/fn-zero-and-nested.zby
python -m zby blackbox/cases/fn-access-return.zby
```

两条命令分别输出 `5` 和 `4`。第一份程序展示零实参调用和把调用结果用作实参。第二份程序用 `values()[0].value` 读取返回数组中的结构体字段。结合 DD-079 讲解通过函数标识符发起调用，以及调用结束后如何对返回值继续做下标和字段读取。

### F. 错误诊断与中断

源码见 [type-implicit-conversion.zby](cases/type-implicit-conversion.zby) 和 [cli-first-error-keeps-output.zby](cases/cli-first-error-keeps-output.zby)。

```powershell
python -m zby blackbox/cases/type-implicit-conversion.zby
python -m zby blackbox/cases/cli-first-error-keeps-output.zby
```

两条命令的预期退出码均为 `1`。第一条 stdout 为空。其 stderr 首行定位到源码第 1 行第 18 列，类别为 `TypeError`，详情包含 `期望类型：int` 和 `实际类型：float`。第二条 stdout 恰好一行 `before`。其 stderr 首行定位到第 2 行第 7 列，类别为 `ZeroDivisionError`，原因是 `除数不能为零`。诊断文件路径取决于运行环境。

用第一份程序讲解错误类别、源码坐标和类型字段，再用第二份程序说明运行时错误会终止后续执行，已经输出的内容仍然保留。

## 4. 常见现场问题

| 现象 | 处理 |
|---|---|
| 提示 `No module named zby` | 确认当前目录为仓库根目录，在同一个终端重新运行环境设置与帮助命令。 |
| 完整套件显示启动预检失败或预检超时 | 查看预检消息，先单独验证帮助命令。未运行的案例会单独计数。 |
| 完整套件显示基础设施错误 | 按提示检查 Python 子进程、案例清单与源码的一一对应关系，或可选报告路径的写权限。 |
| 案例超时或断言不符 | 按运行器给出的案例编号定位源码和清单，区分超时与 stdout、stderr 或退出码不符。 |
| 输入演示等待输入 | 用 C 组的完整命令一次传入两行字节。 |
| F 组显示错误并退出 `1` | 对照预期位置、类别和 stdout。完整套件会将符合预期的负例记为通过。 |

## 5. 演示总结

以一键套件汇总说明覆盖范围，再用现场程序串联两点。第一，ZBY 能组合数据类型、控制流、函数和输入输出来编写程序。第二，错误案例可以自动验证错误类别、源码位置、程序中断和已产生的输出。
