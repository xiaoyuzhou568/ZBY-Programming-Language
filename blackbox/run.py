"""Run the V0.2 conformance corpus through the real ZBY CLI."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def check_case(case):
    source = HERE / "cases" / (case["id"] + ".zby")
    command = [sys.executable, "-m", "zby", *case.get("options", []), str(source)]
    input_bytes = (bytes.fromhex(case["stdin_hex"]) if "stdin_hex" in case
                   else case["stdin"].encode("utf-8"))
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"),
               PYTHONIOENCODING=case.get("host_encoding", "utf-8"),
               PYTHONDONTWRITEBYTECODE="1")
    try:
        result = subprocess.run(command, cwd=ROOT, env=env, input=input_bytes,
                                capture_output=True, timeout=case["timeout_seconds"])
    except subprocess.TimeoutExpired:
        return [f"超过 {case['timeout_seconds']} 秒"]

    failures = []
    if result.returncode != case["exit"]:
        failures.append(f"退出码 {result.returncode}，期望 {case['exit']}")
    if result.stdout != case["stdout"].encode("utf-8"):
        failures.append(f"stdout 实际 {result.stdout!r}，期望 {case['stdout']!r}")
    try:
        stderr = result.stderr.decode("utf-8")
    except UnicodeDecodeError:
        return failures + [f"stderr 不是 UTF-8：{result.stderr!r}"]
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
    return failures


def main():
    parser = argparse.ArgumentParser(description="通过真实 CLI 运行 ZBY V0.2 黑盒案例")
    parser.add_argument("--report", type=Path, help="将完整结果写入 UTF-8 JSON")
    args = parser.parse_args()
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)) or set(ids) != {path.stem for path in (HERE / "cases").glob("*.zby")}:
        parser.error("案例清单与独立源文件必须一一对应")

    groups = defaultdict(lambda: {"passed": 0, "failed": 0})
    results = []
    for case in cases:
        failures = check_case(case)
        status = "failed" if failures else "passed"
        groups[case["group"]][status] += 1
        results.append({"id": case["id"], "group": case["group"], "status": status, "issues": failures})
        for failure in failures:
            print(f"{case['id']} {case['title']}：{failure}", file=sys.stderr)

    failed = sum(group["failed"] for group in groups.values())
    summary = {"total": len(cases), "passed": len(cases) - failed, "failed": failed}
    for name, group in groups.items():
        print(f"{name}: {group['passed']} passed, {group['failed']} failed")
    print(f"TOTAL: {summary['passed']}/{summary['total']} passed, {failed} failed")
    if args.report:
        report = {"summary": summary, "groups": dict(groups), "cases": results}
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8", newline="\n")
    return int(failed != 0)


if __name__ == "__main__":
    raise SystemExit(main())
