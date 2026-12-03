"""汇总实际填写的评分，并计算评价者两两线性加权 Cohen κ。"""
import argparse
from collections import Counter, defaultdict
import csv
from itertools import combinations
import json
import math
from pathlib import Path
from statistics import mean


HERE = Path(__file__).resolve().parent
DIMENSIONS = ("location", "category", "cause", "fix", "organization")
RATERS = ("r1", "r2", "r3")


def read_scores(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len({row["item_id"] for row in rows}) != len(rows):
        raise ValueError("评分表存在重复展示编号")
    for row in rows:
        scores = {}
        for rater in RATERS:
            for dimension in DIMENSIONS:
                column = f"{rater}_{dimension}"
                text = row[column].strip()
                if text and text not in {"0", "1", "2"}:
                    raise ValueError(f"{row['item_id']} 的 {column} 只允许空白或 0、1、2")
                scores[rater, dimension] = int(text) if text else None
        row["scores"] = scores
    return rows


def system_summary(rows):
    if not rows:
        return {}
    summary = {}
    for system in ("A", "B"):
        items = [row for row in rows if row["system"] == system]
        means = {
            dimension: mean(row["scores"][rater, dimension] for row in items for rater in RATERS)
            for dimension in DIMENSIONS
        }
        summary[system] = {"items": len(items), "dimension_means": means, "mean_total_out_of_10": sum(means.values())}
    return summary


def weighted_kappa(left, right):
    if not left:
        return None
    size = len(left)
    counts_left, counts_right = Counter(left), Counter(right)
    observed = mean(1 - abs(a - b) / 2 for a, b in zip(left, right))
    expected = sum(
        (1 - abs(a - b) / 2) * count_a * count_b / (size * size)
        for a, count_a in counts_left.items() for b, count_b in counts_right.items()
    )
    return None if math.isclose(expected, 1.0) else (observed - expected) / (1 - expected)


def summarize(rows):
    primary = defaultdict(list)
    for row in rows:
        if row["primary"] == "1":
            primary[row["case_id"]].append(row)
    complete = []
    for pair in primary.values():
        if len(pair) != 2 or {row["system"] for row in pair} != {"A", "B"}:
            raise ValueError("每个主要案例必须对应一条 A 和一条 B 诊断")
        if len({row["group"] for row in pair}) != 1:
            raise ValueError("同一个案例的诊断必须属于同一分类")
        if all(value is not None for row in pair for value in row["scores"].values()):
            complete.extend(pair)

    groups = {group: system_summary([row for row in complete if row["group"] == group])
              for group in dict.fromkeys(row["group"] for row in rows)}
    agreement = {}
    for dimension in DIMENSIONS:
        pairs = {}
        for left, right in combinations(RATERS, 2):
            pairs[f"{left}-{right}"] = weighted_kappa(
                [row["scores"][left, dimension] for row in complete],
                [row["scores"][right, dimension] for row in complete],
            )
        defined = [value for value in pairs.values() if value is not None]
        agreement[dimension] = {"pairs": pairs, "mean_defined": mean(defined) if defined else None}

    filled = sum(value is not None for row in rows for value in row["scores"].values())
    count = len(complete) // 2
    status = "not_rated" if not filled else "complete" if count == len(primary) else "partial"
    return {
        "status": status, "filled_cells": filled, "primary_pairs_available": len(primary),
        "primary_pairs_fully_rated": count, "excluded_items": len(rows) - 2 * len(primary),
        "systems": system_summary(complete), "groups": groups, "agreement": agreement,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path, nargs="?", default=HERE / "rating-sheet.csv")
    parser.add_argument("--output", type=Path, help="保存 JSON 汇总")
    args = parser.parse_args()
    try:
        report = summarize(read_scores(args.sheet))
    except (ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    result = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(result, encoding="utf-8", newline="\n")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
