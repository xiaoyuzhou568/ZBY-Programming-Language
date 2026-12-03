"""Run the real Python CLI as a separate process and check byte-level outputs."""
from __future__ import annotations

import json
import os
from pathlib import Path
from queue import Queue
import subprocess
import sys
import tempfile
from threading import Thread
import unittest

ROOT = Path(__file__).resolve().parent.parent
ENV = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")


class InterpreterBlackBoxTests(unittest.TestCase):
    def execute(self, source: str | bytes, *, input_bytes: bytes = b"", extra_args: tuple[str, ...] = ()) -> subprocess.CompletedProcess[bytes]:
        with tempfile.TemporaryDirectory(prefix="zby-e2e-") as tmp:
            path = Path(tmp) / "main.zby"
            path.write_bytes(source.encode("utf-8") if isinstance(source, str) else source)
            return self.invoke(path, input_bytes=input_bytes, extra_args=extra_args)

    def invoke(self, path: Path, *, input_bytes: bytes = b"", extra_args: tuple[str, ...] = ()) -> subprocess.CompletedProcess[bytes]:
        return self.run_cli("zby.interpreter", *extra_args, str(path), input_bytes=input_bytes)

    def run_cli(self, module: str, *args: str, input_bytes: bytes = b"",
                env: dict[str, str] = ENV) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, "-m", module, *args],
            cwd=ROOT, env=env, input=input_bytes,
            capture_output=True, timeout=10, check=False,
        )

    def test_usage_errors_return_one(self):
        source = "examples/input_demo.zby"
        for args, message in (
            ((), b"the following arguments are required: source"),
            (("--nonesuch", source), b"unrecognized arguments: --nonesuch"),
            (("--max-call-depth", "abc", source), b"invalid int value: 'abc'"),
            ((source, "--max-call-depth"), b"--max-call-depth: expected one argument"),
        ):
            with self.subTest(args=args):
                result = self.run_cli("zby", *args)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"usage:", result.stderr)
                self.assertIn(message, result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_help_returns_zero_with_usage_on_stdout(self):
        result = self.run_cli("zby", "--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"usage:", result.stdout)
        self.assertIn(b"source", result.stdout)
        self.assertIn(b"--max-call-depth", result.stdout)
        self.assertEqual(result.stderr, b"")

    def test_module_cli_runs_source_with_valid_call_limit(self):
        result = self.run_cli("zby", "--max-call-depth", "4", "examples/input_demo.zby", input_bytes=b"Ada\n")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "姓名: 你好, Ada\n".encode("utf-8"))
        self.assertEqual(result.stderr, b"")

    def test_run_scorebook_end_to_end(self):
        result = self.invoke(ROOT / "examples/scorebook.zby")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(result.stdout, ("学生: 小林\n当前成绩: [80, 90, 100]\n备份成绩: [80, 90]\n平均分: 90.0\n").encode("utf-8"))
        self.assertEqual(result.stderr, b"")

    def test_input_prompt_and_utf8_output(self):
        result = self.invoke(ROOT / "examples/input_demo.zby", input_bytes="阿明\n".encode("utf-8"))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "姓名: 你好, 阿明\n".encode("utf-8"))
        self.assertEqual(result.stderr, b"")

    def test_input_preserves_line_content_across_newline_forms(self):
        prefix = "姓名: 你好, ".encode("utf-8")
        for input_bytes, expected_name in (
            (b"a\rb\n", b"a\rb"),
            (b"Ada\r\n", b"Ada"),
            (b"Ada\r", b"Ada\r"),
            (b"  Ada  \n", b"  Ada  "),
        ):
            with self.subTest(input_bytes=input_bytes):
                result = self.run_cli("zby", "examples/input_demo.zby", input_bytes=input_bytes)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, prefix + expected_name + b"\n")
                self.assertEqual(result.stderr, b"")

    def test_invalid_utf8_stdin_preserves_input_prompt(self):
        for input_bytes in (b"\xff\n", b"Ada\xff\n", b"\xe4"):
            with self.subTest(input_bytes=input_bytes):
                result = self.run_cli("zby", "examples/input_demo.zby", input_bytes=input_bytes)
                stderr = result.stderr.decode("utf-8")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "姓名: ".encode("utf-8"))
                self.assertIn("input_demo.zby:1:20: InputError: 标准输入不是有效的 UTF-8", stderr)
                self.assertIn('1 | let name: string = input("姓名: ");', stderr)
                self.assertNotIn("Traceback", stderr)
                self.assertNotIn("UnicodeDecodeError", stderr)

    def test_invalid_utf8_stdin_without_prompt_has_empty_stdout(self):
        result = self.execute("let value: string = input();\nprint(value);", input_bytes=b"\xff\n")
        stderr = result.stderr.decode("utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn("main.zby:1:21: InputError: 标准输入不是有效的 UTF-8", stderr)
        self.assertIn("1 | let value: string = input();", stderr)
        self.assertNotIn("Traceback", stderr)
        self.assertNotIn("UnicodeDecodeError", stderr)

    def test_input_only_decodes_the_line_it_consumes(self):
        result = self.execute('print(input());', input_bytes=b"Ada\n\xff\n")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, b"Ada\n", b""))

    def test_invalid_later_line_is_reported_at_second_input_with_either_delivery(self):
        source = 'print(input("first> "));\nprint(input("second> "));\nprint("after");'
        with tempfile.TemporaryDirectory(prefix="zby-e2e-") as tmp:
            path = Path(tmp) / "main.zby"
            path.write_bytes(source.encode())
            args = [sys.executable, "-m", "zby", str(path)]
            bulk = self.run_cli("zby", str(path), input_bytes=b"Ada\n\xff\n")
            messages: Queue[bytes] = Queue()
            with subprocess.Popen(
                args, cwd=ROOT, env=ENV, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            ) as child:
                assert child.stdin and child.stdout
                stdin, stdout = child.stdin, child.stdout

                def read_prompts():
                    messages.put(stdout.read(len(b"first> ")))
                    messages.put(stdout.read(len(b"Ada\nsecond> ")))

                reader = Thread(target=read_prompts, daemon=True)
                reader.start()
                try:
                    first = messages.get(timeout=5)
                    self.assertEqual(first, b"first> ")
                    stdin.write(b"Ada\n")
                    stdin.flush()
                    second = messages.get(timeout=5)
                    self.assertEqual(second, b"Ada\nsecond> ")
                    reader.join(timeout=5)
                    tail, stderr = child.communicate(b"\xff\n", timeout=5)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait(timeout=5)
                    reader.join(timeout=5)
            self.assertEqual((child.returncode, first + second + tail, stderr),
                             (bulk.returncode, bulk.stdout, bulk.stderr))
            self.assertEqual((bulk.returncode, bulk.stdout), (1, b"first> Ada\nsecond> "))
            self.assertIn("main.zby:2:7: InputError: 标准输入不是有效的 UTF-8", bulk.stderr.decode())
            self.assertNotIn(b"Traceback", bulk.stderr)
            self.assertNotIn(b"UnicodeDecodeError", bulk.stderr)

    def test_all_cli_entries_emit_utf8_with_ascii_host_encoding(self):
        with tempfile.TemporaryDirectory(prefix="zby-e2e-") as tmp:
            path = Path(tmp) / "main.zby"
            path.write_text('print("中文");', encoding="utf-8")
            env = dict(ENV, PYTHONIOENCODING="ascii:strict")
            for module, options in (("zby", ()), ("zby.lexer", ()), ("zby.parser", ("--show-ast",))):
                with self.subTest(module=module):
                    result = self.run_cli(module, *options, str(path), env=env)
                    self.assertEqual((result.returncode, result.stderr), (0, b""))
                    stdout = result.stdout.decode("utf-8")
                    if module == "zby.lexer":
                        self.assertEqual(
                            [line.split(maxsplit=1)[-1] for line in stdout.splitlines()],
                            ["IDENTIFIER     'print'", "SYMBOL         '('",
                             "STRING_LITERAL '\"中文\"'  value='中文'", "SYMBOL         ')'",
                             "SYMBOL         ';'", "EOF            ''"],
                        )
                    elif module == "zby.parser":
                        call, = json.loads(stdout)["items"]
                        self.assertEqual(call["call"]["callee"]["name"], "print")
                        self.assertEqual(call["call"]["arguments"][0]["value"], "中文")
                    else:
                        self.assertEqual(stdout, "中文\n")

    def test_closed_stdout_pipe_reports_single_zby_error(self):
        with tempfile.TemporaryDirectory(prefix="zby-e2e-") as tmp:
            path = Path(tmp) / "main.zby"
            for module, source in (
                ("zby", 'print("hello");'),
                ("zby", 'input("hello");'),
                ("zby.lexer", 'print("hello");'),
                ("zby.parser", 'print("hello");'),
            ):
                with self.subTest(module=module, source=source):
                    path.write_text(source, encoding="utf-8")
                    result = self.run_cli_with_closed_stdout(module, str(path))
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertEqual(result.stderr.decode("utf-8").splitlines(),
                                     [f"{path}: InputError: 无法写入标准输出"])

    def run_cli_with_closed_stdout(self, module: str, *args: str) -> subprocess.CompletedProcess[bytes]:
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            return subprocess.run(
                [sys.executable, "-m", module, *args], cwd=ROOT, env=ENV,
                stdin=subprocess.DEVNULL, stdout=write_end, stderr=subprocess.PIPE,
                timeout=5,
            )
        finally:
            os.close(write_end)

    def test_help_with_closed_stdout_reports_zby_error(self):
        for module in ("zby", "zby.lexer", "zby.parser"):
            with self.subTest(module=module):
                result = self.run_cli_with_closed_stdout(module, "--help")
                self.assertEqual(result.returncode, 1, result.stderr)
                line, = result.stderr.decode("utf-8").splitlines()
                self.assertTrue(line.endswith(": InputError: 无法写入标准输出"), line)

    def test_diagnostics_escape_control_characters_in_the_complete_stderr(self):
        for control in (0x1B, 0x00, 0x07, 0x7F):
            source = b'print("' + bytes([0x5C, control]) + b'");'
            with self.subTest(control=control), tempfile.TemporaryDirectory(prefix="zby-e2e-") as tmp:
                path = Path(tmp) / "main.zby"
                path.write_bytes(source)
                for module in ("zby", "zby.lexer", "zby.parser"):
                    with self.subTest(module=module):
                        result = self.run_cli(module, str(path))
                        self.assertEqual((result.returncode, result.stdout), (1, b""))
                        self.assertIn(b":1:8: LexError:", result.stderr)
                        self.assertIn(f"\\u{control:04X}".encode(), result.stderr)
                        self.assertNotIn(bytes([control]), result.stderr)
                        self.assertNotIn(b"Traceback", result.stderr)

    def test_empty_input_eof_is_error(self):
        result = self.execute('print("before");\ninput();', input_bytes=b"")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"before\n")
        self.assertIn(b"InputError", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_empty_input_line_not_eof(self):
        result = self.execute('let s: string = input(); print("<" + s + ">");', input_bytes=b"\n")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"<>\n")

    def test_source_late_syntax_error_prevents_any_execution(self):
        result = self.execute('print("earlier");\nlet x: int = ;')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"SyntaxError", result.stderr)
        self.assertIn(b"2 | let x", result.stderr)

    def test_deeply_nested_source_reports_resource_error_without_execution(self):
        source = 'print("before");\nprint(' + '(' * 500 + '1' + ')' * 500 + ');'
        with tempfile.TemporaryDirectory(prefix="zby-e2e-") as temp:
            path = Path(temp) / "main.zby"
            path.write_text(source, encoding="utf-8")
            for module in ("zby", "zby.parser"):
                with self.subTest(module=module):
                    result = self.run_cli(module, str(path))
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b"")
                    self.assertRegex(result.stderr, rb"main\.zby:2:\d+: ResourceError:")
                    self.assertNotIn(b"Traceback", result.stderr)
                    self.assertNotIn(b"RecursionError", result.stderr)

    def test_deep_expression_execution_and_ast_export_report_resource_errors(self):
        source = 'print("before");\nprint(' + '1+' * 1200 + '1);'
        with tempfile.TemporaryDirectory(prefix="zby-e2e-") as temp:
            path = Path(temp) / "main.zby"
            path.write_text(source, encoding="utf-8")
            for module, args, stdout in (
                ("zby", (), b"before\n"),
                ("zby.parser", ("--show-ast",), b""),
            ):
                with self.subTest(module=module):
                    result = self.run_cli(module, *args, str(path))
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, stdout)
                    self.assertRegex(result.stderr, rb"main\.zby:\d+:\d+: ResourceError:")
                    self.assertNotIn(b"Traceback", result.stderr)
                    self.assertNotIn(b"RecursionError", result.stderr)

    def test_source_late_lexical_error_prevents_execution(self):
        result = self.execute('print("earlier");\n@')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"LexError", result.stderr)
        self.assertIn(b"2 | @", result.stderr)

    def test_control_flow_violation_prevents_execution(self):
        result = self.execute('print("earlier");\nbreak;')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"SyntaxError", result.stderr)

    def test_direct_and_nested_function_calls(self):
        src = '''fn add(a: int, b: int) -> int { return a + b; }
fn calculate(n: int) -> int { return n * 2; }
calculate(10);
print(calculate(10), calculate(add(1, 2)));'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(result.stdout, b"20 6\n")
        self.assertEqual(result.stderr, b"")

    def test_field_access_on_function_result(self):
        src = '''struct Student { name: string; }
