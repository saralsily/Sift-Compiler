class ScopeError(Exception):

    def __init__(self, line, message):

        self.line = line

        super().__init__(f"Line {line}: {message}")


class SymbolTable:

    def __init__(self):

        self.scopes = [{}]

        self.scope_names = ["global"]

        self.columns = {}

        self.entries = []

        self.block_id = 0


    # Enter a new block scope

    def enter_scope(self, branch):

        self.block_id += 1

        self.scopes.append({})

        self.scope_names.append(
            f"{branch}#{self.block_id}"
        )


    # Exit the current block scope

    def exit_scope(self):

        if len(self.scopes) == 1:

            raise ValueError("Cannot leave global scope")

        self.scopes.pop()

        self.scope_names.pop()


    # Add a new symbol and check duplicate declarations

    def _declare(self, names, name, kind, data_type, scope, line):

        if name in names:

            previous = names[name]["line"]

            raise ScopeError(
                line,
                f"{name} was already declared in {scope} on line {previous}."
            )

        entry = {
            "name": name,
            "kind": kind,
            "type": data_type,
            "scope": scope,
            "line": line
        }

        names[name] = entry

        self.entries.append(entry)

        return entry


    # Declare a variable

    def declare_variable(self, name, data_type, line):

        return self._declare(
            self.scopes[-1],
            name,
            "variable",
            data_type,
            self.scope_names[-1],
            line
        )


    # Declare a table in the global scope

    def declare_table(self, name, line):

        entry = self._declare(
            self.scopes[0],
            name,
            "table",
            "table",
            "global",
            line
        )

        self.columns[name] = {}

        return entry


    # Declare a column inside a table

    def declare_column(self, table, name, data_type, line):

        if table not in self.columns:

            raise ScopeError(
                line,
                f"Table {table} has not been loaded."
            )

        return self._declare(
            self.columns[table],
            name,
            "column",
            data_type,
            f"table {table}",
            line
        )


    # Search for a variable or table

    def lookup(self, name, line, kind=None):

        for scope in reversed(self.scopes):

            if name in scope:

                entry = scope[name]

                if kind and entry["kind"] != kind:

                    raise ScopeError(
                        line,
                        f"{name} is not a {kind}."
                    )

                return entry

        if kind == "table":

            raise ScopeError(
                line,
                f"Table {name} has not been loaded."
            )

        raise ScopeError(
            line,
            f"{name} is not declared in this scope."
        )


    # Search for a column inside a specific table

    def lookup_column(self, table, name, line):

        self.lookup(table, line, "table")

        if name not in self.columns[table]:

            raise ScopeError(
                line,
                f"Table {table} has no column called {name}."
            )

        return self.columns[table][name]


    # Search columns first then variables

    def lookup_keep(self, table, name, line):

        self.lookup(table, line, "table")

        if name in self.columns[table]:

            return self.columns[table][name]

        return self.lookup(name, line, "variable")