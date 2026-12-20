# Sift Compiler

**A Simple Programming Language for Data Scientists**

Sift is a small, domain-specific programming language designed to simplify basic data analysis operations. This project implements a compiler for Sift using Python, with a Streamlit interface for writing, analyzing, and executing Sift programs.

The project was developed in three phases, covering lexical analysis, syntax analysis, semantic analysis, Python code generation, and program execution.

## Features

- **Lexical Analysis:** Tokenizes Sift source code, constructs a scanner symbol table, and detects lexical errors.
- **Syntax Analysis:** Uses a table-driven SLR(1) parser to validate program structure, generate a parsing trace, and construct a parse tree.
- **Scope Analysis:** Detects duplicate declarations and variables used outside their declared scopes.
- **Type Checking:** Validates type compatibility in declarations, assignments, expressions, and supported data operations.
- **Code Generation:** Translates valid Sift programs into executable Python code.
- **Program Execution:** Executes generated Python code and displays results.
- **CSV Support:** Loads CSV datasets and checks whether required columns exist.
- **Data Analysis:** Supports operations such as filtering, sorting, aggregation, and plotting.
- **Streamlit GUI:** Provides a code editor, compiler results, generated Python code, visualizations, and error messages.

## Compiler Architecture

```text
Sift Source Code
       |
       v
Lexical Analyzer (Scanner)
       |
       v
Syntax Analyzer (SLR Parser)
       |
       v
Scope Checker
       |
       v
Type Checker
       |
       v
Python Code Generator
       |
       v
Python Execution
       |
       v
Output / Error Messages
```

The compiler stops when an error is detected, preventing invalid programs from proceeding to later stages.

## Project Phases

### Phase 1 — Lexical Analysis

Implemented a scanner that identifies keywords, identifiers, literals, operators, and delimiters.

The scanner produces a token list, symbol table, and lexical error messages with line numbers.

### Phase 2 — Syntax Analysis

Implemented a table-driven SLR(1) parser using a parsing table with 83 states and 35 grammar productions.

The parser performs shift, reduce, accept, and error actions, and produces a parsing trace and parse tree.

### Phase 3 — Semantic Analysis and Code Generation

Integrated scope checking, type checking, Python code generation, and program execution.

The Streamlit application provides a unified interface for testing programs and viewing compiler results.

## Technologies Used

- Python
- Streamlit
- Pandas
- Matplotlib
- SLR(1) Parsing

## Installation

Clone the repository:

```bash
git clone https://github.com/saralsily/Sift-Compiler.git
cd Sift-Compiler
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Launch the Streamlit application:

```bash
streamlit run app.py
```

## Example Sift Program

```text
analysis Grades
load students from "students.csv" with (name text, age number, grade number, major text)
show students
end
```

This example loads student records from a CSV file and displays them as a table.

The CSV file must contain the columns declared in the `LOAD` statement.

## Testing

The project includes valid and invalid Sift programs to test different compiler stages.

To run the automated tests:

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

The tests cover successful compilation and CSV execution, Python syntax validation, text concatenation, scope errors, and type errors.

Additional sample programs are available in the `tests/` directory.

## Project Structure

```text
Sift-Compiler/
├── app.py
├── scanner.py
├── parser.py
├── grammar.py
├── ScopeChecker.py
├── SymbolTable.py
├── Tscopes.py
├── type_checker.py
├── type_checker_tests.py
├── code_generator.py
├── Sift_SLR_Table .csv
├── requirements.txt
├── students.csv
├── sales.csv
├── products.csv
└── tests/
    ├── test_phase3_pipeline.py
    ├── valid_basic.sift
    ├── valid_data.sift
    ├── valid_if.sift
    ├── invalid_duplicate.sift
    ├── invalid_scope.sift
    └── invalid_type.sift
```

## Error Handling

The compiler reports errors at the relevant compilation stage, including:

- Lexical errors, such as invalid symbols or malformed literals.
- Syntax errors, such as invalid statement structures.
- Scope errors, such as undeclared or duplicate variables.
- Type errors, such as assigning text to a numeric variable.
- Execution errors, such as missing CSV columns.

Errors can be inspected through the **Problems** tab in the Streamlit interface.

## Academic Project

Developed as a group project for the **Compilers** course, Computer Science Department, Imam Mohammad Ibn Saud Islamic University.

The project demonstrates the design and implementation of a compiler pipeline, from source-code analysis to executable Python generation.