fn get_student() -> Student { return Student { name: "Ada" }; }
print(get_student().name);'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(result.stdout, b"Ada\n")
        self.assertEqual(result.stderr, b"")

    def test_index_and_field_access_on_function_result(self):
        src = '''struct Student { name: string; }
fn get_student() -> Student[] { return [Student { name: "Ada" }]; }
print(get_student()[0]);
print(get_student()[0].name);'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(result.stdout, b'Student { name: "Ada" }\nAda\n')
        self.assertEqual(result.stderr, b"")

    def test_indirect_calls_fail_before_any_execution(self):
        for expr in (
            "student.name()",
            "function_name()()",
            "(function_name)(10)",
            "get_student().method()",
        ):
            for statement in (f"{expr};", f"print({expr});"):
                with self.subTest(statement=statement):
                    result = self.execute('print("before");\n' + statement)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, b"")
                    self.assertIn(b":2:", result.stderr)
                    self.assertIn(b"SyntaxError", result.stderr)
                    self.assertNotIn(b"Traceback", result.stderr)

    def test_function_names_are_not_values(self):
        prefix = '''fn calculate(n: int) -> int { return n * 2; }
fn consume(n: int) -> void { print(n); }
let value: int = 0;
print("before");
'''
        for statement, name in (
            ("let copy: int = calculate;", "calculate"),
            ("value = calculate;", "calculate"),
            ("consume(calculate);", "calculate"),
            ("print(len);", "len"),
        ):
            with self.subTest(statement=statement):
                result = self.execute(prefix + statement + '\nprint("after");')
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"before\n")
                self.assertIn(b":5:", result.stderr)
                self.assertIn(b"NameError", result.stderr)
                self.assertIn(f"未定义变量 {name!r}".encode("utf-8"), result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_builtin_function_names_are_not_values(self):
        prefix = 'let value: int = 0;\nprint("before");\n'
        for statement, name in (
            ("let copy: int = len;", "len"),
            ("value = len;", "len"),
            ("let copy: int = print;", "print"),
            ("print(print);", "print"),
        ):
            with self.subTest(statement=statement):
                result = self.execute(prefix + statement + '\nprint("after");')
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"before\n")
                self.assertIn(b":3:", result.stderr)
                self.assertIn(b"NameError", result.stderr)
                self.assertIn(f"未定义变量 {name!r}".encode("utf-8"), result.stderr)
                self.assertNotIn(b"Traceback", result.stderr)

    def test_access_on_function_result_still_checks_index_and_field(self):
        prefix = '''struct Student { name: string; }
