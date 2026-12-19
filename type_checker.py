"""Sift Phase 3: Type checking after parsing and scope checking.

The scope checker must run first to attach `binding` information to ID nodes.
"""


class TypeCheckError(Exception):
    """Represents a type error in a Sift program, including its source line."""

    def __init__(self, line, message):
        self.line = line
        super().__init__(f"Line {line}: {message}")


class TypeChecker:
    def __init__(self):
        self.errors = []

    def get_line(self, node):
        """Find a source line even when the current parse-tree node is nonterminal."""
        if node.get("line") is not None:
            return node["line"]
        for child in node.get("children", []):
            line = self.get_line(child)
            if line is not None:
                return line
        return None

    def get_type(self, node):
        """Determine the type of a literal or a resolved identifier."""
        symbol = node.get("symbol")

        # internal helper nodes hold types already inferred from expressions
        if symbol == "TYPE":
            return node["type"]

        # rule 1: number literals have type number; text literals have type text
        if symbol == "NUMLIT":
            return "number"
        if symbol == "STRLIT":
            return "text"

        # identifiers use the type assigned by the scope checker
        if symbol == "ID":
            binding = node.get("binding")
            if binding is None or "type" not in binding:
                raise TypeCheckError(
                    self.get_line(node) or 0,
                    f"Identifier {node.get('label', '?')} has no type information."
                )
            return binding["type"]

        raise TypeCheckError(
            self.get_line(node) or 0,
            f"Cannot determine the type of {symbol}."
        )

    def typed_node(self, inferred_type, source_node):
        """Make a small helper node for existing type-checking methods."""
        return {
            "symbol": "TYPE",
            "type": inferred_type,
            "line": self.get_line(source_node) or 0,
        }

    def check_assignment(self, variable_node, value_node):
        """Rule 2: An assigned value must match the variable's declared type."""
        # tested with both matching and mismatching variable/value types
        variable_type = self.get_type(variable_node)
        value_type = self.get_type(value_node)
        if variable_type != value_type:
            raise TypeCheckError(
                self.get_line(value_node) or 0,
                f"Cannot assign {value_type} to a variable of type {variable_type}."
            )
        return True

    def check_arithmetic(self, left_node, operator, right_node):
        """Rules 3 and 4: Numeric arithmetic and text concatenation."""
        left_type = self.get_type(left_node)
        right_type = self.get_type(right_node)

        if operator not in {"+", "-", "*", "/"}:
            raise TypeCheckError(
                self.get_line(left_node) or 0,
                f"Unknown arithmetic operator '{operator}'."
            )

        # two numbers produce a number for +, -, *, and /
        if left_type == "number" and right_type == "number":
            return "number"

        # the + operator can concatenate text with another value
        if operator == "+" and (left_type == "text" or right_type == "text"):
            return "text"

        # all other combinations are invalid (for example, text - number)
        raise TypeCheckError(
            self.get_line(left_node) or 0,
            f"Operator '{operator}' cannot be used with {left_type} and {right_type}."
        )

    def check_aggregate(self, function_name, column_node):
        """Rule 5: mean, sum, min, and max require numeric table columns."""
        if function_name.lower() not in {"mean", "sum", "min", "max"}:
            raise TypeCheckError(
                self.get_line(column_node) or 0,
                f"Unknown aggregate function '{function_name}'."
            )

        column_type = self.get_type(column_node)
        binding = column_node.get("binding", {})
        if binding.get("kind") != "column":
            raise TypeCheckError(
                self.get_line(column_node) or 0,
                f"{function_name} needs a table column, not a variable."
            )
        if column_type != "number":
            raise TypeCheckError(
                self.get_line(column_node) or 0,
                f"{function_name} needs a number column, "
                f"but {column_node.get('label', 'column')} is {column_type}."
            )
        return "number"

    def check_count(self, table_node):
        """Rule 6: count(table) returns a number."""
        table_type = self.get_type(table_node)
        if table_type != "table":
            raise TypeCheckError(
                self.get_line(table_node) or 0,
                f"count needs a table, but got {table_type}."
            )
        return "number"

    def check_comparison(self, left_node, operator, right_node):
        """Rule 7: Compare numbers freely; text only with == and !=."""
        left_type = self.get_type(left_node)
        right_type = self.get_type(right_node)
        if operator not in {"==", "!=", "<", "<=", ">", ">="}:
            raise TypeCheckError(
                self.get_line(left_node) or 0,
                f"Unknown comparison operator '{operator}'."
            )
        if left_type == "number" and right_type == "number":
            return True
        if left_type == "text" and right_type == "text" and operator in {"==", "!="}:
            return True
        raise TypeCheckError(
            self.get_line(left_node) or 0,
            f"Cannot compare {left_type} and {right_type} using '{operator}'."
        )

    def check_plot(self, y_column_node, x_column_node):
        """Rule 8: Plot Y must be numeric; X may be numeric or text."""
        y_type = self.get_type(y_column_node)
        x_type = self.get_type(x_column_node)

        # both axes must reference declared table columns
        for column_node in (y_column_node, x_column_node):
            if column_node.get("binding", {}).get("kind") != "column":
                raise TypeCheckError(
                    self.get_line(column_node) or 0,
                    f"Plot axis '{column_node.get('label', '?')}' must be a table column."
                )

        if y_type != "number":
            raise TypeCheckError(
                self.get_line(y_column_node) or 0,
                f"Plot Y-axis needs a number column, "
                f"but {y_column_node.get('label', 'column')} is {y_type}."
            )
        if x_type not in {"number", "text"}:
            raise TypeCheckError(
                self.get_line(x_column_node) or 0,
                f"Plot X-axis needs a valid column type, but got {x_type}."
            )
        return True

    def check(self, tree):
        """Check types in a complete Sift parse tree after scope checking."""
        self.errors = []
        if not isinstance(tree, dict) or tree.get("label") != "program":
            raise ValueError("Pass the program dictionary from parse(tokens)['tree'].")
        try:
            self.check_statements(tree["children"][2])
        except TypeCheckError as error:
            self.errors.append(str(error))
            return {"success": False, "error": str(error)}
        return {"success": True, "error": None}

    def check_statements(self, node):
        """Visit left-recursive Sift statements in their original order."""
        pending = []
        while len(node["children"]) == 2:
            node, stmt = node["children"]
            pending.append(stmt)
        for stmt in reversed(pending):
            self.check_statement(stmt["children"])

    def check_condition(self, node):
        """Validate a condition of the form expr RELOP expr."""
        parts = node["children"]
        left_type = self.check_expression(parts[0])
        operator = parts[1]["label"]
        right_type = self.check_expression(parts[2])
        return self.check_comparison(
            self.typed_node(left_type, parts[0]),
            operator,
            self.typed_node(right_type, parts[2]),
        )

    def check_statement(self, parts):
        """Validate types used in each supported Sift statement."""
        op = parts[0]["symbol"]

        if op == "LET":
            variable_node, expression_node = parts[1], parts[3]
            expression_type = self.check_expression(expression_node)
            declared_type = self.get_type(variable_node)
            if expression_type != declared_type:
                raise TypeCheckError(
                    self.get_line(variable_node) or 0,
                    f"Cannot assign {expression_type} to variable "
                    f"'{variable_node['label']}' of type {declared_type}."
                )
            return

        if op == "ID":
            # reassignment: the variable must preserve its declared type
            variable_node, expression_node = parts[0], parts[2]
            expression_type = self.check_expression(expression_node)
            variable_type = self.get_type(variable_node)
            if expression_type != variable_type:
                raise TypeCheckError(
                    self.get_line(variable_node) or 0,
                    f"Cannot assign {expression_type} to variable "
                    f"'{variable_node['label']}' of type {variable_type}."
                )
            return

        if op == "SHOW":
            self.check_expression(parts[1])
            return

        if op == "IF":
            # check the comparison and BOTH branches, even if only one executes
            self.check_condition(parts[1])
            self.check_statements(parts[3])
            if len(parts) == 7:  # IF ... OTHERWISE ... DONE
                self.check_statements(parts[5])
            return

        if op == "KEEP":
            # the scope checker has already resolved the table/column bindings
            self.check_condition(parts[3])
            return

        if op == "PLOT":
            self.check_plot(parts[3], parts[5])
            return

        if op in {"LOAD", "SORT"}:
            # no extra type rules; declarations and names are checked by scopeChecker
            return

        # do not silently accept statement types the checker does not recognize
        raise TypeCheckError(
            self.get_line(parts[0]) or 0,
            f"Unsupported statement: {op}."
        )

    
    def check_expression(self, node):
        """Recursively determine and validate expression types."""

        parts = node.get("children", [])

        # A terminal node: number, text, or identifier
        if not parts:
            return self.get_type(node)

        # A wrapper containing one child
        if len(parts) == 1:
            return self.check_expression(parts[0])

        # Parenthesized expression: (expr)
        if parts[0].get("symbol") == "(":
            return self.check_expression(parts[1])

        # Arithmetic expression: left operator right
        if len(parts) == 3:
            left_type = self.check_expression(parts[0])
            right_type = self.check_expression(parts[2])

            left_node = {
                "symbol": "TYPE",
                "line": self.get_line(parts[0]) or 0,
                "type": left_type
            }

            right_node = {
                "symbol": "TYPE",
                "line": self.get_line(parts[2]) or 0,
                "type": right_type
            }

            operator = parts[1]["label"]

            return self.check_arithmetic(
                left_node,
                operator,
                right_node
            )

        # Get the built-in function name
        function_name = parts[0].get("label", "").lower()

        # Rule 6: count(table)
        # count() must receive exactly one table argument
        if function_name == "count":

            if len(parts) != 4:
                raise TypeCheckError(
                    self.get_line(node) or 0,
                    "count() requires a table argument."
                )

            return self.check_count(parts[2])

        # Rule 5: Aggregate functions
        # mean, sum, min, and max require a numeric table column
        if function_name in {"mean", "sum", "min", "max"}:

            # Expected structure: function(table.column)
            if len(parts) != 6:
                raise TypeCheckError(
                    self.get_line(node) or 0,
                    f"{function_name}() requires a numeric table "
                    "column in the form table.column."
                )

            column_node = parts[4]

            return self.check_aggregate(
                function_name,
                column_node
            )

        # Reject unsupported or unknown function calls
        raise TypeCheckError(
            self.get_line(node) or 0,
            f"Unknown or unsupported function '{function_name}'."
        )

      
      
        raise TypeCheckError(
            self.get_line(node) or 0,
            "Unsupported expression structure."
        )
