"""对固定实验 B 案例验证 V0.3 文本及 JSON，并比较独立标注的主范围。"""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import unicodedata


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEYS = {"schema_version", "kind", "message", "source", "expected_type", "actual_type",
        "help", "related", "call_stack"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_location(location, source=None, filename=None):
    require(type(location) is dict and location.keys() == {"file", "start", "end"}, "source 字段结构不符")
    file, start, end = location["file"], location["start"], location["end"]
    require(file is None or isinstance(file, str), "source.file 类型不符")
    if filename is not None:
        require(file == filename, "source.file 与实际源文件不符")
    if start is None or end is None:
        require(start is None and end is None and source is None, "位置必须同时可用或同时为空")
        return
    for point in (start, end):
        require(type(point) is dict and point.keys() == {"line", "column", "offset"}, "位置字段结构不符")
        require(all(type(point[key]) is int for key in point), "位置坐标必须是整数")
        require(point["line"] >= 1 and point["column"] >= 1 and point["offset"] >= 0, "位置坐标越界")
        if source is not None:
            require(point["offset"] <= len(source), "位置偏移超出源码长度")
            prefix = source[:point["offset"]].removeprefix("\ufeff")
            line = prefix.count("\n") + 1
            column = len(prefix.rsplit("\n", 1)[-1]) + 1
            require((point["line"], point["column"]) == (line, column), "位置坐标和 Unicode 偏移不一致")
    require(start["offset"] <= end["offset"], "结束位置早于起始位置")


def parse_diagnostic(stderr, source=None, filename=None):
    text = stderr.decode("utf-8")
    require(text.endswith("\n") and text.count("\n") == 1, "stderr 必须有且只有一行 JSON")
    require(all(char == "\n" or unicodedata.category(char) != "Cc" for char in text),
            "JSON 诊断含原始控制字符")
    doc = json.loads(text)
    require(type(doc) is dict and doc.keys() == KEYS, "诊断顶层结构不符")
    require(type(doc["schema_version"]) is int and doc["schema_version"] == 1, "schema_version 不符")
    for key in ("kind", "message"):
        require(isinstance(doc[key], str) and bool(doc[key]), f"{key} 必须是非空字符串")
    for key in ("expected_type", "actual_type", "help"):
        require(doc[key] is None or isinstance(doc[key], str), f"{key} 类型不符")
    check_location(doc["source"], source, filename)
    for key, label in (("related", "message"), ("call_stack", "function")):
        require(type(doc[key]) is list, f"{key} 必须是数组")
        for entry in doc[key]:
            require(type(entry) is dict and entry.keys() == {label, "source"}, f"{key} 项结构不符")
            require(isinstance(entry[label], str) and bool(entry[label]), f"{key} 项缺少 {label}")
            check_location(entry["source"], source, filename)
    return doc


def annotated_range(source, annotation):
    line, column, literal = annotation
    lines = source.split("\n")
    offset = sum(len(previous) + 1 for previous in lines[:line - 1]) + column - 1
    actual = lines[line - 1][column - 1:column - 1 + len(literal)]
    require(actual == literal and column <= len(lines[line - 1]) + 1,
            f"固定夹具与独立标注不符：{annotation!r}，实际为 {actual!r}")
    return {
        "file": "program.zby",
        "start": {"line": line, "column": column, "offset": offset},
        "end": {"line": line, "column": column + len(literal), "offset": offset + len(literal)},
    }


def compare_case(case, expectation, baseline, env):
    path = HERE / case["zby"]["file"]
    source = path.read_bytes().decode("utf-8")
    expected_source = annotated_range(source, expectation["primary"])
    expected_out = b"before\n" if case["before"] else b""
    cli = [sys.executable, "-m", "zby"]
    text, machine = [subprocess.run(cli + flags + [path.name], cwd=path.parent, env=env, timeout=5,
                                   input=case["stdin"].encode(), capture_output=True)
                     for flags in ([], ["--diagnostic-format", "json"])]
    for run in (text, machine):
        require(run.returncode == 1 and run.stdout == expected_out, "退出码或程序 stdout 不符")
        require(b"Traceback" not in run.stderr, "stderr 泄漏宿主调用栈")
    doc = parse_diagnostic(machine.stderr, source, path.name)
    require(doc["kind"] == case["zby"]["expected_category"], "诊断类别不符")
    require(doc["source"] == expected_source, f"主范围应为 {expected_source}，实际为 {doc['source']}")
    require([doc["expected_type"], doc["actual_type"]] == expectation.get("types", [None, None]),
            "期望类型或实际类型不符")
    require(bool(doc["help"]) == expectation.get("help_required", False), "修复提示的有无不符")
    require([item["source"] for item in doc["related"]] ==
            [annotated_range(source, x) for x in expectation.get("related", [])], "关联范围不符")
    require([[frame["function"], frame["source"]] for frame in doc["call_stack"]] ==
            [[name, annotated_range(source, annotation)]
             for name, *annotation in expectation.get("call_stack", [])], "调用路径不符")
    lines = text.stderr.decode("utf-8").split("\n")
    line, column, literal = expectation["primary"]
    prefix = f"{path.name}:{line}:{column}: {doc['kind']}: "
    require(lines[0] == prefix + doc["message"], "文本首行与内部诊断不符")
    excerpt = source.split("\n")[line - 1]
    marker = f"  {' ' * len(str(line))} | {' ' * (column - 1)}{'^' * max(1, len(literal))}"
    require(lines[1:3] == [f"  {line} | {excerpt}", marker], "文本标记未精准覆盖人工标注范围")
    if doc["expected_type"] is not None:
        require(f"期望类型：{doc['expected_type']}" in lines and f"实际类型：{doc['actual_type']}" in lines,
                "文本诊断缺少类型字段")
    for item in doc["related"]:
        point = item["source"]["start"]
        require(f"关联位置 {point['line']}:{point['column']}：{item['message']}" in lines,
                "文本诊断缺少关联位置")

    old = baseline["diagnostic"]
    old_range = [old["line"], old["column"], old["line"], old["end_column"] + 1]
    new_range = [line, column, line, column + len(literal)]
    return {
        "case_id": case["id"], "kind": doc["kind"], "expected": expected_source,
        "v02_visible_range": old_range, "v03_range": doc["source"],
        "v02_exact": old_range == new_range, "v03_exact": True,
        "stdout_preserved": True, "json_valid": True, "key_fields_complete": True,
    }


def compare_all():
    baseline = json.loads((HERE / "results/results.json").read_bytes())
    old = {row["case_id"]: row for row in baseline["records"] if row["system"] == "zby"}
    cases = json.loads((HERE / "cases.json").read_bytes())
    expected = json.loads((HERE / "v03-expected-ranges.json").read_bytes())
    require(len(cases) == len(expected) == len(old) == 24, "固定 24 组案例不完整")
    require(set(expected) == set(old) == {case["id"] for case in cases}, "案例编号不齐")
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8",
               PYTHONDONTWRITEBYTECODE="1")
    records = []
    for case in cases:
        identifier = case["id"]
        try:
            records.append(compare_case(case, expected[identifier], old[identifier], env))
        except (ValueError, subprocess.TimeoutExpired) as error:
            raise ValueError(f"{identifier} {case['intent']}：{error}") from error
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="将客观对照数据保存为 JSON")
    args = parser.parse_args()
    try:
        records = compare_all()
    except ValueError as error:
        parser.exit(1, f"{error}\n")
    fields = ("v02_exact", "v03_exact", "stdout_preserved", "json_valid", "key_fields_complete")
    summary = {"pairs": len(records), **{key: sum(row[key] for row in records) for key in fields}}
    result = {"environment": {"os": platform.platform(), "python": platform.python_version()},
              "summary": summary, "records": records}
    if args.output is not None:
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8", newline="\n")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
