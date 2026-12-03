"""Execution-stage tests for the primitive-focused ZBY runtime prototype."""
from __future__ import annotations

import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

from zby import ast_nodes as A
from zby.errors import LexError
from zby.interpreter import Interpreter, PrototypeLimitError, ZbyRuntimeError, run, main
from zby.parser import parse
from zby.parser_errors import ZbySyntaxError
from zby.tokens import Position, Span


def execute(source: str, stdin: str = "") -> str:
    output = io.StringIO()
    run(source, stdout=output, stdin=io.StringIO(stdin))
    return output.getvalue()


class RuntimeHappyPath(unittest.TestCase):
    def test_binary_operands_evaluate_left_to_right(self):
        definitions = '''
fn left() -> int { print("left"); return 4; }
fn right() -> int { print("right"); return 2; }
'''
        self.assertEqual(execute(definitions + 'print(left() - right());'), 'left\nright\n2\n')
        output = io.StringIO()
        vm = Interpreter(stdout=output)
        vm.run(parse(definitions + 'fn fail_left() -> int { print("failed"); return missing; }'))
        with self.assertRaises(ZbyRuntimeError) as ctx:
            vm.run(parse('print(fail_left() - right());'))
        self.assertEqual(ctx.exception.category, 'NameError')
        self.assertEqual(output.getvalue(), 'failed\n')

    def test_successful_arguments_evaluate_in_order_before_function_body(self):
        source = '''
fn left() -> int { print("left"); return 4; }
fn right() -> int { print("right"); return 2; }
fn combine(a: int, b: int) -> int { print("body"); return a - b; }
print(combine(left(), right()));
'''
        self.assertEqual(execute(source), 'left\nright\nbody\n2\n')

    def test_return_from_nested_loops_cleans_scope_and_stacks(self):
        stdout = io.StringIO()
        vm = Interpreter(stdout=stdout)
        vm.run(parse('''
fn first() -> int {
    for (let i: int = 0; i < 2; i = i + 1) {
        let j: int = 0;
        while (j < 2) {
            j = j + 1;
            return j;
        }
    }
    return 99;
}
print(first());
'''))
        self.assertEqual(stdout.getvalue(), '1\n')
        self.assertIs(vm.scope, vm.global_scope)
        self.assertEqual((vm.call_stack, vm.return_types, vm.global_scope.values), ([], [], {}))

    def test_integer_precedence(self):
        self.assertEqual(execute('let answer: int = 2 + 3 * 4; print(answer);'), '14\n')

    def test_float_and_int_division(self):
        self.assertEqual(execute('print(7 / 2, int_div(-7, 3), -7 % 3);'), '3.5 -3 2\n')

    def test_int_is_arbitrary_precision(self):
        self.assertEqual(execute('print(999999999999999999999999 + 1);'), '1000000000000000000000000\n')

    def test_very_large_int_beyond_host_decimal_limit(self):
        digits = '9' * 5000
        self.assertEqual(execute(f'print({digits} + 1);'), '1' + '0' * 5000 + '\n')
        self.assertEqual(execute(f'print(to_int("{digits}"));'), digits + '\n')

    def test_huge_division_finite_quotient(self):
        huge = '1' + '0'*400
        self.assertEqual(execute(f'print({huge} / {huge});'), '1.0\n')

    def test_signed_float_zero(self):
        self.assertEqual(execute('print(-0.0, -0.0 == 0.0);'), '-0.0 true\n')

    def test_typed_reassignment(self):
        self.assertEqual(execute('let i: int = 1; i = i + 2; print(i);'), '3\n')

    def test_strings_and_utf8(self):
        self.assertEqual(execute('print("你好" + " 世界", len("你🙂"), "中国"[1]);'), '你好 世界 2 国\n')

    def test_print_no_args_and_multiple(self):
        self.assertEqual(execute('print(); print("X", true, 1.0);'), '\nX true 1.0\n')

    def test_not_and_comparison_precedence(self):
        self.assertEqual(execute('print(not 3 < 5, not (3 > 5));'), 'false true\n')

    def test_bool_short_circuit_skips_zero_division(self):
        self.assertEqual(execute('print(false and (1 / 0 > 0.0), true or (1 / 0 > 0.0));'), 'false true\n')

    def test_bool_skipped_wrong_rhs(self):
        self.assertEqual(execute('print(false and 123, true or "broken");'), 'false true\n')

    def test_signed_modulo(self):
        self.assertEqual(execute('print(-7 % 3, 7 % -3, -7 % -3);'), '2 -2 -1\n')

    def test_numeric_conversions(self):
        self.assertEqual(execute('print(to_int("+42"), to_int(-3.9), to_float("3"), to_float("-0"));'),
                         '42 -3 3.0 -0.0\n')

    def test_to_string_and_bool(self):
        self.assertEqual(execute('print(to_string(true), to_string(1.0), to_string(44));'), 'true 1.0 44\n')

    def test_input_prompt_and_empty(self):
        self.assertEqual(execute('let s: string = input("Name: "); print(s);', '小雨  \r\n'), 'Name: 小雨  \n')
        self.assertEqual(execute('print(input());', '\n'), '\n')

    def test_whitespace_string_length(self):
        self.assertEqual(execute('print(len("é"));'), '2\n')

    def test_if_elif_else(self):
        self.assertEqual(execute('let x: int = 4; if (x > 5) { print(1); } else if (x < 5) { print(2); } else { print(3); }'), '2\n')

    def test_local_scope_and_shadow(self):
        self.assertEqual(execute('let x: int = 1; if (true) { let x: int = 5; print(x); } print(x);'), '5\n1\n')

    def test_for_loop_continue_updates(self):
        src = '''for(let i: int = 0; i < 5; i = i + 1) {
            if (i == 1) { continue; }
            if (i == 4) { break; }
            print(i);
        }'''
        self.assertEqual(execute(src), '0\n2\n3\n')

    def test_while_loop(self):
        self.assertEqual(execute('let i: int=0; while (i<3) { print(i); i=i+1; }'), '0\n1\n2\n')

    def test_void_function_and_return(self):
        src='fn hello() -> void { print("Hi"); return; } hello();'
        self.assertEqual(execute(src), 'Hi\n')

    def test_user_function_and_call(self):
        src='fn add(a: int,b: int)->int { return a+b; } print(add(3,4));'
        self.assertEqual(execute(src), '7\n')

    def test_fn_params_shadow_global(self):
        src='let n:int=10; fn plus(n:int)->int { return n+1; } print(plus(3), n);'
        self.assertEqual(execute(src), '4 10\n')

    def test_function_updates_global(self):
        src='let n:int=1; fn step()->void { n=n+1; } step(); print(n);'
        self.assertEqual(execute(src), '2\n')

    def test_mutual_recursion_registered_before_calls(self):
        src='''fn even(n:int)->bool { if(n==0){return true;} return odd(n-1); }
        fn odd(n:int)->bool { if(n==0){return false;} return even(n-1); }
        print(even(4), odd(5));'''
        self.assertEqual(execute(src), 'true true\n')


