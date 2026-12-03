"""由已采集诊断生成 A/B 评分材料和错开的修复任务。"""
import argparse
import csv
import json
from pathlib import Path
import random
import re


HERE = Path(__file__).resolve().parent
SEED = 20261203
DIMENSIONS = ("location", "category", "cause", "fix", "organization")
RATERS = ("r1", "r2", "r3")
TASKS = (
    ("T1", "A01", "补全被截断的输出语句，使第二行打印 unfinished。", "unfinished"),
    ("T2", "B05", "读取已有的 total 变量，使第二行打印 4。", "4"),
    ("T3", "C09", "保留加法并让它计算两个整数的和，使第二行打印 5。", "5"),
    ("T4", "D14", "按原签名计算 2 和 3 的和，使第二行打印 5。", "5"),
    ("T5", "E17", "读取列表中的第二个元素，使第二行打印 20。", "20"),
    ("T6", "F21", "保留文本转整数的步骤，转换预期的文本，使第二行打印 12。", "12"),
)


def write_csv(path, headers, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def presentation(text):
    # Mask filenames and the one explicit language label in the rendered diagnosis.
    text = re.sub(r'^(  File )"[^"]+"', r'\1"source"', text, flags=re.MULTILINE)
    text = re.sub(r"^program\.zby(?=:\d+:)", "source", text, flags=re.MULTILINE)
    return text.replace("ZBY 调用路径", "调用路径")


def rating_materials(output, results, labels, rng):
    records = json.loads((results / "results.json").read_bytes())["records"]
    if len(records) != 48 or not all(row["verified"] for row in records):
        raise SystemExit("评分材料需要 48 个已验证的诊断")
    rng.shuffle(records)
    rows = []
    packet = ["# 诊断评分材料", "", "按下列顺序独立阅读。系统代码为 A、B。评分依据见评分说明。", ""]
    for number, record in enumerate(records, 1):
        item = f"Q{number:02}"
        label = labels[record["system"]]
        rows.append([item, record["case_id"], record["group"], label, int(record["primary"])]
                    + [""] * (len(RATERS) * len(DIMENSIONS)))
        raw = (results / record["raw"]["stderr"]["file"]).read_bytes().decode("utf-8")
        packet.extend([f"## {item} · {label}", "", "```text",
                       presentation(raw).rstrip("\r\n").replace("\r\n", "\n"), "```", ""])
    headers = ["item_id", "case_id", "group", "system", "primary"] + [
        f"{rater}_{dimension}" for rater in RATERS for dimension in DIMENSIONS
    ]
    write_csv(output / "rating-sheet.csv", headers, rows)
    write_csv(output / "rating-key.csv", ["system", "implementation"], sorted(
        (label, implementation) for implementation, label in labels.items()
    ))
    (output / "rating-packet.md").write_text("\n".join(packet), encoding="utf-8", newline="\n")


def repair_materials(output, labels, rng):
    assignments = ["A", "A", "A", "B", "B", "B"]
    rng.shuffle(assignments)
    reverse = {label: system for system, label in labels.items()}
    rows = []
    for cohort in ("X", "Y"):
        schedule = list(zip(TASKS, assignments))
        rng.shuffle(schedule)
        for number, ((task, case, goal, expected), label) in enumerate(schedule, 1):
            if cohort == "Y":
                label = "B" if label == "A" else "A"
            extension = "zby" if reverse[label] == "zby" else "py"
            rows.append([cohort, number, task, case, label, f"cases/{case}/program.{extension}",
                         goal, f"before\\n{expected}\\n"])
    write_csv(output / "repair-assignments.csv",
              ["cohort", "order", "task_id", "case_id", "system", "source", "goal", "expected_stdout"], rows)
    write_csv(output / "repair-record.csv",
              ["participant_id", "cohort", "order", "task_id", "system", "first_fix_success",
               "elapsed_seconds", "attempts", "external_help", "completed", "notes"], [])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    parser.add_argument("--output", type=Path, default=HERE)
    args = parser.parse_args()
    artifacts = ("rating-sheet.csv", "rating-packet.md", "rating-key.csv",
                 "repair-assignments.csv", "repair-record.csv")
    if any((args.output / name).exists() for name in artifacts):
        raise SystemExit("已存在评分或修复材料，请为新一轮指定 --output")
    args.output.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)
    labels = ["A", "B"]
    rng.shuffle(labels)
    systems = dict(zip(("zby", "python"), labels))
    rating_materials(args.output, args.results, systems, rng)
    repair_materials(args.output, systems, random.Random(SEED + 1))


if __name__ == "__main__":
    main()
