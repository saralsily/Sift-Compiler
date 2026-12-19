from SymbolTable import SymbolTable, ScopeError


class ScopeChecker:

    def __init__(self):

        self.table = SymbolTable()


    # Start semantic scope checking

    def check(self, tree):

        self.table = SymbolTable()

        if not isinstance(tree, dict) or tree.get("label") != "program":

            raise ValueError(
                "Pass the program dictionary from parse(tokens)['tree']."
            )

        try:

            self.statements(tree["children"][2])

        except ScopeError as error:

            return {
                "success": False,
                "error": str(error),
                "table": self.table
            }

        return {
            "success": True,
            "error": None,
            "table": self.table
        }


    # Visit statements in their original order

    def statements(self, node):

        pending = []

        while len(node["children"]) == 2:

            node, stmt = node["children"]

            pending.append(stmt)

        for stmt in reversed(pending):

            self.statement(stmt["children"])


    # Handle if and otherwise scopes

    def block(self, body, branch):

        self.table.enter_scope(branch)

        try:

            self.statements(body)

        finally:

            self.table.exit_scope()


    # Read columns from the load statement

    def columns(self, table, node):

        parts = node["children"]

        if len(parts) == 3:

            self.columns(table, parts[0])

        name, data_type = parts[-1]["children"]

        kind = data_type["children"][0]["label"].lower()

        name["binding"] = self.table.declare_column(
            table,
            name["label"],
            kind,
            name["line"]
        )


    # Resolve a variable or table

    def resolve(self, token, kind=None):

        entry = self.table.lookup(
            token["label"],
            token["line"],
            kind
        )

        token["binding"] = entry

        return entry["type"]


    # Resolve a column

    def column(self, table, token):

        token["binding"] = self.table.lookup_column(
            table,
            token["label"],
            token["line"]
        )


    # Check each statement

    def statement(self, parts):

        op = parts[0]["symbol"]


        # LOAD

        if op == "LOAD":

            name = parts[1]

            name["binding"] = self.table.declare_table(
                name["label"],
                name["line"]
            )

            self.columns(
                name["label"],
                parts[6]
            )


        # LET

        elif op == "LET":

            name = parts[1]

            data_type = self.expression(parts[3])

            name["binding"] = self.table.declare_variable(
                name["label"],
                data_type,
                name["line"]
            )


        # Assignment

        elif op == "ID":

            self.resolve(parts[0], "variable")

            self.expression(parts[2])


        # SHOW

        elif op == "SHOW":

            self.expression(
                parts[1],
                allow_table=True
            )


        # KEEP

        elif op == "KEEP":

            self.resolve(parts[1], "table")

            self.condition(
                parts[3],
                parts[1]["label"]
            )


        # SORT

        elif op == "SORT":

            self.resolve(parts[1], "table")

            self.column(
                parts[1]["label"],
                parts[3]
            )


        # PLOT

        elif op == "PLOT":

            self.resolve(parts[2], "table")

            for token in (parts[3], parts[5]):

                self.column(
                    parts[2]["label"],
                    token
                )


        # IF and OTHERWISE

        elif op == "IF":

            self.condition(parts[1])

            self.block(
                parts[3],
                "if"
            )

            if len(parts) == 7:

                self.block(
                    parts[5],
                    "otherwise"
                )

        else:

            raise ValueError(
                f"Unsupported statement {op}"
            )


    # Check conditions

    def condition(self, node, table=None):

        left, operator, right = node["children"]

        self.expression(left, table)

        self.expression(right, table)


    # Check expressions and infer basic types

    def expression(self, node, table=None, allow_table=False):

        parts = node["children"]

        first = parts[0]


        # Single element

        if len(parts) == 1:

            if first["children"]:

                return self.expression(
                    first,
                    table,
                    allow_table
                )


            # Number literal

            if first["symbol"] == "NUMLIT":

                return "number"


            # Text literal

            if first["symbol"] == "STRLIT":

                return "text"


            # Identifier inside KEEP

            if table is not None:

                first["binding"] = self.table.lookup_keep(
                    table,
                    first["label"],
                    first["line"]
                )

                return first["binding"]["type"]


            # Normal identifier

            return self.resolve(
                first,
                None if allow_table else "variable"
            )


        # Parentheses

        if first.get("symbol") == "(":

            return self.expression(
                parts[1],
                table,
                allow_table
            )


        # Arithmetic expressions

        if len(parts) == 3:

            left = self.expression(
                parts[0],
                table
            )

            right = self.expression(
                parts[2],
                table
            )

            if parts[1]["label"] == "+" and "text" in (left, right):

                return "text"

            return "number"


        # Built-in functions

        if first["label"] not in (
            "count",
            "mean",
            "sum",
            "min",
            "max"
        ):

            raise ScopeError(
                first["line"],
                f"Unknown function {first['label']}."
            )

        self.resolve(
            parts[2],
            "table"
        )

        if len(parts) == 6:

            self.column(
                parts[2]["label"],
                parts[4]
            )

        return "number"


def check(tree):

    return ScopeChecker().check(tree)