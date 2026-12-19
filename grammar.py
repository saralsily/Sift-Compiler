
prod = {
    0: ("S'", ["program"]),

    1: ("program", ["ANALYSIS", "ID", "stmts", "END"]),

    2: ("stmts", ["stmts", "stmt"]),
    3: ("stmts", []),

    4: ("stmt", ["LOAD", "ID", "FROM", "STRLIT", "WITH", "(", "cols", ")"]),
    5: ("stmt", ["LET", "ID", "ASSIGN", "expr"]),
    6: ("stmt", ["ID", "ASSIGN", "expr"]),
    7: ("stmt", ["KEEP", "ID", "WHERE", "cond"]),
    8: ("stmt", ["SORT", "ID", "BY", "ID", "order"]),
    9: ("stmt", ["SHOW", "expr"]),
    10: ("stmt", ["PLOT", "kind", "ID", "ID", "BY", "ID"]),
    11: ("stmt", ["IF", "cond", "THEN", "stmts", "DONE"]),
    12: ("stmt", ["IF", "cond", "THEN", "stmts", "OTHERWISE", "stmts", "DONE"]),

    13: ("cols", ["cols", ",", "col"]),
    14: ("cols", ["col"]),

    15: ("col", ["ID", "type"]),

    16: ("type", ["NUMBER_T"]),
    17: ("type", ["TEXT_T"]),

    18: ("order", ["ASC"]),
    19: ("order", ["DESC"]),

    20: ("kind", ["BAR"]),
    21: ("kind", ["LINE"]),

    22: ("cond", ["expr", "RELOP", "expr"]),

    23: ("expr", ["expr", "+", "term"]),
    24: ("expr", ["expr", "-", "term"]),
    25: ("expr", ["term"]),

    26: ("term", ["term", "*", "factor"]),
    27: ("term", ["term", "/", "factor"]),
    28: ("term", ["factor"]),

    29: ("factor", ["NUMLIT"]),
    30: ("factor", ["STRLIT"]),
    31: ("factor", ["ID"]),
    32: ("factor", ["ID", "(", "ID", ".", "ID", ")"]),
    33: ("factor", ["ID", "(", "ID", ")"]),
    34: ("factor", ["(", "expr", ")"])
}


n = [
    "program",
    "stmts",
    "stmt",
    "cols",
    "col",
    "type",
    "order",
    "kind",
    "cond",
    "expr",
    "term",
    "factor"
]
