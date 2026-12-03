"""在固定环境采集 ZBY 和 CPython 的诊断，保留子进程的原始字节。"""
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import platform
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "decfa423d22d1aa1ab29650ce599e5b7eeccdda2"
SYSTEMS = ("zby", "python")
TIMEOUT = 5
ZBY_HEADER = re.compile(r"^program\.zby:(\d+):(\d+): (\w+): (.*)$", re.MULTILINE)
PYTHON_FRAME = re.compile(r'^  File "([^"]+)", line (\d+).*$', re.MULTILINE)
PYTHON_ERROR = re.compile(r"^(\w+(?:Error|Exception)): (.*)$", re.MULTILINE)
CARET = re.compile(r"^ *([~^]+) *$")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8").strip()


def environment():
    if (platform.system(), platform.release(), platform.python_implementation(), platform.python_version()) != (
        "Windows", "11", "CPython", "3.13.3",
    ):
        raise SystemExit("本实验固定使用 Windows 11 和 CPython 3.13.3")
    tree = git("rev-parse", "HEAD:src/zby")
    if tree != git("rev-parse", f"{BASE}:src/zby") or git("status", "--short", "--untracked-files=all", "--", "src/zby"):
        raise SystemExit("ZBY 实现与实验基准不同")
    return {
        "captured_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "os": platform.platform(),
        "architecture": platform.machine(),
        "logical_cpus": os.cpu_count(),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "git_branch": git("branch", "--show-current"),
        "git_commit": git("rev-parse", "HEAD"),
        "git_worktree_dirty_at_start": bool(git("status", "--short", "--untracked-files=all")),
        "zby_base_commit": BASE,
        "zby_source_tree": tree,
        "timeout_seconds": TIMEOUT,
        "stdout_stderr_capture": "raw bytes",
        "env": {"PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8", "PYTHON_COLORS": "0"},
    }


def zby_diagnostic(stderr):
    header = ZBY_HEADER.search(stderr)
    if not header:
        return {}
    line, column, category, detail = header.groups()
    line, column = int(line), int(column)
    tail = stderr[header.end():].splitlines()[1:]
    span = re.search(r"\^+", tail[1]) if len(tail) >= 2 else None
    return {
        "category": category, "detail": detail, "line": line, "column": column,
        "end_column": column + len(span.group()) - 1 if span else column,
        "source_excerpt": bool(tail and re.match(r"^ +\d+ \|", tail[0])),
        "has_call_context": "ZBY 调用路径" in stderr,
        "has_stack_format": "ZBY 调用路径" in stderr,
        "expected_actual_fields": "期望类型：" in stderr and "实际类型：" in stderr,
        "explicit_suggestion": False,
    }


def python_diagnostic(stderr, source):
    frames = list(PYTHON_FRAME.finditer(stderr))
    source_frames = [frame for frame in frames if PureWindowsPath(frame[1]).name == source.name]
    errors = list(PYTHON_ERROR.finditer(stderr))
    if not source_frames or not errors:
        return {}
    frame = source_frames[-1]
    line = int(frame[2])
    column = end_column = None
    excerpt = False
    original = source.read_text(encoding="utf-8").splitlines()
    # CPython 3.13 indents excerpts by four spaces and strips the source indent.
    for row in stderr[frame.end():errors[-1].start()].splitlines()[1:]:
        if not row.startswith("    "):
            break
        marker = CARET.fullmatch(row[4:])
        if marker and 1 <= line <= len(original):
            indentation = len(original[line - 1]) - len(original[line - 1].lstrip())
            column = indentation + marker.start(1) + 1
            end_column = column + len(marker[1]) - 1
        else:
            excerpt = True
    return {
        "category": errors[-1][1], "detail": errors[-1][2], "line": line, "column": column,
        "end_column": end_column, "source_excerpt": excerpt,
        "has_call_context": len(source_frames) > 1,
        "has_stack_format": "Traceback (most recent call last):" in stderr,
        "expected_actual_fields": False,
        "explicit_suggestion": "Did you mean:" in stderr,
    }


