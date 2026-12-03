"""Protocol and source-range regression tests through the ZBY CLI."""
from __future__ import annotations

import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

from zby.diagnostics import Diagnostic, render_diagnostic
from zby.tokens import Position, Span


ROOT = Path(__file__).resolve().parent.parent
EXPERIMENT = ROOT / "experiments" / "diagnostic-quality"
VALIDATORS = runpy.run_path(str(EXPERIMENT / "compare_v03.py"))
ENV = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="ascii:strict",
           PYTHONDONTWRITEBYTECODE="1")


class DiagnosticProtocolTests(unittest.TestCase):
    def invoke(self, *args, input_bytes=b""):
        return subprocess.run([sys.executable, "-m", "zby", *args], cwd=ROOT, env=ENV,
                              input=input_bytes, capture_output=True, timeout=10)

    def diagnose(self, source: bytes):
        with tempfile.TemporaryDirectory(prefix="zby-protocol-") as directory:
            path = Path(directory) / "example.zby"
            path.write_bytes(source)
            machine = self.invoke("--diagnostic-format", "json", str(path))
            human = self.invoke(str(path))
        self.assertEqual((machine.returncode, human.returncode), (1, 1))
        self.assertEqual(machine.stdout, human.stdout)
        try:
            decoded = source.decode("utf-8")
        except UnicodeDecodeError:
            decoded = None
        doc = VALIDATORS["parse_diagnostic"](machine.stderr, decoded, str(path))
        text = human.stderr.decode("utf-8")
        self.assertNotIn("Traceback", text)
        return doc, text

    def test_all_experiment_b_ranges_and_both_formats(self):
        records = VALIDATORS["compare_all"]()
        self.assertEqual(len(records), 24)
        self.assertTrue(all(row["v03_exact"] and row["key_fields_complete"] for row in records))

    def test_multiline_range_counts_unicode_code_points_and_renders_tabs(self):
        source = '\ufeff// 示例\r\n\tlet x: int = (\r\n\t  "中文e\u0301🌟"\r\n\t);\r\n'
        doc, text = self.diagnose(source.encode("utf-8"))
        self.assertEqual(doc["kind"], "TypeError")
        self.assertEqual(doc["source"]["start"], {"offset": source.index("("), "line": 2, "column": 15})
        self.assertEqual(doc["source"]["end"], {"offset": source.index(");") + 1, "line": 4, "column": 3})
        self.assertEqual(doc["expected_type"], "int")
        self.assertEqual(doc["actual_type"], "string")
        self.assertEqual(text.split("\n")[1:7], [
            "  2 |     let x: int = (", "    | " + " " * 17 + "^",
            '  3 |       "中文e\u0301🌟"', "    | " + "^" * 15,
            "  4 |     );", "    | ^^^^^",
        ])

    def test_unicode_before_name_affects_display_width_but_not_coordinates(self):
        source = '\ufeffprint("中e\u0301🌟", missing);\r\n'
        doc, text = self.diagnose(source.encode("utf-8"))
        offset = source.index("missing")
        self.assertEqual(doc["source"]["start"], {"offset": offset, "line": 1, "column": offset})
        self.assertEqual(doc["source"]["end"], {"offset": offset + 7, "line": 1, "column": offset + 7})
        self.assertEqual(text.split("\n")[2], "    | " + " " * offset + "^^^^^^^")

    def test_exclusive_end_at_first_column_does_not_highlight_next_line(self):
        diagnostic = Diagnostic("TypeError", "test", "sample.zby",
                                Span(Position(1, 1, 2), Position(3, 2, 1)))
        text = render_diagnostic(diagnostic, "ab\ncd")
        self.assertEqual(text.splitlines()[1:], ["  1 | ab", "    |  ^"])

    def test_invalid_utf8_uses_the_decoded_prefix_length(self):
        doc, _ = self.diagnose(b"\xef\xbb\xbf// x\r\n\xff")
        self.assertEqual(doc["kind"], "LexError")
        self.assertEqual(doc["source"]["start"], {"offset": 7, "line": 2, "column": 1})
        self.assertEqual(doc["source"]["end"], doc["source"]["start"])

    def test_lex_control_character_is_escaped_in_complete_json_stream(self):
        doc, text = self.diagnose(b'print("' + bytes([0x5C, 0x1B]) + b'");')
        self.assertEqual(doc["kind"], "LexError")
        self.assertEqual(doc["source"]["start"], {"offset": 7, "line": 1, "column": 8})
        self.assertEqual(doc["source"]["end"], {"offset": 9, "line": 1, "column": 10})
        self.assertNotIn("\x1b", text)

    def test_bad_argument_type_links_argument_call_and_parameter(self):
        source = b'fn inc(value: int) -> int { return value + 1; }\nprint(inc("x"));\n'
        doc, _ = self.diagnose(source)
        decoded = source.decode()
        location = doc["source"]
        self.assertEqual(decoded[location["start"]["offset"]:location["end"]["offset"]], '"x"')
        related = [item["source"] for item in doc["related"]]
        self.assertEqual([decoded[item["start"]["offset"]:item["end"]["offset"]] for item in related],
                         ['inc("x")', 'value: int'])
        self.assertEqual(doc["call_stack"], [])

    def test_operator_with_only_one_invalid_operand_points_to_it(self):
        doc, _ = self.diagnose(b'print(1 - "bad");\n')
        self.assertEqual(doc["source"]["start"], {"offset": 10, "line": 1, "column": 11})
        self.assertEqual(doc["source"]["end"], {"offset": 15, "line": 1, "column": 16})
        self.assertEqual(doc["related"][0]["source"]["start"]["column"], 7)

    def test_unknown_type_names_exclude_array_suffix_and_literal(self):
        for source in (b"let value: Missing[] = [];\n",
                       b"print(Missing { value: 1 });\n"):
            with self.subTest(source=source):
                doc, _ = self.diagnose(source)
                start, end = doc["source"]["start"]["offset"], doc["source"]["end"]["offset"]
                self.assertEqual(source[start:end], b"Missing")
                self.assertEqual(doc["kind"], "NameError")

    def test_json_usage_failure_and_missing_file_have_no_fake_coordinates(self):
        for args, kind in (
            (("--diagnostic-format", "json"), "ArgumentError"),
            (("--unknown", "--diagnostic-format=json"), "ArgumentError"),
            (("--diagnostic-format", "json", "--max-call-depth", "0", "x.zby"), "ArgumentError"),
            (("--diagnostic-format=json", "definitely-missing-diagnostic-test.zby"), "InputError"),
        ):
            with self.subTest(args=args):
                result = self.invoke(*args)
                self.assertEqual((result.returncode, result.stdout), (1, b""))
                doc = VALIDATORS["parse_diagnostic"](result.stderr)
                self.assertEqual(doc["kind"], kind)
                self.assertIsNone(doc["source"]["start"])
                self.assertIsNone(doc["source"]["end"])

    def test_json_mode_does_not_change_successful_stdout(self):
        result = self.invoke("--diagnostic-format=json", "examples/scorebook.zby")
        baseline = self.invoke("examples/scorebook.zby")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, baseline.stdout, b""))
        self.assertTrue(result.stdout)

    def test_broken_stdout_has_only_one_json_diagnostic(self):
        read_end, write_end = os.pipe()
        os.close(read_end)
        try:
            result = subprocess.run(
                [sys.executable, "-m", "zby", "--diagnostic-format=json", "examples/scorebook.zby"],
                cwd=ROOT, env=ENV, stdin=subprocess.DEVNULL, stdout=write_end, stderr=subprocess.PIPE,
                timeout=5,
            )
        finally:
            os.close(write_end)
        self.assertEqual(result.returncode, 1)
        doc = VALIDATORS["parse_diagnostic"](result.stderr)
        self.assertEqual(doc["kind"], "InputError")
        self.assertIsNone(doc["source"]["start"])


if __name__ == "__main__":
    unittest.main()
