"""只汇总自动采集的客观特征，不计算诊断质量评分。"""
from collections import defaultdict
import csv
import json
from pathlib import Path
from statistics import median


HERE = Path(__file__).resolve().parent
COLUMNS = (
    "group", "system", "programs", "verified", "reported_line_matches",
    "reference_in_display_span", "printed_column_or_caret", "expected_actual_fields",
    "explicit_suggestion", "call_context", "stack_format", "median_stderr_lines",
)


def features(group, system, records):
    diagnostics = [row["diagnostic"] for row in records]
    return [
        group, system, len(records), sum(row["verified"] for row in records),
        sum(row["reference_line_matches"] for row in records),
        sum(row["display_span_covers_reference"] for row in records),
        sum(item.get("column") is not None for item in diagnostics),
        sum(item.get("expected_actual_fields", False) for item in diagnostics),
        sum(item.get("explicit_suggestion", False) for item in diagnostics),
        sum(item.get("has_call_context", False) for item in diagnostics),
        sum(item.get("has_stack_format", False) for item in diagnostics),
        median(row["stderr_lines"] for row in records),
    ]


def write_features(records):
    grouped = defaultdict(list)
    for row in records:
        if row["primary"]:
            grouped[row["group"], row["system"]].append(row)
            grouped["主要样本合计", row["system"]].append(row)
    with (HERE / "results/category-metrics.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(COLUMNS)
        for (group, system), selected in grouped.items():
            if group != "主要样本合计":
                writer.writerow(features(group, system, selected))
        for system in ("zby", "python"):
            writer.writerow(features("主要样本合计", system, grouped["主要样本合计", system]))


def diagnostic_cell(record):
    diagnostic = record["diagnostic"]
    reference = record["reference"]
    location = f"{diagnostic['line']}:{diagnostic['column'] or '—'}"
    expected = f"{reference['line']}:{reference['column']}"
    raw = f"[原始]({record['raw']['stderr']['file']})"
    detail = diagnostic["detail"].replace("|", "\\|")
    return f"{diagnostic['category']} · {location}（参照 {expected}）<br>{detail} · {raw}"


def write_comparison(records, cases):
    paired = {(row["case_id"], row["system"]): row for row in records}
    lines = [
        "# 24 组诊断对照", "",
        "位置为实际报告行:列。CPython 列号由源码标记换算，— 表示没有标记列。"
        "参照位置为运行前从源码选定的故障点。完整 stderr 保留在原始文件中。", "",
        "| 案例 | ZBY | CPython |", "|---|---|---|",
    ]
    for case in cases:
        name = f"{case['id']} {case['intent']}" + ("" if case["primary"] else "（补充）")
        zby = diagnostic_cell(paired[case["id"], "zby"])
        python = diagnostic_cell(paired[case["id"], "python"])
        lines.append(f"| {name} | {zby} | {python} |")
    (HERE / "results/comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main():
    results = json.loads((HERE / "results/results.json").read_bytes())
    cases = json.loads((HERE / "cases.json").read_bytes())
    if not all(row["verified"] for row in results["records"]):
        raise SystemExit("采集数据存在未通过验证的案例")
    write_features(results["records"])
    write_comparison(results["records"], cases)


if __name__ == "__main__":
    main()
