"""Automated end-to-end tests for the Sift Phase 3 pipeline."""
import io
import unittest
from pathlib import Path
from contextlib import redirect_stdout

import pandas as pd

from scanner import scan
from parser import parse
from ScopeChecker import ScopeChecker
from type_checker import TypeChecker
from code_generator import generate

ROOT = Path(__file__).resolve().parents[1]


def compile_sift(source):
    tokens, symbols, lexical_errors = scan(source)
    if lexical_errors:
        return {"stage": "scanner", "error": lexical_errors}
    parsed = parse(tokens)
    if not parsed["success"]:
        return {"stage": "parser", "error": parsed["error"]}
    tree = parsed["tree"]
    scope = ScopeChecker().check(tree)
    if not scope["success"]:
        return {"stage": "scope", "error": scope["error"]}
    types = TypeChecker().check(tree)
    if not types["success"]:
        return {"stage": "type", "error": types["error"]}
    code = generate(tree)
    compile(code, "<generated-sift>", "exec")
    return {
        "stage": "complete",
        "tokens": tokens,
        "symbols": symbols,
        "tree": tree,
        "scope": scope,
        "types": types,
        "code": code,
    }


class Phase3PipelineTests(unittest.TestCase):
    def test_complete_pipeline_and_csv_execution(self):
        source = '''analysis Test
load students from "students.csv" with (name text, grade number)
let average = mean(students.grade)
let total = sum(students.grade)
let message = "Average: " + average + 1
show message
show total
end'''
        result = compile_sift(source)
        self.assertEqual(result["stage"], "complete", result.get("error"))
        self.assertTrue(result["scope"]["success"])
        self.assertTrue(result["types"]["success"])
        self.assertIn("str(", result["code"])

        captured = []
        namespace = {
            "csv_files": {"students.csv": str(ROOT / "students.csv")},
            "_capture": captured,
        }
        # Replace generated helper's print with capture to assert runtime output.
        code = result["code"].replace("print(display_value)", "_capture.append(display_value)")
        exec(compile(code, "<generated-sift>", "exec"), namespace)
        self.assertEqual(len(captured), 2)
        self.assertIn("Average:", captured[0])
        self.assertEqual(captured[1], 711)

    def test_nested_text_concatenation_is_safe(self):
        source = '''analysis TextConcat
let text_value = "hello" + 1 + 2
show text_value
end'''
        result = compile_sift(source)
        self.assertEqual(result["stage"], "complete", result.get("error"))
        output = []
        code = result["code"].replace("print(display_value)", "_capture.append(display_value)")
        exec(compile(code, "<generated-sift>", "exec"), {"_capture": output})
        self.assertEqual(output, ["hello12"])

    def test_type_error_stops_before_generation(self):
        source = '''analysis TypeError
let amount = 10
amount = "ten"
end'''
        result = compile_sift(source)
        self.assertEqual(result["stage"], "type")
        self.assertIn("Cannot assign text", result["error"])

    def test_scope_error_stops_before_type_checking(self):
        source = '''analysis ScopeError
show missing_value
end'''
        result = compile_sift(source)
        self.assertEqual(result["stage"], "scope")
        self.assertIn("not declared", result["error"])

    def test_generated_python_is_syntactically_valid(self):
        source = '''analysis IfExample
let x = 3
if x > 2 then show "yes" otherwise show "no" done
end'''
        result = compile_sift(source)
        self.assertEqual(result["stage"], "complete", result.get("error"))
        compile(result["code"], "<generated-sift>", "exec")


if __name__ == "__main__":
    unittest.main(verbosity=2)