def collect(case, system, output, env):
    spec = case[system]
    source = HERE / spec["file"]
    command = [sys.executable]
    if system == "zby":
        command += ["-m", "zby"]
    command.append(source.name)
    try:
        child = subprocess.run(command, cwd=source.parent, env=env, capture_output=True,
                               input=case["stdin"].encode("utf-8"), timeout=TIMEOUT)
        stdout, stderr, code = child.stdout, child.stderr, child.returncode
        timed_out = False
    except subprocess.TimeoutExpired as error:
        stdout, stderr, code = error.stdout or b"", error.stderr or b"", None
        timed_out = True
    raw_files = {}
    for stream, data in (("stdout", stdout), ("stderr", stderr)):
        relative = f"raw/{case['id']}.{system}.{stream}.txt"
        (output / relative).write_bytes(data)
        raw_files[stream] = {"file": relative, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}

    text = stderr.decode("utf-8", errors="replace")
    diagnostic = zby_diagnostic(text) if system == "zby" else python_diagnostic(text, source)
    reference = spec["reference"]
    line_matches = diagnostic.get("line") == reference["line"]
    col, end = diagnostic.get("column"), diagnostic.get("end_column")
    covers_reference = bool(line_matches and col is not None and end is not None
                            and col <= reference["column"] <= end)
    before_matches = stdout in (b"before\n", b"before\r\n") if case["before"] else stdout == b""
    expected_category = spec["expected_category"]
    return {
        "case_id": case["id"], "group": case["group"], "primary": case["primary"], "system": system,
        "source_file": spec["file"], "reference": reference, "expected_category": expected_category,
        "exit_code": code, "timed_out": timed_out, "before_as_expected": before_matches,
        "stderr_lines": len(text.splitlines()), "raw": raw_files, "diagnostic": diagnostic,
        "reference_line_matches": line_matches, "display_span_covers_reference": covers_reference,
        "verified": code == 1 and before_matches and diagnostic.get("category") == expected_category,
    }


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_summary(output, records):
    columns = ["case_id", "group", "primary", "system", "expected_category", "actual_category",
               "reference_line", "reference_column", "reported_line", "reported_column",
               "reference_line_matches", "display_span_covers_reference", "stderr_lines",
               "has_call_context", "has_stack_format", "expected_actual_fields", "explicit_suggestion",
               "before_as_expected", "exit_code", "timed_out", "verified", "stdout_file", "stderr_file"]
    with (output / "summary.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in records:
            diagnostic = row["diagnostic"]
            values = {name: row.get(name, diagnostic.get(name)) for name in columns}
            values.update(actual_category=diagnostic.get("category"),
                          reference_line=row["reference"]["line"], reference_column=row["reference"]["column"],
                          reported_line=diagnostic.get("line"), reported_column=diagnostic.get("column"),
                          stdout_file=row["raw"]["stdout"]["file"], stderr_file=row["raw"]["stderr"]["file"])
            writer.writerow(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    args = parser.parse_args()
    metadata = environment()
    (args.output / "raw").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONNOUSERSITE="1",
               PYTHONDONTWRITEBYTECODE="1", **metadata["env"])
    env.pop("FORCE_COLOR", None)
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    counts = Counter(case["group"] for case in cases)
    if sorted(counts.values()) != [3, 4, 4, 4, 4, 5] or len({case["id"] for case in cases}) != 24:
        raise SystemExit("案例清单与规定的 24 组规模不符")
    records = [collect(case, system, args.output, env) for case in cases for system in SYSTEMS]
    summary = {"pairs": len(cases), "programs": len(records), "verified": sum(row["verified"] for row in records),
               "primary_pairs": sum(case["primary"] for case in cases), "timeouts": sum(row["timed_out"] for row in records)}
    write_json(args.output / "environment.json", metadata)
    write_json(args.output / "results.json", {"environment": "environment.json", "summary": summary, "records": records})
    write_summary(args.output, records)
    for row in records:
        if not row["verified"]:
            print(f"{row['case_id']} {row['system']}: {row['exit_code']} {row['diagnostic']} "
                  f"expected {row['expected_category']}", file=sys.stderr)
    print(f"Verified {summary['verified']}/{summary['programs']} programs, {summary['timeouts']} timeouts")
    return int(summary["verified"] != summary["programs"])


if __name__ == "__main__":
    raise SystemExit(main())
