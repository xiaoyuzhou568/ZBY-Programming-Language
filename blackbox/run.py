"""Run the V0.2 conformance corpus through the real ZBY CLI."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PREFLIGHT_TIMEOUT = 5
STATUS_LABELS = {
    "failed": "案例断言失败",
    "startup_failed": "解释器启动失败",
    "infrastructure_error": "环境或基础设施错误",
    "timeout": "超时",
}


def run_cli(arguments, *, timeout, input_bytes=b"", host_encoding="utf-8"):
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"),
               PYTHONIOENCODING=host_encoding, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-m", "zby", *arguments],
                          cwd=ROOT, env=env, input=input_bytes,
                          capture_output=True, timeout=timeout)


def check_startup():
    try:
        result = run_cli(["--help"], timeout=PREFLIGHT_TIMEOUT)
    except subprocess.TimeoutExpired:
        return "timeout", [f"启动预检超过 {PREFLIGHT_TIMEOUT} 秒"]
    except OSError as exc:
        return "infrastructure_error", [f"无法启动 Python 子进程：{exc}"]
    if result.returncode != 0 or b"--max-call-depth" not in result.stdout or result.stderr:
        return "startup_failed", [
            f"python -m zby --help 未返回预期帮助，退出码 {result.returncode}，"
            f"stdout {result.stdout.decode('utf-8', errors='replace')!r}，"
            f"stderr {result.stderr.decode('utf-8', errors='replace')!r}"
        ]
    return "passed", []


def check_case(case):
    source = HERE / "cases" / (case["id"] + ".zby")
    arguments = [*case.get("options", []), str(source)]
    input_bytes = (bytes.fromhex(case["stdin_hex"]) if "stdin_hex" in case
                   else case["stdin"].encode("utf-8"))
    try:
        result = run_cli(arguments, timeout=case["timeout_seconds"], input_bytes=input_bytes,
                         host_encoding=case.get("host_encoding", "utf-8"))
    except subprocess.TimeoutExpired:
        return "timeout", [f"超过 {case['timeout_seconds']} 秒"]
    except OSError as exc:
        return "infrastructure_error", [f"无法启动 Python 子进程：{exc}"]

    failures = []
    if result.returncode != case["exit"]:
        failures.append(f"退出码 {result.returncode}，期望 {case['exit']}")
    if result.stdout != case["stdout"].encode("utf-8"):
        failures.append(f"stdout 实际 {result.stdout!r}，期望 {case['stdout']!r}")
    try:
        stderr = result.stderr.decode("utf-8")
    except UnicodeDecodeError:
        return "failed", failures + [f"stderr 不是 UTF-8：{result.stderr!r}"]
    if any(text in stderr for text in (
        "Traceback (most recent call last)", "RecursionError", "UnicodeDecodeError",
        "UnicodeEncodeError", "Exception ignored on flushing",
    )):
        failures.append("stderr 包含宿主异常")
    if "diagnostic" in case:
        error = case["diagnostic"]
        location = f"{source}:{error['line']}:{error['column']}: {error['category']}: "
        head = stderr.partition("\n")[0]
        if not head.startswith(location) or error["detail"] not in head.removeprefix(location):
            failures.append(f"首条诊断 {head!r}，期望 {location!r} 及 {error['detail']!r}")
        for fragment in error.get("contains", []):
            if fragment not in stderr:
                failures.append(f"stderr 缺少 {fragment!r}")
        expected_diagnostics = [
            line for line in stderr.splitlines() if line.startswith(str(source) + ":")
        ]
        if len(expected_diagnostics) != 1:
            failures.append(f"预期一条源文件诊断，实际 {len(expected_diagnostics)} 条")
    elif "usage_error" in case:
        if not stderr.startswith("usage:") or case["usage_error"] not in stderr:
            failures.append(f"CLI 用法诊断不符：{stderr!r}")
    elif stderr:
        failures.append(f"stderr 应为空，实际 {stderr!r}")
    return ("failed" if failures else "passed"), failures


def main():
    parser = argparse.ArgumentParser(description="通过真实 CLI 运行 ZBY V0.2 黑盒案例")
    parser.add_argument("--report", type=Path, help="将完整结果写入 UTF-8 JSON")
    args = parser.parse_args()
    try:
        cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
        ids = [case["id"] for case in cases]
        sources = {path.stem for path in (HERE / "cases").glob("*.zby")}
        if not ids or len(ids) != len(set(ids)) or set(ids) != sources:
            raise ValueError("案例清单与独立源文件必须一一对应")
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"环境或基础设施错误（案例清单）：{exc}", file=sys.stderr)
        return 2

    startup_status, startup_issues = check_startup()
    for issue in startup_issues:
        print(f"启动预检 {STATUS_LABELS[startup_status]}：{issue}", file=sys.stderr)
    groups = defaultdict(lambda: {"passed": 0, "failed": 0})
    results = []
    runnable_cases = cases if startup_status == "passed" else []
    for case in runnable_cases:
        status, failures = check_case(case)
        groups[case["group"]]["passed" if status == "passed" else "failed"] += 1
        results.append({"id": case["id"], "group": case["group"],
                        "status": status, "issues": failures})
        for failure in failures:
            print(f"{case['id']} {case['title']}（{STATUS_LABELS[status]}）：{failure}", file=sys.stderr)

    counts = Counter(result["status"] for result in results)
    failed = len(results) - counts["passed"]
    not_run = len(cases) - len(results)
    summary = {"total": len(cases), "passed": counts["passed"], "failed": failed,
               "timed_out": counts["timeout"],
               "infrastructure_errors": counts["infrastructure_error"], "not_run": not_run}
    for name, group in groups.items():
        print(f"{name}: {group['passed']} passed, {group['failed']} failed")
    total_line = f"TOTAL: {summary['passed']}/{summary['total']} passed, {failed} failed"
    if not_run:
        total_line += f", {not_run} not run"
    print(total_line)
    if args.report:
        report = {"summary": summary, "groups": dict(groups), "cases": results,
                  "preflight": {"status": startup_status, "issues": startup_issues}}
        try:
            args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8", newline="\n")
        except OSError as exc:
            print(f"环境或基础设施错误（写入报告）：{exc}", file=sys.stderr)
            return 2
    if startup_status != "passed" or counts["infrastructure_error"]:
        return 2
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