class RuntimeErrors(unittest.TestCase):
    def test_deep_composite_output_and_clone_fail_without_changing_source(self):
        depth = sys.getrecursionlimit() + 10
        declarations = ['struct T0 { value: int; }', 'let a0: T0 = T0 { value: 7 };']
        for i in range(1, depth + 1):
            declarations.extend((
                f"struct T{i} {{ child: T{i - 1}; }}",
                f"let a{i}: T{i} = T{i} {{ child: a{i - 1} }};",
            ))
        stdout = io.StringIO()
        vm = Interpreter(stdout=stdout)
        vm.run(parse("\n".join(declarations)))
        for source, detail in (
            (f"print(a{depth});", "格式化复合值时资源不足"),
            (f"let copy: T{depth} = clone(a{depth});", "深拷贝时资源不足"),
        ):
            with self.subTest(source=source):
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    vm.run(parse(source))
                self.assertEqual((ctx.exception.category, ctx.exception.detail), ("ResourceError", detail))
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("copy", vm.global_scope.values)
                value = vm.global_scope.values[f"a{depth}"].value
                for i in range(depth, 0, -1):
                    self.assertIs(value, vm.global_scope.values[f"a{i}"].value)
                    value = value.fields["child"]
                self.assertIs(value, vm.global_scope.values["a0"].value)
                self.assertEqual(value.fields["value"], 7)

    def test_reuse_interpreter_after_runtime_and_recursion_errors(self):
        cases = (
            (
                128,
                'fn fail() -> void { for (let i: int = 0; i < 1; i = i + 1) { print(1 / 0); } }',
                'ZeroDivisionError', '除数不能为零',
            ),
            (4, 'fn fail() -> void { fail(); }', 'ResourceError', '函数调用深度超过当前原型上限'),
            (
                sys.getrecursionlimit() + 10, 'fn fail() -> void { fail(); }',
                'ResourceError', '函数调用耗尽解释器递归资源',
            ),
        )
        for limit, function, category, detail in cases:
            with self.subTest(limit=limit, category=category):
                stdout = io.StringIO()
                vm = Interpreter(stdout=stdout, max_call_depth=limit)
                vm.run(parse('let seen: int[] = []; ' + function))
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    vm.run(parse('push(seen, 7); fail(); print("after");'))
                self.assertEqual((ctx.exception.category, ctx.exception.detail), (category, detail))
                self.assertTrue(ctx.exception.calls)
                self.assertEqual(stdout.getvalue(), '')
                self.assertIs(vm.scope, vm.global_scope)
                self.assertEqual((vm.call_stack, vm.return_types), ([], []))
                vm.run(parse('fn ok() -> int { return seen[0]; } print(ok());'))
                self.assertEqual(stdout.getvalue(), '7\n')

    def expect_error(self, code: str, category: str, detail: str | None = None):
        with self.assertRaises(ZbyRuntimeError) as cm:
            execute(code)
        self.assertEqual(cm.exception.category, category)
        if detail:
            self.assertIn(detail, str(cm.exception))
        return cm.exception

    def test_type_mismatch(self):
        self.expect_error('let i: int = "hello";', 'TypeError', '期望 int')

    def test_len_and_index_type_errors_carry_type_fields(self):
        for source, actual in (
            ('len(1);', 'int'),
            ('print(1[0]);', 'int'),
            ('len(true);', 'bool'),
            ('print(1.5[0]);', 'float'),
        ):
            with self.subTest(source=source):
                error = self.expect_error(source, 'TypeError')
                self.assertEqual(error.expected_type, 'string 或数组')
                self.assertEqual(error.actual_type, actual)

    def test_builtin_type_errors_carry_type_fields(self):
        for source, expected, actual in (
            ('push(1, 2);', '数组', 'int'),
            ('pop(1);', '数组', 'int'),
            ('clone(1);', '数组或结构体', 'int'),
            ('let a: int[] = []; to_int(a);', 'int 或 float 或 string', 'int[]'),
            ('let a: int[] = []; to_float(a);', 'int 或 float 或 string', 'int[]'),
            ('let a: int[] = []; to_string(a);', 'int 或 float 或 string 或 bool', 'int[]'),
            ('print(print());', '基本类型或数组或结构体', 'void'),
        ):
            with self.subTest(source=source):
                error = self.expect_error(source, 'TypeError')
                self.assertEqual((error.expected_type, error.actual_type), (expected, actual))

    def test_operator_and_access_type_errors_carry_type_fields(self):
        for source, expected, actual in (
            ('print(-true);', 'int 或 float', 'bool'),
            ('print(1 + 2.0);', '同类型的 int 或 float 或 string', 'int 与 float'),
            ('print(true + false);', 'int 或 float 或 string', 'bool'),
            ('print([1] == [2]);', 'int 或 float 或 string 或 bool', 'int[]'),
            ('print("a" < "b");', 'int 或 float', 'string'),
            ('print(1.0 % 2.0);', 'int', 'float'),
            ('print("a" % "b");', 'int', 'string'),
            ('print(1.field);', '结构体', 'int'),
            ('let a: int = 1; a.field = 2;', '结构体', 'int'),
            ('let a: int = 1; a[0] = 2;', '数组', 'int'),
            ('let a: string = "x"; a[0] = "y";', '数组', 'string'),
            ('let a: int = 1; a();', '函数', 'int'),
            ('print([[1]]);', '基本类型或结构体', 'int[]'),
        ):
            with self.subTest(source=source):
                error = self.expect_error(source, 'TypeError')
                self.assertEqual((error.expected_type, error.actual_type), (expected, actual))

    def test_return_type_errors_carry_type_fields_when_value_is_known(self):
        for source, expected, actual in (
            ('fn f() -> void { return 1; } f();', 'void', 'int'),
            ('fn f() -> int { return; } f();', 'int', 'void'),
            ('fn f() -> void { return print(); } f();', None, 'void'),
        ):
            with self.subTest(source=source):
                error = self.expect_error(source, 'TypeError')
                self.assertEqual((error.expected_type, error.actual_type), (expected, actual))

    def test_untyped_empty_array_does_not_invent_type_fields(self):
        for name in ('to_int', 'to_float', 'to_string'):
            with self.subTest(name=name):
                error = self.expect_error(f'{name}([]);', 'TypeError', '空数组 [] 必须有明确的数组类型上下文')
                self.assertIsNone(error.expected_type)
                self.assertIsNone(error.actual_type)

    def test_invalid_void_annotations_carry_type_fields(self):
        span = Span(Position(0, 1, 1), Position(4, 1, 5))
        for is_array, allow_void, expected, actual in (
            (False, False, '非 void 类型', 'void'),
            (True, True, '有效的一维数组类型', 'void[]'),
        ):
            with self.subTest(is_array=is_array):
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    Interpreter().check_type_ref(A.TypeRef('void', is_array, span), allow_void=allow_void)
                error = ctx.exception
                self.assertEqual(error.category, 'TypeError')
                self.assertEqual((error.expected_type, error.actual_type), (expected, actual))

    def test_bool_not_int(self):
        self.expect_error('print(true + 1);', 'TypeError')
        self.expect_error('print(1 == 1.0);', 'TypeError')

    def test_float_overflow_literal(self):
        self.expect_error('print(1e309);', 'ValueError', 'binary64')

    def test_float_overflow_arithmetic(self):
        self.expect_error('print(1e308 * 10.0);', 'ValueError')

    def test_int_div_overflow(self):
        huge = '1' + '0'*400
        self.expect_error(f'print({huge} / 1);', 'ValueError')

    def test_div_zero(self):
        self.expect_error('print(1 / 0);', 'ZeroDivisionError')
        self.expect_error('print(int_div(1,0));', 'ZeroDivisionError')

    def test_wrong_conversion(self):
        for code in ('to_int("042");', 'to_int(" 42 ");', 'to_float("nan");'):
            with self.subTest(code=code):
                self.expect_error('print(' + code[:-1] + ');', 'ValueError')

    def test_not_int(self):
        self.expect_error('print(not 1);', 'TypeError')

    def test_undefined_name(self):
        self.expect_error('print(missing);', 'NameError')

    def test_duplicate_variable(self):
        self.expect_error('let a:int=1; let a:int=2;', 'NameError')

    def test_builtin_name_collision(self):
        self.expect_error('let print: int = 3;', 'NameError')

    def test_func_arity_precedes_argument_effect(self):
        out = io.StringIO()
        with self.assertRaises(ZbyRuntimeError) as cm:
            run('fn add(x:int)->int {return x;} add(print("never"), 2);', stdout=out)
        self.assertEqual(out.getvalue(), '')
        self.assertEqual(cm.exception.category, 'ArgumentError')

    def test_func_type_precedes_later_argument_effect(self):
        out = io.StringIO()
        with self.assertRaises(ZbyRuntimeError) as cm:
            run('fn f(x:int,y:int)->void {} f("wrong", print("never"));', stdout=out)
        self.assertEqual(cm.exception.category, 'TypeError')
        self.assertEqual(out.getvalue(), '')

    def test_short_circuit_evaluated_rhs_type_error(self):
        self.expect_error('print(true and 123);', 'TypeError')

    def test_non_bool_condition(self):
        self.expect_error('if(1){print(2);}', 'TypeError')

    def test_missing_return(self):
        self.expect_error('fn f()->int {} print(f());', 'ValueError', '没有 return')

    def test_wrong_return_type(self):
        self.expect_error('fn f()->int{return "x";} f();', 'TypeError')

    def test_void_return_has_value(self):
        self.expect_error('fn f()->void{return 1;} f();', 'TypeError')

    def test_invalid_input_eof(self):
        self.expect_error('print(input());', 'InputError')

    def test_wrong_index(self):
        self.expect_error('print("ab"[-1]);', 'IndexError')
        self.expect_error('print("ab"[2]);', 'IndexError')
        self.expect_error('print("ab"[1.0]);', 'TypeError')

    def test_unregistered_function_at_call_time(self):
        self.expect_error('first(); fn first()->void{}', 'NameError')

    def test_invalid_ast_call_targets_are_type_errors(self):
        target_span = Span(Position(0, 1, 1), Position(7, 1, 8))
        call_span = Span(target_span.start, Position(22, 1, 23))
        name = A.NameExpr('print', target_span)
        side_effect = A.CallExpr(name, (A.StringExpr('argument ran', call_span),), call_span)
        for callee in (
            A.GroupExpr(name, target_span),
            A.FieldExpr(name, 'method', target_span),
            A.IndexExpr(name, A.IntegerExpr('0', target_span), target_span),
            A.CallExpr(name, (), target_span),
        ):
            with self.subTest(callee=type(callee).__name__):
                call = A.CallExpr(callee, (side_effect,), call_span)
                program = A.Program((A.CallStatement(call, call_span),), call_span)
                output = io.StringIO()
                with self.assertRaises(ZbyRuntimeError) as ctx:
                    Interpreter(filename='manual.zby', stdout=output).run(program)
                error = ctx.exception
                self.assertNotIsInstance(error, PrototypeLimitError)
                self.assertEqual(error.category, 'TypeError')
                self.assertEqual(error.detail, '函数只能通过标识符直接调用')
                self.assertIsNone(error.expected_type)
                self.assertIsNone(error.actual_type)
                self.assertEqual((error.filename, error.line, error.column), ('manual.zby', 1, 1))
                self.assertEqual((error.end_line, error.end_column), (1, 8))
                self.assertEqual(output.getvalue(), '')

    def test_call_stack(self):
        err = self.expect_error('fn f()->int{return 1 / 0;} print(f());', 'ZeroDivisionError')
        self.assertIn('f()', str(err))

    def test_depth_limit(self):
        with self.assertRaises(ZbyRuntimeError) as cm:
            run('fn go()->void{ go(); } go();', max_call_depth=4, stdout=io.StringIO())
        self.assertEqual(cm.exception.category, 'ResourceError')

    def test_early_parser_error_no_output(self):
        out = io.StringIO()
        with self.assertRaises(ZbySyntaxError):
            run('print("before"); break;', stdout=out)
        self.assertEqual(out.getvalue(), '')

    def test_early_lexer_error_no_output(self):
        out = io.StringIO()
        with self.assertRaises(LexError):
            run('print("before"); let x:int=012;', stdout=out)
        self.assertEqual(out.getvalue(), '')

    def test_error_after_print_does_not_rollback(self):
        out=io.StringIO()
        with self.assertRaises(ZbyRuntimeError):
            run('print("before"); print(1/0); print("after");', stdout=out)
        self.assertEqual(out.getvalue(), 'before\n')

    def test_cli_success_and_error(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'demo.zby'
            p.write_text('print("Hello", 42);', encoding='utf-8')
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(p)]),0)
            self.assertEqual(out.getvalue(),'Hello 42\n')
            p.write_text('print(1 / 0);',encoding='utf-8')
            err=io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(main([str(p)]),1)
            self.assertIn('ZeroDivisionError',err.getvalue())

    def test_composites_implemented_in_stage_two(self):
        self.assertEqual(execute('let a:int[]=[1,2]; print(a);'), "[1, 2]\n")
        self.assertEqual(execute('struct S{x:int;} let a:S=S{x:3}; print(a);'), "S { x: 3 }\n")


if __name__ == '__main__':
    unittest.main()