fn get_student() -> Student[] { return [Student { name: "Ada" }]; }
print("before");
'''
        for expr, error in (
            ("get_student()[true]", b"TypeError"),
            ("get_student()[1]", b"IndexError"),
            ("get_student()[0].missing", b"NameError"),
        ):
            with self.subTest(expr=expr):
                result = self.execute(prefix + f"print({expr});")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"before\n")
                self.assertIn(error, result.stderr)

    def test_len_and_index_type_errors_have_source_and_types(self):
        for source, column in (("len(1);", 5), ("print(1[0]);", 7)):
            with self.subTest(source=source):
                result = self.execute(source)
                stderr = result.stderr.decode("utf-8")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(f"main.zby:1:{column}: TypeError", stderr)
                self.assertIn(f"1 | {source}", stderr)
                self.assertIn("期望类型：string 或数组", stderr)
                self.assertIn("实际类型：int", stderr)
                self.assertNotIn("Traceback", stderr)

    def test_len_and_index_accept_strings_and_arrays(self):
        result = self.execute(
            'let nums: int[] = [7, 8];\n'
            'print(len("hello"), len(nums), "hello"[1], nums[0]);'
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"5 2 e 7\n")
        self.assertEqual(result.stderr, b"")

    def test_runtime_type_error_fields_are_rendered(self):
        for source, expected, actual in (
            ("push(1, 2);", "数组", "int"),
            ("pop(1);", "数组", "int"),
            ("clone(1);", "数组或结构体", "int"),
            ("let a: int[] = []; to_int(a);", "int 或 float 或 string", "int[]"),
            ("let a: int[] = []; to_float(a);", "int 或 float 或 string", "int[]"),
            ("let a: int[] = []; to_string(a);", "int 或 float 或 string 或 bool", "int[]"),
            ("print(1.field);", "结构体", "int"),
            ("print(-true);", "int 或 float", "bool"),
            ("print(1 + 2.0);", "同类型的 int 或 float 或 string", "int 与 float"),
            ("let n: int = 1; n();", "函数", "int"),
        ):
            with self.subTest(source=source):
                result = self.execute(source)
                stderr = result.stderr.decode("utf-8")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(": TypeError:", stderr)
                self.assertIn(f"1 | {source}", stderr)
                self.assertIn(f"期望类型：{expected}\n实际类型：{actual}\n", stderr)
                self.assertNotIn("Traceback", stderr)

    def test_type_mismatch_has_source_and_types(self):
        result = self.execute('let age: int = "twenty";')
        s = result.stderr.decode("utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn('1 | let age: int = "twenty";', s)
        self.assertIn('^^^^^^^', s)
        self.assertIn("期望类型：int", s)
        self.assertIn("实际类型：string", s)

    def test_non_ascii_before_error_column_remains_codepoint_based(self):
        src = 'print("你好"); let x: int = "bad";'
        result = self.execute(src)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "你好\n".encode("utf-8"))
        s = result.stderr.decode("utf-8")
        col = len('print("你好"); let x: int = ') + 1
        self.assertIn(f":1:{col}: TypeError", s)
        self.assertIn("期望类型：int", s)

    def test_utf8_bom_does_not_displace_error_caret(self):
        result = self.execute("\ufefflet x: int = \"bad\";")
        self.assertEqual(result.returncode, 1)
        self.assertIn(":1:14: TypeError", result.stderr.decode("utf-8"))
        self.assertIn('1 | let x: int = "bad";', result.stderr.decode("utf-8"))

    def test_tabs_are_expanded_for_caret(self):
        result = self.execute('\tlet x: int = "bad";')
        s = result.stderr.decode("utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertIn('1 |     let x: int = "bad";', s)
        self.assertIn('TypeError', s)
        self.assertNotIn('Traceback', s)

    def test_crlf_line_numbers(self):
        result = self.execute('print("first");\r\nlet x: int = "bad";\r\n')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"first\n")
        self.assertIn(":2:14: TypeError", result.stderr.decode("utf-8"))

    def test_error_preserves_prior_stdout_does_not_print_later(self):
        src = 'print("before");\nlet a: int[] = [1];\na[2] = 9;\nprint("after");'
        result = self.execute(src)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"before\n")
        self.assertIn(b"IndexError", result.stderr)
        self.assertNotIn(b"after", result.stdout)

    def test_function_call_stack_has_frames(self):
        src = '''fn divide(a: int, b: int) -> float { return a / b; }
