"""用 Matplotlib 绘制分类定位图。此脚本不参与程序采集或人评。"""
import csv
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager


HERE = Path(__file__).resolve().parent


def main():
    with (HERE / "results/category-metrics.csv").open(encoding="utf-8", newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if row["group"] != "主要样本合计"]
    groups = list(dict.fromkeys(row["group"] for row in rows))
    labels = [chr(ord("A") + i) + "  " + group for i, group in enumerate(groups)]
    installed = {font.name for font in font_manager.fontManager.ttflist}
    for candidate in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei"):
        if candidate in installed:
            plt.rcParams["font.family"] = candidate
            title = "主要样本 · 显示的诊断标记覆盖预定义故障点"
            xlabel = "覆盖故障点的案例数"
            break
    else:
        labels = ["A  Lexing and syntax", "B  Names and scope", "C  Types", "D  Calls",
                  "E  Composite data", "F  Input and conversion"]
        title = "Primary cases: displayed diagnostic span covers the reference point"
        xlabel = "Cases covering the reference point"

    fig, ax = plt.subplots(figsize=(9.2, 4.5), layout="constrained")
    for system, name, color, offset in (("zby", "ZBY", "#1d6288", -0.18),
                                        ("python", "CPython", "#af6034", 0.18)):
        items = [row for row in rows if row["system"] == system]
        values = [int(row["reference_in_display_span"]) for row in items]
        bars = ax.barh([i + offset for i in range(len(groups))], values, height=0.32, label=name, color=color)
        ax.bar_label(bars, labels=[f"{value}/{row['programs']}" for value, row in zip(values, items)], padding=4)
    ax.set(yticks=list(range(len(groups))), yticklabels=labels, xlabel=xlabel, xlim=(0, 6.1))
    ax.set_xticks(range(6))
    ax.set_title(title, loc="left", pad=13)
    ax.invert_yaxis()
    ax.legend(loc="lower right", frameon=False)
    ax.grid(axis="x", color="#dce2e6", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.savefig(HERE / "results/location-coverage.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
