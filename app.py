"""Streamlit front end for the Sift Phase 3 compiler."""

from io import BytesIO
from pathlib import Path
import traceback

import pandas as pd
import streamlit as st

from scanner import scan
from parser import parse, format_tree
from ScopeChecker import ScopeChecker
from type_checker import TypeChecker
from code_generator import generate


BASE_DIR = Path(__file__).resolve().parent
TESTS_DIR = BASE_DIR / "tests"


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(page_title="Sift Compiler — Phase 3", layout="wide")
st.title("Sift Compiler")
st.caption("A Simple Language for Data Scientists — Phase 3")


# Official sample program from the project description.
DEFAULT_PROGRAM = """analysis Grades
load students from "students.csv" with (name text, score number, hours number)
let total = count(students)
keep students where score >= 60
let passed = count(students)
let avg = mean(students.score)
show "Passed: " + passed + " of " + total
show "Average score of passing students: " + avg
if avg > 80 then
    show "Great class!"
otherwise
    show "Room to improve."
done
sort students by score desc
show students
plot bar students score by name
end"""


# --------------------------------------------------
# Session state
# --------------------------------------------------

if "editor_code" not in st.session_state:
    st.session_state.editor_code = DEFAULT_PROGRAM

if "pipeline_result" not in st.session_state:
    st.session_state.pipeline_result = None


# --------------------------------------------------
# Output capture used by generated show/plot helpers
# --------------------------------------------------

class _OutputProxy:
    """Collect generated SHOW output and charts for display in Streamlit."""

    def __init__(self, output):
        self.output = output

    def write(self, value):
        self.output.append(value)

    def pyplot(self, figure):
        self.output.append(figure)


# --------------------------------------------------
# CSV upload and sample-program selection
# --------------------------------------------------

with st.sidebar:
    st.header("Input files")

    uploaded_files = st.file_uploader(
        "Upload CSV file(s) used by LOAD statements",
        type=["csv"],
        accept_multiple_files=True,
        help="The uploaded filename must match the filename in your Sift LOAD statement.",
    )

    st.caption(
        "CSV files already inside the project folder can also be loaded by filename."
    )

    sample_programs = (
        sorted(TESTS_DIR.glob("*.sift")) if TESTS_DIR.exists() else []
    )

    if sample_programs:
        selected_sample = st.selectbox(
            "Load test program",
            ["(keep current code)"] + [p.name for p in sample_programs],
        )

        if selected_sample != "(keep current code)":
            if st.button("Load selected test"):
                st.session_state.editor_code = (
                    TESTS_DIR / selected_sample
                ).read_text(encoding="utf-8")
                st.session_state.pipeline_result = None
                st.rerun()


# --------------------------------------------------
# Code editor
# --------------------------------------------------

left, right = st.columns([1, 1.25], gap="large")

with left:
    st.subheader("Sift Code Editor")

    source = st.text_area(
        "Sift source code",
        key="editor_code",
        height=430,
        label_visibility="collapsed",
    )

    run_clicked = st.button(
        "Run",
        type="primary",
        width="stretch",
    )


# --------------------------------------------------
# Compiler pipeline
# --------------------------------------------------

