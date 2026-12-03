"""Integration checks for the Git repository baseline and DD-072."""
from __future__ import annotations

import io
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

from zby.interpreter import ZbyRuntimeError, run

ROOT = Path(__file__).resolve().parent.parent


class IntegrationTests(unittest.TestCase):
    def test_grammar_corpus_semantic_rejections(self):
        cases = json.loads((ROOT / "tests" / "grammar_cases.json").read_text(encoding="utf-8"))
        for case in cases:
            if case["expected"] != "semantic-reject":
                continue
            with self.subTest(case=case["id"]):
                stdout = io.StringIO()
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    run(case["source"], stdout=stdout)
                error = ctx.exception
                self.assertEqual(error.category, case["error"])
                self.assertEqual([error.line, error.column], case["position"])
                self.assertEqual(stdout.getvalue(), "")

    def test_module_entry_point_executes_source(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "hello.zby"
            path.write_text('print("ZBY works");', encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
            result = subprocess.run([sys.executable, "-m", "zby", str(path)],
                                    cwd=ROOT, env=env, capture_output=True,
                                    timeout=10, check=False)
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
            self.assertEqual(result.stdout, b"ZBY works\n")
            self.assertEqual(result.stderr, b"")

    def test_huge_integer_division_finite_quotient(self):
        huge = "1" + "0" * 400
        vm = run(f'let x: float = {huge} / {huge};')
        self.assertEqual(vm.global_scope.values["x"].value, 1.0)

    def test_huge_integer_division_scaled_quotient(self):
        huge = "1" + "0" * 400
        vm = run(f'let x: float = {huge} / {"2" + "0" * 400};')
        # 10**400 / (2 * 10**400) = 0.5.
        self.assertEqual(vm.global_scope.values["x"].value, 0.5)

    def test_huge_integer_division_overflow_is_zby_error(self):
        huge = "1" + "0" * 400
        with self.assertRaises(ZbyRuntimeError) as cm:
            run(f'let x: float = {huge} / 1;')
        self.assertEqual(cm.exception.category, "ValueError")

    def test_huge_integer_division_underflow(self):
        huge = "1" + "0" * 400
        vm = run(f'let x: float = 1 / {huge};')
        self.assertEqual(vm.global_scope.values["x"].value, 0.0)

    def test_huge_integer_division_negative_underflow_preserves_sign(self):
        huge = "1" + "0" * 400
        vm = run(f'let x: float = -1 / {huge};')
        result = vm.global_scope.values["x"].value
        self.assertEqual(result, 0.0)
        self.assertLess(math.copysign(1.0, result), 0)

    def test_huge_integer_division_midpoint_ties_even(self):
        vm = run('let x: float = 9007199254740993 / 1;')
        self.assertEqual(vm.global_scope.values["x"].value, 9007199254740992.0)

    def test_integer_division_fractional_result(self):
        vm = run('let x: float = 7 / 3;')
        self.assertEqual(struct.pack(">d", vm.global_scope.values["x"].value).hex(), "4002aaaaaaaaaaab")

    def test_signed_integer_quotient_and_remainder_for_large_values(self):
        magnitude = 2**4010 + 17
        for divisor, remainder in ((7, 3), (-7, -3)):
            for quotient in (magnitude, -magnitude):
                with self.subTest(divisor=divisor, negative_quotient=quotient < 0):
                    numerator = divisor * quotient + remainder
                    vm = run(
                        f"let q: int = int_div({numerator}, {divisor});"
                        f"let r: int = {numerator} % {divisor};"
                    )
                    self.assertEqual(vm.global_scope.values["q"].value, quotient)
                    self.assertEqual(vm.global_scope.values["r"].value, remainder)

    def test_integer_division_at_binary64_rounding_boundaries(self):
        # Exact halfway inputs from adjacent binary64 values, with bit encodings
        # calculated from their integer significands and exponent fields.
        largest_finite = (2**53 - 1) * 2**971
        overflow_midpoint = largest_finite + 2**970
        for numerator, denominator, bits in (
            (2**53 + 1, 1, "4340000000000000"),
            (2**53 + 3, 1, "4340000000000002"),
            (1, 2**1075, "0000000000000000"),
            (-1, 2**1075, "8000000000000000"),
            (3, 2**1075, "0000000000000002"),
            (2**53 - 1, 2**1075, "0010000000000000"),
            (overflow_midpoint - 1, 1, "7fefffffffffffff"),
        ):
            with self.subTest(bits=bits):
                vm = run(f"let x: float = {numerator} / {denominator};")
                self.assertEqual(struct.pack(">d", vm.global_scope.values["x"].value).hex(), bits)
        for numerator in (overflow_midpoint, -overflow_midpoint):
            with self.subTest(negative_overflow=numerator < 0):
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    run(f"let x: float = {numerator} / 1;")
                self.assertEqual(ctx.exception.category, "ValueError")

    def test_float_arithmetic_at_binary64_boundaries(self):
        # 5e-324 rounds to one subnormal unit, and the smallest normal has
        # 2**52 such units. These are fixed IEEE 754 encodings.
        for expression, bits in (
            ("1.0 / 10.0", "3fb999999999999a"),
            ("5e-324 / 2.0", "0000000000000000"),
            ("-5e-324 / 2.0", "8000000000000000"),
            ("2.2250738585072014e-308 / 2.0", "0008000000000000"),
            ("0.0 / -2.0", "8000000000000000"),
            ("-0.0 / -2.0", "0000000000000000"),
            ("1.0 + 1.1102230246251565404236316680908203125e-16", "3ff0000000000000"),
            ("1.0000000000000002 + 1.1102230246251565404236316680908203125e-16", "3ff0000000000002"),
            ("1.0 - 5.5511151231257827021181583404541015625e-17", "3ff0000000000000"),
            ("5e-324 * -0.5", "8000000000000000"),
        ):
            with self.subTest(expression=expression):
                vm = run(f"let x: float = {expression};")
                self.assertEqual(struct.pack(">d", vm.global_scope.values["x"].value).hex(), bits)
        for expression, category in (
            ("1.7976931348623157e308 / 0.5", "ValueError"),
            ("-1.7976931348623157e308 / 0.5", "ValueError"),
            ("1.0 / 0.0", "ZeroDivisionError"),
            ("1.0 / -0.0", "ZeroDivisionError"),
        ):
            with self.subTest(expression=expression):
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    run(f"let x: float = {expression};")
                self.assertEqual(ctx.exception.category, category)

    def test_conversion_preserves_exact_integer_and_binary64_boundaries(self):
        vm = run(
            'let integer: int = to_int("+9007199254740993");'
            'let truncated: int = to_int(-3.9);'
            'let rounded: float = to_float("9007199254740993");'
            'let negative_zero: float = to_float("-0");'
            'let smallest: float = to_float("5e-324");'
            'let integer_text: string = to_string(integer);'
            'let zero_text: string = to_string(negative_zero);'
        )
        values = vm.global_scope.values
        self.assertEqual(values["integer"].value, 9007199254740993)
        self.assertEqual(values["truncated"].value, -3)
        self.assertEqual(struct.pack(">d", values["rounded"].value).hex(), "4340000000000000")
        self.assertEqual(struct.pack(">d", values["negative_zero"].value).hex(), "8000000000000000")
        self.assertEqual(struct.pack(">d", values["smallest"].value).hex(), "0000000000000001")
        self.assertEqual(values["integer_text"].value, "9007199254740993")
        self.assertEqual(values["zero_text"].value, "-0.0")

    def test_conversion_rejects_invalid_formats_and_overflow(self):
        for source, category, reason in (
            ('to_int("+042");', "ValueError", "格式"),
            ('to_float("03");', "ValueError", "格式"),
            ('to_float("1e+");', "ValueError", "格式"),
            ('to_float("1.7976931348623159e308");', "ValueError", "范围"),
            ('to_int(true);', "TypeError", "bool"),
            ('to_float(false);', "TypeError", "bool"),
            ('let a: int[] = []; to_string(a);', "TypeError", "int[]"),
        ):
            with self.subTest(source=source):
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    run(source)
                self.assertEqual(ctx.exception.category, category)
                self.assertIn(reason, ctx.exception.detail)


if __name__ == "__main__":
    unittest.main()
