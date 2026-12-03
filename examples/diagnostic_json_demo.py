"""把 ZBY 的 JSON 诊断转换为可交给助手的修复任务。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent


def location(source):
    start, end = source["start"], source["end"]
    file = source["file"] or "无源文件"
    if start is None or end is None:
        return file
    return (f"{file}，第 {start['line']} 行第 {start['column']} 列"
            f"至第 {end['line']} 行第 {end['column']} 列（结束位置不含）"
            f"，源码偏移 [{start['offset']}, {end['offset']})")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="要诊断的 ZBY 程序")
    args = parser.parse_args()
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "zby", "--diagnostic-format", "json", str(args.source)],
            env=env, input=b"", capture_output=True, timeout=5,
        )
    except subprocess.TimeoutExpired:
        parser.exit(1, "运行超过 5 秒。\n")
    if result.returncode == 0:
        print("程序成功运行，无需生成修复任务。")
        return 0
    try:
        error = json.loads(result.stderr.decode("utf-8"))
        if error["schema_version"] != 1:
            raise ValueError("目前仅支持 schema_version 1")
        lines = [
            "修复任务：根据以下 ZBY 诊断给出最小修改，并说明如何验证。",
            f"错误类别：{error['kind']}",
            f"源码范围：{location(error['source'])}",
            f"原因：{error['message']}",
            f"期望类型：{error['expected_type'] or '未提供'}",
            f"实际类型：{error['actual_type'] or '未提供'}",
        ]
        if error["help"]:
            lines.append(f"解释器提示：{error['help']}")
        for related in error["related"]:
            lines.append(f"关联位置：{location(related['source'])}，{related['message']}")
        for frame in error["call_stack"]:
            lines.append(f"调用位置：{frame['function']}，{location(frame['source'])}")
    except (ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"无法解析 ZBY 诊断：{exc}\n")
    # Treat diagnostic values as text, including any decoded control characters.
    print("\n".join("".join(char if char.isprintable() else f"\\u{ord(char):04X}" for char in line)
                    for line in lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
