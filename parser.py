import csv
from grammar import prod, n
from pathlib import Path
import csv

try:
    from grammar import prod, n

except ImportError:
    from grammar import productions as prod
    from grammar import non_terminals as n


def load_table():

    action = {}
    goto = {}

    path = Path(__file__).with_name("Sift_SLR_Table .csv")

    if not path.exists():

        path = path.with_name("Sift_SLR_Table.csv")

    with open(path, encoding="utf-8-sig", newline="") as file:

        csvread = csv.DictReader(file)

        for row in csvread:

            st = int(row["State"])

            action[st] = {}
            goto[st] = {}

            for col, value in row.items():

                value = value.strip()

                if col == "State" or value in ("", "—", "â€”", "-"):
                    continue

                if col in n:

                    goto[st][col] = int(value)

                else:

                    action[st][col] = value

    return action, goto


def maptokens(tokens):

    mapped = []

    for token in tokens:

        t = token["type"]
        lexeme = token["lexeme"]

        if t == "IDENTIFIER":

            symbol = "ID"

        elif t == "NUMBER":

            symbol = "NUMLIT"

        elif t == "TEXT":

            symbol = "STRLIT"

        elif t == "KEYWORD":

            if lexeme.lower() == "number":

                symbol = "NUMBER_T"

            elif lexeme.lower() == "text":

                symbol = "TEXT_T"

            else:

                symbol = lexeme.upper()

        elif lexeme == "=":

            symbol = "ASSIGN"

        elif lexeme in ("<", ">", "<=", ">=", "==", "!="):

            symbol = "RELOP"

        else:

            symbol = lexeme

        mapped.append({
            "symbol": symbol,
            "lexeme": lexeme,
            "line": token["line"]
        })

    mapped.append({
        "symbol": "$",
        "lexeme": "$",
        "line": tokens[-1]["line"] if tokens else 1
    })

    return mapped


def parse(tokens):

    action, goto = load_table()

    tokens = maptokens(tokens)

    stack = [0]

    index = 0
    step = 1

    trace = []
    nodes = []

    while True:

        state = stack[-1]

        current = tokens[index]

        symbol = current["symbol"]

        act = action[state].get(symbol)

        trace.append({
            "step": step,
            "stack": " ".join(map(str, stack)),
            "input": " ".join(t["symbol"] for t in tokens[index:]),
            "action": act if act is not None else "Error"
        })

        step += 1

        # Shift

        if act is not None and act.startswith("s"):

            next_state = int(act[1:])

            stack.append(symbol)
            stack.append(next_state)

            nodes.append({
                "label": current["lexeme"],
                "symbol": symbol,
                "line": current["line"],
                "children": []
            })

            index += 1

        # Reduce

        elif act is not None and act.startswith("r"):

            rule = int(act[1:])

            lhs, rhs = prod[rule]

            count = len(rhs)

            if count > 0:

                children = nodes[-count:]

                del nodes[-count:]
                del stack[-2 * count:]

            else:

                children = [{
                    "label": "ε",
                    "children": []
                }]

            state = stack[-1]

            next_state = goto[state][lhs]

            stack.append(lhs)
            stack.append(next_state)

            nodes.append({
                "label": lhs,
                "children": children
            })

        # Accept

        elif act == "acc":

            return {
                "success": True,
                "trace": trace,
                "tree": nodes[-1],
                "error": None
            }

        # Error

        else:

            expected = ", ".join(action[state].keys())

            found = current["lexeme"]

            line = current["line"]

            error = f"Line {line}: I expected {expected}, but found {found}."

            return {
                "success": False,
                "trace": trace,
                "tree": None,
                "error": error
            }


def format_tree(node, level=0):

    result = "    " * level + node["label"] + "\n"

    for child in node["children"]:

        result += format_tree(child, level + 1)

    return result