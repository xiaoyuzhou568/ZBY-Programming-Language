"""预热并交替测量相同输入的 ZBY 与 Python 程序。"""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time


ROOT = Path(__file__).resolve().parent.parent
SIZES = {"arithmetic": 10_000, "arrays": 3_000, "calls": 6_000}


def measure(command, env, input_bytes):
    started = time.perf_counter_ns()
    result = subprocess.run(
        command, cwd=ROOT, env=env, input=input_bytes, capture_output=True, timeout=30,
    )
    elapsed = time.perf_counter_ns() - started
    if result.returncode or result.stderr:
        detail = result.stderr.decode("utf-8", errors="replace")
        raise RuntimeError(f"{command[1:]} 退出码 {result.returncode}\n{detail}")
    return elapsed, result.stdout


def run_case(case, size, warmups, rounds, env):
    commands = {
        "zby": [sys.executable, "-m", "zby", f"benchmarks/{case}.zby"],
        "python": [sys.executable, "benchmarks/python_baseline.py", case],
    }
    input_bytes = f"{size}\n".encode("ascii")
    samples = {language: [] for language in commands}
    expected = None
    for round_number in range(warmups + rounds):
        languages = list(commands)
        if round_number % 2:
            languages.reverse()
        for language in languages:
            elapsed, output = measure(commands[language], env, input_bytes)
            if expected is None:
                expected = output
            elif output != expected:
                raise RuntimeError(f"{case} 的 {language} 输出不同：{output!r}，预期 {expected!r}")
            if round_number >= warmups:
                samples[language].append(elapsed)
    return {
        "input": size,
        "stdout": expected.decode("utf-8"),
        "commands": {language: command[1:] for language, command in commands.items()},
        "measurements": {
            language: {
                "elapsed_ns": values,
                "median_ms": statistics.median(values) / 1_000_000,
                "mean_ms": statistics.mean(values) / 1_000_000,
            }
            for language, values in samples.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--warmups", type=int, default=2, help="每种实现的预热次数")
    parser.add_argument("--rounds", type=int, default=7, help="每种实现的计时轮数")
    parser.add_argument("--output", type=Path, help="将原始数据和统计写入 JSON")
    args = parser.parse_args()
    if args.warmups < 1 or args.rounds < 2:
        parser.error("至少预热一次并计时两轮")

    env = dict(
        os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8",
        PYTHONDONTWRITEBYTECODE="1",
    )
    report = {
        "environment": {
            "measured_at": datetime.now().astimezone().isoformat(timespec="seconds"),
            "os": platform.platform(),
            "architecture": platform.machine(),
            "logical_cpus": os.cpu_count(),
            "python": platform.python_version(),
            "implementation": platform.python_implementation(),
        },
        "method": {
            "clock": "perf_counter_ns",
            "includes_process_startup": True,
            "warmups": args.warmups,
            "rounds": args.rounds,
            "alternating_order": True,
        },
        "cases": {case: run_case(case, size, args.warmups, args.rounds, env) for case, size in SIZES.items()},
    }
    data = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output is None:
        print(data)
    else:
        args.output.write_text(data + "\n", encoding="utf-8", newline="\n")
        print(f"测量结果已写入 {args.output}")


if __name__ == "__main__":
    main()
