"""与 ZBY 源文件逐项对应的 Python 实现。"""
import sys


def arithmetic(size):
    i = 0
    total = 0
    while i < size:
        total = total + (i * i) % 97
        i = i + 1
    print(total)


def arrays(size):
    values = []
    i = 0
    while i < size:
        values.append(i % 113)
        i = i + 1

    count = len(values)
    total = 0
    i = 0
    while i < count:
        if values[i] % 2 == 0:
            values[i] = values[i] + 3
        total = total + values[i]
        i = i + 1
    print(total, count)


def bump(value):
    return value + 3


def twice(value):
    return value * 2


def calls(size):
    i = 0
    total = 0
    while i < size:
        total = total + twice(bump(i))
        i = i + 1
    print(total)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    cases = {"arithmetic": arithmetic, "arrays": arrays, "calls": calls}
    cases[sys.argv[1]](int(input()))
