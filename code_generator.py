
import ast
import re


class CodeGenerationError(Exception):
    pass


class CodeGenerator:

    def __init__(self):
        self.lines = []
        self.variable_names = {}
        self.variable_counter = 0

    def emit(self, code, indent=0):
        self.lines.append("    " * indent + code)

    # --------------------------------
    # Main generation method
    # --------------------------------

    def generate(self, tree):
        self.lines = []
        self.variable_names = {}
        self.variable_counter = 0

        if not isinstance(tree, dict) or tree.get("label") != "program":
            raise CodeGenerationError("Invalid Sift program syntax tree.")

        self.emit("import pandas as pd")
        self.emit("import matplotlib.pyplot as plt")
        self.emit("")

        # CSV loading with column validation
        self.emit("def _load_csv(filename, columns):")
        self.emit("    from pathlib import Path")
        self.emit("    uploaded = globals().get('csv_files', {})")
        self.emit("    csv_path = None")
        self.emit("    if filename in uploaded:")
        self.emit("        csv_path = uploaded[filename]")
        self.emit("    else:")
        self.emit("        basename = Path(filename).name")
        self.emit("        for key, value in uploaded.items():")
        self.emit("            if Path(key).name == basename:")
        self.emit("                csv_path = value")
        self.emit("                break")
        self.emit("    if csv_path is None:")
        self.emit("        raise FileNotFoundError(")
        self.emit("            f'CSV file not uploaded: {filename}'")
        self.emit("        )")
        self.emit("    df = pd.read_csv(csv_path)")
        self.emit("    missing = [column for column in columns if column not in df.columns]")
        self.emit("    if missing:")
        self.emit("        raise ValueError(")
        self.emit("            f\"CSV file {filename!r} is missing required column(s): {', '.join(missing)}\"")
        self.emit("        )")
        self.emit("    return df[columns]")
        self.emit("")

        # Display helper
        self.emit("def _show(value):")
        self.emit("    if isinstance(value, pd.DataFrame):")
        self.emit("        display_value = value.head(10)")
        self.emit("    else:")
        self.emit("        display_value = value")
        self.emit("    if 'st' in globals():")
        self.emit("        st.write(display_value)")
        self.emit("    else:")
        self.emit("        print(display_value)")
        self.emit("")

        # Plot helper
        self.emit("def _plot(data, kind, y_column, x_column):")
        self.emit("    fig, ax = plt.subplots()")
        self.emit("    data.plot(kind=kind, x=x_column, y=y_column, ax=ax)")
        self.emit("    fig.tight_layout()")
        self.emit("    if 'st' in globals():")
        self.emit("        st.pyplot(fig)")
        self.emit("    else:")
        self.emit("        plt.show()")
        self.emit("    plt.close(fig)")
        self.emit("")

        program_parts = tree.get("children", [])

        if len(program_parts) < 3:
            raise CodeGenerationError("Incomplete program node.")

        self.generate_statements(program_parts[2], 0)

        return "\n".join(self.lines) + "\n"

    # --------------------------------
    # Tree helpers
    # --------------------------------

    def children(self, node):
        return node.get("children", []) if isinstance(node, dict) else []

    def label(self, node):
        return node.get("label", "") if isinstance(node, dict) else ""

    def symbol(self, node):
        return node.get("symbol", "") if isinstance(node, dict) else ""

    def binding(self, node):
        return node.get("binding") if isinstance(node, dict) else None

    def binding_kind(self, node):
        binding = self.binding(node)

        if isinstance(binding, dict):
            return binding.get("kind")

        if binding is not None:
            return getattr(binding, "kind", None)

        return None

    def binding_type(self, node):
        binding = self.binding(node)

        if isinstance(binding, dict):
            return binding.get("type")

        if binding is not None:
            return getattr(binding, "type", None)

        return None

    def is_epsilon(self, node):
        return self.label(node) == "ε"

    # --------------------------------
    # Variable binding and naming
    # --------------------------------

    def variable_name(self, node):
        binding = self.binding(node)

        if binding is None or self.binding_kind(node) != "variable":
            return self.label(node)

        key = id(binding)

        if key not in self.variable_names:
            scope = binding.get("scope", "global")
            name = binding.get("name", self.label(node))
            line = binding.get("line", 0)

            safe_scope = re.sub(r"[^a-zA-Z0-9_]", "_", scope)

            self.variable_counter += 1

            generated_name = (
                f"_sift_{safe_scope}_{name}_{line}_"
                f"{self.variable_counter}"
            )

            self.variable_names[key] = generated_name

        return self.variable_names[key]

    # --------------------------------
    # Statement traversal
    # --------------------------------

    def generate_statements(self, node, indent):
        if self.label(node) != "stmts":
            raise CodeGenerationError("Expected a statements node.")

        parts = self.children(node)

        if len(parts) == 1 and self.is_epsilon(parts[0]):
            return

        if len(parts) == 2 and self.label(parts[0]) == "stmts":
            self.generate_statements(parts[0], indent)
            self.generate_statement(parts[1], indent)
            return

        raise CodeGenerationError("Unexpected statements node.")

    def generate_statement(self, node, indent):
        if self.label(node) != "stmt":
            raise CodeGenerationError("Expected a statement node.")

        parts = self.children(node)

        if not parts:
            return

        keyword = self.label(parts[0]).lower()

        if keyword == "load":
            self.generate_load(parts, indent)

        elif keyword == "let":
            self.generate_let(parts, indent)

        elif self.symbol(parts[0]) == "ID":
            self.generate_assignment(parts, indent)

        elif keyword == "keep":
            self.generate_keep(parts, indent)

        elif keyword == "sort":
            self.generate_sort(parts, indent)

        elif keyword == "show":
            self.generate_show(parts, indent)

        elif keyword == "plot":
            self.generate_plot(parts, indent)

        elif keyword == "if":
            self.generate_if(parts, indent)

        else:
            raise CodeGenerationError(
                f"Unsupported statement: {self.label(parts[0])}"
            )

    # --------------------------------
    # String literals
    # --------------------------------

    def string_literal(self, node):
        value = self.label(node)

        try:
            result = ast.literal_eval(value)
        except (ValueError, SyntaxError):
            raise CodeGenerationError(
                f"Invalid text literal: {value}"
            )

        if not isinstance(result, str):
            raise CodeGenerationError("Expected a text literal.")

        return result

    # --------------------------------
    # CSV column extraction
    # --------------------------------

    def get_declared_columns(self, node):
        parts = self.children(node)

        if not parts:
            raise CodeGenerationError(
                "No columns declared in LOAD statement."
            )

        columns = []

        if len(parts) == 3:
            columns.extend(self.get_declared_columns(parts[0]))

        column_parts = self.children(parts[-1])

        if not column_parts:
            raise CodeGenerationError("Invalid column declaration.")

        columns.append(self.label(column_parts[0]))

        return columns

    # --------------------------------
    # Individual statements
    # --------------------------------

    def generate_load(self, parts, indent):
        table_name = self.label(parts[1])
        filename = self.string_literal(parts[3])

        columns = self.get_declared_columns(parts[6])

        self.emit(
            f"{table_name} = _load_csv({filename!r}, {columns!r})",
            indent
        )

    def generate_let(self, parts, indent):
        variable = self.variable_name(parts[1])
        expression = self.expression(parts[3])

        self.emit(f"{variable} = {expression}", indent)

    def generate_assignment(self, parts, indent):
        variable = self.variable_name(parts[0])
        expression = self.expression(parts[2])

        self.emit(f"{variable} = {expression}", indent)

    def generate_keep(self, parts, indent):
        table = self.label(parts[1])
        condition = self.expression(parts[3], table)

        self.emit(
            f"{table} = {table}[{condition}].copy()",
            indent
        )

    def generate_sort(self, parts, indent):
        table = self.label(parts[1])
        column = self.label(parts[3])

        order_node = parts[4]
        order_parts = self.children(order_node)

        order = self.label(order_parts[0]).lower()
        ascending = "True" if order == "asc" else "False"

        self.emit(
            f"{table} = {table}.sort_values("
            f"by={column!r}, ascending={ascending})",
            indent
        )

    def generate_show(self, parts, indent):
        expression = self.expression(parts[1])
        self.emit(f"_show({expression})", indent)

    def generate_plot(self, parts, indent):
        kind_parts = self.children(parts[1])

        if not kind_parts:
            raise CodeGenerationError("Missing plot type.")

        kind = self.label(kind_parts[0]).lower()

        table = self.label(parts[2])
        y_column = self.label(parts[3])
        x_column = self.label(parts[5])

        self.emit(
            f"_plot({table}, {kind!r}, "
            f"{y_column!r}, {x_column!r})",
            indent
        )

    def generate_if(self, parts, indent):
        condition = self.expression(parts[1])
        then_statements = parts[3]

        self.emit(f"if {condition}:", indent)

        if self.is_empty_statements(then_statements):
            self.emit("pass", indent + 1)
        else:
            self.generate_statements(then_statements, indent + 1)

        if len(parts) == 7:
            else_statements = parts[5]

            self.emit("else:", indent)

            if self.is_empty_statements(else_statements):
                self.emit("pass", indent + 1)
            else:
                self.generate_statements(else_statements, indent + 1)

    def is_empty_statements(self, node):
        parts = self.children(node)

        return (
            len(parts) == 1
            and self.is_epsilon(parts[0])
        )

    # --------------------------------
    # Expressions and conditions
    # --------------------------------

    def expression(self, node, table_context=None):
        node_label = self.label(node)
        parts = self.children(node)

        if node_label == "cond":
            if len(parts) != 3:
                raise CodeGenerationError("Invalid condition.")

            left = self.expression(parts[0], table_context)
            operator = self.label(parts[1])
            right = self.expression(parts[2], table_context)

            if operator not in ("==", "!=", "<", ">", "<=", ">="):
                raise CodeGenerationError(
                    f"Unsupported comparison: {operator}"
                )

            return f"({left} {operator} {right})"

        if node_label in ("expr", "term"):
            if len(parts) == 1:
                return self.expression(parts[0], table_context)

            if len(parts) == 3:
                left = self.expression(parts[0], table_context)
                operator = self.label(parts[1])
                right = self.expression(parts[2], table_context)

                if operator not in ("+", "-", "*", "/"):
                    raise CodeGenerationError(
                        f"Unsupported arithmetic operator: {operator}"
                    )

                if operator == "+":
                    if (
                        self.is_text_expression(parts[0])
                        or self.is_text_expression(parts[2])
                    ):
                        return f"(str({left}) + str({right}))"

                return f"({left} {operator} {right})"

        if node_label == "factor":
            return self.generate_factor(parts, table_context)

        if self.symbol(node) in ("NUMLIT", "STRLIT", "ID"):
            return self.generate_terminal(node, table_context)

        raise CodeGenerationError(
            f"Cannot generate expression from node: {node_label}"
        )

    def generate_factor(self, parts, table_context):
        if len(parts) == 1:
            return self.generate_terminal(parts[0], table_context)

        if len(parts) == 3 and self.label(parts[0]) == "(":
            return f"({self.expression(parts[1], table_context)})"

        # Aggregate functions: mean, sum, min, max
        if len(parts) == 6:
            function = self.label(parts[0]).lower()
            table = self.label(parts[2])
            column = self.label(parts[4])

            if function not in ("mean", "sum", "min", "max"):
                raise CodeGenerationError(
                    f"Unsupported aggregate function: {function}"
                )

            return f"{table}[{column!r}].{function}()"

        # count(table)
        if len(parts) == 4:
            function = self.label(parts[0]).lower()
            table = self.label(parts[2])

            if function != "count":
                raise CodeGenerationError(
                    f"Unsupported function: {function}"
                )

            return f"len({table})"

        raise CodeGenerationError("Invalid factor expression.")

    def generate_terminal(self, node, table_context=None):
        symbol = self.symbol(node)
        value = self.label(node)

        if symbol == "NUMLIT":
            return value

        if symbol == "STRLIT":
            return repr(self.string_literal(node))

        if symbol == "ID":
            if self.binding_kind(node) == "column":
                if table_context is None:
                    raise CodeGenerationError(
                        f"Column '{value}' has no table context."
                    )

                return f"{table_context}[{value!r}]"

            if self.binding_kind(node) == "variable":
                return self.variable_name(node)

            return value

        raise CodeGenerationError(
            f"Unsupported expression token: {value}"
        )

    
    def is_text_expression(self, node):
        if self.symbol(node) == "STRLIT":
            return True

        if self.symbol(node) == "ID":
            return self.binding_type(node) == "text"

        if self.label(node) in ("factor", "expr", "term"):
            parts = self.children(node)

            if len(parts) == 1:
                return self.is_text_expression(parts[0])

            if len(parts) == 3:
                if self.label(parts[0]) == "(":
                    return self.is_text_expression(parts[1])

                if self.label(parts[1]) == "+":
                    return (
                        self.is_text_expression(parts[0])
                        or self.is_text_expression(parts[2])
                    )

        return False



def generate(tree):
    """
    Generate executable Python code from a successfully
    parsed and semantically checked Sift syntax tree.
    """
    return CodeGenerator().generate(tree)