if run_clicked:
    result = {
        "source": source,
        "tokens": [],
        "symbols": {},
        "lexical_errors": [],
        "parse": None,
        "scope": None,
        "types": None,
        "generated_code": None,
        "execution_error": None,
        "execution_complete": False,
        "output": [],
        "traceback": None,
    }

    try:
        # 1. Lexical analysis
        tokens, symbols, lexical_errors = scan(source)
        result.update(
            tokens=tokens,
            symbols=symbols,
            lexical_errors=lexical_errors,
        )

        # Continue only if lexical analysis succeeds.
        if not lexical_errors:
            # 2. Syntax analysis
            parse_result = parse(tokens)
            result["parse"] = parse_result

            if parse_result.get("success"):
                tree = parse_result["tree"]

                # 3. Scope and symbol-table analysis
                scope_result = ScopeChecker().check(tree)
                result["scope"] = scope_result

                if scope_result.get("success"):
                    # 4. Type checking
                    type_result = TypeChecker().check(tree)
                    result["types"] = type_result

                    if type_result.get("success"):
                        # 5. Python code generation
                        generated_code = generate(tree)

                        # Check that generated Python is syntactically valid.
                        compile(generated_code, "<sift-generated>", "exec")
                        result["generated_code"] = generated_code

                        # 6. Execute generated Python.
                        # Uploaded files take priority over local CSV files.
                        csv_files = {}

                        for uploaded_file in uploaded_files or []:
                            csv_files[uploaded_file.name] = BytesIO(
                                uploaded_file.getvalue()
                            )

                        for csv_path in BASE_DIR.glob("*.csv"):
                            csv_files.setdefault(csv_path.name, str(csv_path))

                        captured_output = []
                        execution_namespace = {
                            "csv_files": csv_files,
                            "st": _OutputProxy(captured_output),
                        }

                        exec(
                            compile(
                                generated_code,
                                "<sift-generated>",
                                "exec",
                            ),
                            execution_namespace,
                        )

                        result["output"] = captured_output
                        result["execution_complete"] = True

    except Exception as exc:
        result["execution_error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()

    st.session_state.pipeline_result = result


# --------------------------------------------------
# Compiler results
# --------------------------------------------------

with right:
    st.subheader("Compiler Results")

    saved = st.session_state.pipeline_result

    if saved is None or saved.get("source") != source:
        st.info("Write a Sift program and click Run to analyze it.")
    else:
        # Pipeline status
        stages = [
            ("Lexical analysis", not bool(saved["lexical_errors"])),
            (
                "Syntax analysis",
                bool(saved["parse"] and saved["parse"].get("success")),
            ),
            (
                "Scope analysis",
                bool(saved["scope"] and saved["scope"].get("success")),
            ),
            (
                "Type checking",
                bool(saved["types"] and saved["types"].get("success")),
            ),
            ("Code generation", saved["generated_code"] is not None),
            ("Program execution", saved["execution_complete"]),
        ]

        for stage_name, passed in stages:
            if passed:
                st.success(f"{stage_name}: successful")
            else:
                st.error(f"{stage_name}: stopped or failed")
                break

        (
            tokens_tab,
            parse_tab,
            semantic_tab,
            generated_tab,
            output_tab,
            problems_tab,
        ) = st.tabs(
            [
                "Tokens",
                "Parse",
                "Semantic Analysis",
                "Generated Python",
                "Program Output",
                "Problems",
            ]
        )

        # Tokens
        with tokens_tab:
            st.subheader("Tokens")
            st.write(f"Total tokens: {len(saved['tokens'])}")

            if saved["tokens"]:
                st.dataframe(
                    saved["tokens"],
                    hide_index=True,
                    width="stretch",
                )

            st.subheader("Scanner Symbol Table")
            symbol_rows = [
                {"Identifier": name, "First line": line}
                for name, line in saved["symbols"].items()
            ]

            if symbol_rows:
                st.dataframe(
                    symbol_rows,
                    hide_index=True,
                    width="stretch",
                )
            else:
                st.info("No identifiers were found.")

        # Parse trace and tree
        with parse_tab:
            parse_result = saved["parse"]

            if parse_result is None:
                st.info("Parsing was skipped because lexical analysis failed.")
            elif parse_result.get("success"):
                st.success("Parsing successful!")

                st.subheader("Parse Trace")
                st.dataframe(
                    parse_result.get("trace", []),
                    hide_index=True,
                    width="stretch",
                )

                st.subheader("Parse Tree")
                st.code(
                    format_tree(parse_result["tree"]),
                    language="text",
                )
            else:
                st.error(parse_result.get("error", "Parsing failed."))

                trace = parse_result.get("trace", [])
                if trace:
                    st.subheader("Parse Trace")
                    st.dataframe(
                        trace,
                        hide_index=True,
                        width="stretch",
                    )

        # Semantic analysis
        with semantic_tab:
            scope_result = saved["scope"]
            type_result = saved["types"]

            st.subheader("Scope Analysis")

            if scope_result is None:
                st.info("Scope analysis was not reached.")
            elif scope_result.get("success"):
                st.success("Scope analysis successful!")

                symbol_table = scope_result.get("table")
                entries = getattr(symbol_table, "entries", [])

                if entries:
                    st.subheader("Resolved Symbol Table")
                    st.dataframe(
                        entries,
                        hide_index=True,
                        width="stretch",
                    )
                else:
                    st.info("No symbol table entries.")
            else:
                st.error(scope_result.get("error", "Scope analysis failed."))

            st.subheader("Type Checking")

            if type_result is None:
                st.info("Type checking was not reached.")
            elif type_result.get("success"):
                st.success("Type checking successful!")
            else:
                st.error(type_result.get("error", "Type checking failed."))

        # Generated Python
        with generated_tab:
            if saved["generated_code"] is not None:
                st.success("Python code generated successfully!")
                st.code(saved["generated_code"], language="python")
            else:
                st.info(
                    "Generated Python appears here after successful "
                    "lexical, syntax, scope, and type checks."
                )

        # Program output
        with output_tab:
            if saved["execution_complete"]:
                st.success("Program executed successfully!")

                if not saved["output"]:
                    st.info(
                        "The program executed without producing displayed output."
                    )

                for item in saved["output"]:
                    if isinstance(item, pd.DataFrame):
                        st.dataframe(
                            item,
                            hide_index=True,
                            width="stretch",
                        )
                    elif hasattr(item, "savefig"):
                        st.pyplot(item, width="stretch")
                    else:
                        st.write(item)

            elif saved["execution_error"]:
                st.error(
                    "Program execution failed: "
                    + saved["execution_error"]
                )
            else:
                st.info(
                    "Program execution starts after successful code generation."
                )

        # Problems
        with problems_tab:
            has_problem = False

            for error in saved["lexical_errors"]:
                has_problem = True
                st.error(
                    f"Line {error.get('line', '?')}: "
                    f"{error.get('message', 'Lexical error')}"
                )

            parse_result = saved["parse"]
            if parse_result is not None and not parse_result.get("success"):
                has_problem = True
                st.error(
                    parse_result.get("error", "Syntax analysis failed.")
                )

            scope_result = saved["scope"]
            if scope_result is not None and not scope_result.get("success"):
                has_problem = True
                st.error(
                    scope_result.get("error", "Scope analysis failed.")
                )

            type_result = saved["types"]
            if type_result is not None and not type_result.get("success"):
                has_problem = True
                st.error(
                    type_result.get("error", "Type checking failed.")
                )

            if saved["execution_error"]:
                has_problem = True
                st.error(saved["execution_error"])

            if not has_problem:
                if saved["execution_complete"]:
                    st.success("No errors found. Program executed successfully.")
                else:
                    st.info("No problems were reported by the stages completed.")