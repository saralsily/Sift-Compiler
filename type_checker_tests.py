"""Original mock tests and real Sift integration test (comments preserved)."""

from type_checker import TypeChecker, TypeCheckError


if __name__ == "__main__":
    checker = TypeChecker()

    number_node = {
        "symbol": "NUMLIT",
        "label": "10",
        "line": 2
    }

    text_node = {
        "symbol": "STRLIT",
        "label": "hello",
        "line": 3
    }

    print("Number type:", checker.get_type(number_node))
    print("Text type:", checker.get_type(text_node))

        # small test   to make sure the checker can recognize basic types ^^

    variable_node = {
        "symbol": "ID",
        "label": "x",
        "line": 4,
        "binding": {
            "name": "x",
            "type": "number"
        }
    }

    print("Variable type:", checker.get_type(variable_node))  


 # test whether your checker can recognize the type of a variable using symbol-table information


    new_value = {
        "symbol": "STRLIT",
        "label": "hello",
        "line": 5
    }

    try:
        checker.check_assignment(variable_node, new_value)
        print("Assignment valid")
    except TypeCheckError as error:
        print(error)


    print("\nArithmetic tests:")

    print(
        "10 - 5:",
        checker.check_arithmetic(
            number_node,
            "-",
            {"symbol": "NUMLIT", "label": "5", "line": 6}
        )
    )

    try:
        checker.check_arithmetic(number_node, "-", text_node)
    except TypeCheckError as error:
        print(error)



    print("\nText concatenation tests:")

    print(
        "text + text:",
        checker.check_arithmetic(text_node, "+", text_node)
    )

    print(
        "text + number:",
        checker.check_arithmetic(text_node, "+", number_node)
    )

    print(
        "number + number:",
        checker.check_arithmetic(number_node, "+", number_node)
    )

    try:
        checker.check_arithmetic(text_node, "*", number_node)
    except TypeCheckError as error:
        print(error)


    print("\nAggregate function tests:")

    score_column = {
        "symbol": "ID",
        "label": "score",
        "line": 7,
        "binding": {
            "name": "score",
            "kind": "column",
            "type": "number",
            "scope": "students"
        }
    }

    name_column = {
        "symbol": "ID",
        "label": "name",
        "line": 8,
        "binding": {
            "name": "name",
            "kind": "column",
            "type": "text",
            "scope": "students"
        }
    }

    for function in ["mean", "sum", "min", "max"]:
        print(
            f"{function}(students.score):",
            checker.check_aggregate(function, score_column)
        )

    try:
        checker.check_aggregate("mean", name_column)
    except TypeCheckError as error:
        print(error)


    print("\nCount function tests:")

    students_table = {
        "symbol": "ID",
        "label": "students",
        "line": 9,
        "binding": {
            "name": "students",
            "kind": "table",
            "type": "table",
            "scope": "global"
        }
    }

    print(
        "count(students):",
        checker.check_count(students_table)
    )

    try:
        checker.check_count(variable_node)
    except TypeCheckError as error:
        print(error)



    print("\nComparison tests:")

    print(
        "10 > 5:",
        checker.check_comparison(number_node, ">", number_node)
    )

    print(
        "text == text:",
        checker.check_comparison(text_node, "==", text_node)
    )

    try:
        checker.check_comparison(text_node, ">", text_node)
    except TypeCheckError as error:
        print(error)

    try:
        checker.check_comparison(number_node, "==", text_node)
    except TypeCheckError as error:
        print(error)



    print("\nPlot tests:")

    print(
        "Y=score, X=name:",
        checker.check_plot(score_column, name_column)
    )

    print(
        "Y=score, X=score:",
        checker.check_plot(score_column, score_column)
    )

    try:
        checker.check_plot(name_column, score_column)
    except TypeCheckError as error:
        print(error)


#temporary integration test to check that the type checker works with the scope checker and parser. This will be replaced with a more comprehensive integration test later.
    print("\nReal Sift integration test:")

    from scanner import scan
    from parser import parse
    from ScopeChecker import ScopeChecker


    

    
    
    
    
    
    
    
    
    
    source = """analysis Test
load students from "students.csv" with (name text, score number)
let average = mean(students.score)
let total = sum(students.score)
let lowest = min(students.score)
let highest = max(students.score)
let student_count = count(students)
show average
show total
show lowest
show highest
show student_count
end"""










    tokens, _, lexical_errors = scan(source)

    if lexical_errors:
        print("Lexical errors:", lexical_errors)
    else:
        parsed = parse(tokens)

        if not parsed["success"]:
            print("Parser error:", parsed["error"])
        else:
            tree = parsed["tree"]
            scope_result = ScopeChecker().check(tree)

            if not scope_result["success"]:
                print("Scope error:", scope_result["error"])
            else:
                print("Scope check: PASS")

                result = checker.check(tree)

                print("Type check:", result)