fn calc() -> float { return divide(10, 0); }
print(calc());'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 1)
        s = result.stderr.decode("utf-8")
        self.assertIn("ZeroDivisionError", s)
        self.assertIn("调用路径", s)
        self.assertIn("calc() @ 3:", s)
        self.assertIn("divide() @ 2:", s)
        self.assertNotIn("Traceback", s)

    def test_host_recursion_errors_use_zby_diagnostics(self):
        expression_recursion = """fn f(n: int) -> int {
    return n + (f(n + 1) + 0);
}
f(0);"""
        void_recursion = """fn f() -> void {
    f();
}
f();"""
        for source, args, recursive_location in (
            (expression_recursion, (), "2:17"),
            (void_recursion, ("--max-call-depth", "500"), "2:5"),
        ):
            with self.subTest(extra_args=args):
                result = self.execute(source, extra_args=args)
                stderr = result.stderr.decode("utf-8")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, b"")
                self.assertIn(": ResourceError:", stderr)
                if args:
                    self.assertIn(": ResourceError: 函数调用耗尽解释器递归资源", stderr)
                self.assertNotIn("Traceback", stderr)
                self.assertNotIn("RecursionError", stderr)
                path = stderr.split("ZBY 调用路径（外层 → 内层）：\n", 1)
                self.assertEqual(len(path), 2)
                entries = path[1].splitlines()
                recursive_frame = f"  f() @ {recursive_location}"
                self.assertEqual(entries[:2], ["  f() @ 4:1", recursive_frame])
                self.assertRegex(entries[2], r"^  \.\.\. 省略 [1-9][0-9]* 层调用 \.\.\.$")
                self.assertEqual(entries[3:], [recursive_frame] * 10)

    def test_recursive_call_limit_reports_resource_error(self):
        src = 'fn loop() -> void { loop(); }\nloop();'
        result = self.execute(src, extra_args=("--max-call-depth", "4"))
        stderr = result.stderr.decode("utf-8")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(": ResourceError: 函数调用深度超过当前原型上限", stderr)
        self.assertNotIn("Traceback", stderr)
        self.assertNotIn("RecursionError", stderr)
        path = stderr.split("ZBY 调用路径（外层 → 内层）：\n", 1)
        self.assertEqual(len(path), 2)
        self.assertEqual(path[1].splitlines(), ["  loop() @ 2:1"] + ["  loop() @ 1:21"] * 3)

    def test_invalid_call_limit_returns_one(self):
        result = self.execute('print("hi");', extra_args=("--max-call-depth", "0"))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn("正整数".encode("utf-8"), result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_missing_file_returns_one_with_input_error(self):
        path = ROOT / "examples/__no_such_file__.zby"
        result = self.invoke(path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"InputError", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_invalid_utf8_file_returns_lex_error(self):
        result = self.execute(b'print("ok");\n\xff')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"LexError", result.stderr)
        self.assertNotIn(b"InputError", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_short_circuit_prevents_division_error(self):
        src = 'print(false and (1 / 0 > 0.0));\nprint(true or (1 / 0 > 0.0));'
        result = self.execute(src)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(result.stdout, b"false\ntrue\n")

    def test_argument_arity_check_prevents_side_effect(self):
        src = '''fn side() -> int { print("side"); return 3; }
fn f(x: int) -> void { print(x); }
f(side(), side());'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"ArgumentError", result.stderr)

    def test_argument_early_type_check_prevents_second_effect(self):
        src = '''fn side() -> int { print("side"); return 3; }
fn f(x: int, y: int) -> void { print(x); }
f("wrong", side());'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"TypeError", result.stderr)

    def test_int_div_and_negative_remainder(self):
        result = self.execute('print(int_div(-7, 3), -7 % 3);')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"-3 2\n")

    def test_float_overflow_reports_zby_error(self):
        result = self.execute('let a: float = 1e309;')
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"ValueError", result.stderr)
        self.assertIn(b"1 | let a", result.stderr)
        self.assertNotIn(b"Traceback", result.stderr)

    def test_prints_nested_structure_unicode(self):
        src = '''struct Name { text: string; }
let n: Name = Name { text: "你好" };
print(n);'''
        result = self.execute(src)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, 'Name { text: "你好" }\n'.encode("utf-8"))

    def test_clone_preserves_original(self):
        src = 'let a: int[] = [1]; let b: int[] = clone(a); push(b, 2); print(a, b);'
        result = self.execute(src)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"[1] [1, 2]\n")

    def test_compilation_error_does_not_print_prior_output(self):
        result = self.execute('print("should-not");\nlet x: int = 01;')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, b"")
        self.assertIn(b"LexError", result.stderr)

    def test_print_still_uses_lf(self):
        result = self.execute('print("a");\nprint("b");')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"a\nb\n")
        self.assertEqual(result.stderr, b"")

    def test_frozen_contexts_fields_and_for_updates(self):
        result = self.execute(
            'struct Group { len: int[]; }\n'
            'fn empty(items: int[]) -> int[] { return []; }\n'
            'let group: Group = Group { len: [] };\n'
            'let spare: int[] = empty([]);\n'
            'group.len = [];\n'
            'push(group.len, 0);\n'
            'for (let i: int = 0; group.len[0] < 2; group.len[0] = group.len[0] + 1) {\n'
            '    print(group.len[0]);\n'
            '}\n'
            'print(len(group.len), group.len[0], len(spare));'
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"0\n1\n1 2 0\n")
        self.assertEqual(result.stderr, b"")

    def test_zero_argument_calls_enforce_signatures(self):
        valid = self.execute('fn zero() -> int { return 7; } print(zero()); print();')
        self.assertEqual((valid.returncode, valid.stdout, valid.stderr), (0, b"7\n\n", b""))
        for source in ('fn f(n: int) -> int { return n; } f();', 'len();'):
            with self.subTest(source=source):
                invalid = self.execute(source)
                self.assertEqual((invalid.returncode, invalid.stdout), (1, b""))
                self.assertIn(b": ArgumentError:", invalid.stderr)

    def test_generic_builtin_calls_do_not_infer_empty_array_types(self):
        for source in ('len([]);', 'push([], 1);'):
            with self.subTest(source=source):
                result = self.execute(source)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                self.assertIn(b": TypeError:", result.stderr)
                self.assertIn("空数组 [] 必须有明确的数组类型上下文".encode("utf-8"), result.stderr)

    def test_assignment_reports_first_failure_in_execution_order(self):
        for rhs, error in (('return "wrong";', b"TypeError"), ('return 8 / 0;', b"ZeroDivisionError")):
            with self.subTest(rhs=rhs):
                result = self.execute(
                    'let a: int[] = [1];\n'
                    f'fn change() -> string {{ pop(a); print("rhs"); {rhs} }}\n'
                    'a[0] = change();'
                )
                self.assertEqual((result.returncode, result.stdout), (1, b"rhs\n"))
                self.assertIn(b": " + error + b":", result.stderr)
                self.assertNotIn(b"IndexError", result.stderr)

    def test_frozen_float_output_preserves_float_and_zero_sign(self):
        result = self.execute('print(1.0, 0.0, -0.0, 0.1, 1.0000000000000002);')
        self.assertEqual(
            (result.returncode, result.stdout, result.stderr),
            (0, b"1.0 0.0 -0.0 0.1 1.0000000000000002\n", b""),
        )

    def test_empty_struct_is_rejected(self):
        result = self.execute('struct Empty {}')
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"SyntaxError", result.stderr)
        self.assertIn("结构体定义至少需要一个字段".encode("utf-8"), result.stderr)

    def test_empty_initializer_is_missing_required_fields(self):
        result = self.execute('struct Data { value: int; } let data: Data = Data {};')
        self.assertEqual((result.returncode, result.stdout), (1, b""))
        self.assertIn(b": ValueError:", result.stderr)

    def test_trailing_comma_is_rejected_by_default(self):
        for source in (
            "fn f(x: int,) -> void {}",
            "print(1,);",
            "let a: int[] = [1, 2,];",
            "struct Data { value: int; } let data: Data = Data { value: 1, };",
        ):
            with self.subTest(source=source):
                result = self.execute('print("before");\n' + source)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                self.assertIn(b": SyntaxError:", result.stderr)

    def assert_scorebook_transcript(self, scenario: str) -> None:
        fixtures = ROOT / "tests" / "fixtures" / "scorebook"
        inputs = (fixtures / f"{scenario}-input.txt").read_text(encoding="utf-8")
        expected = (fixtures / f"{scenario}-output.txt").read_text(encoding="utf-8")
        result = self.run_cli("zby", "examples/scorebook_app.zby", input_bytes=inputs.encode("utf-8"))
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        self.assertEqual(result.stdout, expected.encode("utf-8"))

    def test_scorebook_app_normal_transcript(self):
        self.assert_scorebook_transcript("normal")

    def test_scorebook_app_recovers_from_invalid_input(self):
        self.assert_scorebook_transcript("invalid")

    def test_scorebook_app_ranking_extremes_and_deletion_boundaries(self):
        self.assert_scorebook_transcript("edge")


if __name__ == "__main__":
    unittest.main()
