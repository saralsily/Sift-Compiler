import unittest

from scanner import scan
from parser import parse
from ScopeChecker import check


def run_case(body):

    tokens, _, errors = scan(
        "analysis Test\n" + body + "\nend"
    )

    assert not errors, errors

    result = parse(tokens)

    assert result["success"], result["error"]

    return check(result["tree"])


load = 'load t from "t.csv" with (city text, score number)\n'


class Tests(unittest.TestCase):

    # Test a valid program

    def test_valid(self):

        result = run_case(load + """let limit = 60
keep t where score >= limit
let total = count(t)
let avg = mean(t.score)
let msg = "Average " + (avg * 2)
limit = limit + 1
sort t by score desc
show t
plot bar t score by city
if avg > 80 then let x = avg show x otherwise let x = msg show x done""")

        self.assertTrue(
            result["success"],
            result["error"]
        )

        table = result["table"]

        self.assertEqual(
            table.lookup("msg", 10)["type"],
            "text"
        )

        self.assertEqual(
            len(table.scopes),
            1
        )

        self.assertEqual(
            len({
                e["scope"]
                for e in table.entries
                if e["name"] == "x"
            }),
            2
        )


    # Test column scopes

    def test_columns(self):

        result = run_case(
            load +
            'load u from "u.csv" with (score text) let score = "x"'
        )

        table = result["table"]

        self.assertEqual(
            table.lookup_keep("t", "score", 4)["type"],
            "number"
        )

        self.assertEqual(
            table.lookup_keep("u", "score", 4)["type"],
            "text"
        )


    # Test variable shadowing

    def test_shadow(self):

        result = run_case(
            'let x = 1 if x > 0 then let x = "a" '
            'if x == "a" then show x done done show x'
        )

        self.assertTrue(
            result["success"],
            result["error"]
        )

        self.assertEqual(
            result["table"].lookup("x", 3)["type"],
            "number"
        )


# Invalid programs

cases = [

    (
        "show x let x = 1",
        2,
        "not declared"
    ),

    (
        "let x = x",
        2,
        "not declared"
    ),

    (
        "x = 1",
        2,
        "not declared"
    ),

    (
        "let x = 1\nlet x = 2",
        3,
        "already declared"
    ),

    (
        load + load,
        3,
        "already declared"
    ),

    (
        load + "let t = 1",
        3,
        "already declared"
    ),

    (
        'load t from "a" with (x text, x number)',
        2,
        "already declared"
    ),

    (
        "if 1 == 1 then let x = 2 done\nshow x",
        3,
        "not declared"
    ),

    (
        "if 1 == 1 then let x = 2 otherwise\nshow x done",
        3,
        "not declared"
    ),

    (
        "sort t by age asc",
        2,
        "not been loaded"
    ),

    (
        load + "let age = 2 sort t by age asc",
        3,
        "no column"
    ),

    (
        load + "let age = 2 plot line t score by age",
        3,
        "no column"
    ),

    (
        load + "plot bar t age by city",
        3,
        "no column"
    ),

    (
        load + "show mean(t.age)",
        3,
        "no column"
    ),

    (
        "let t = 1 show count(t)",
        2,
        "not a table"
    ),

    (
        load + "keep t where score >\nlimit",
        4,
        "not declared"
    ),

    (
        load + "show score",
        3,
        "not declared"
    )

]


def error_case(body, line, message):

    def test(self):

        result = run_case(body)

        self.assertFalse(
            result["success"]
        )

        self.assertTrue(
            result["error"].startswith(f"Line {line}:"),
            result["error"]
        )

        self.assertIn(
            message,
            result["error"]
        )

    return test


for i, case in enumerate(cases):

    setattr(
        Tests,
        f"test_error_{i}",
        error_case(*case)
    )


if __name__ == "__main__":

    unittest.main()