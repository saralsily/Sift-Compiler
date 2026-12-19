"""Streamlit front end for the complete Sift Phase 3 compiler pipeline."""
from io import BytesIO
from pathlib import Path
import traceback

import streamlit as st
import pandas as pd

from scanner import scan
from parser import parse, format_tree
from ScopeChecker import ScopeChecker
from type_checker import TypeChecker
from code_generator import generate, CodeGenerationError

BASE_DIR = Path(__file__).resolve().parent
TESTS_DIR = BASE_DIR / "tests"

st.set_page_config(page_title="Sift Compiler — Phase 3", layout="wide")
st.title("Sift Compiler")
st.caption("A Simple Language for Data Scientists — Phase 3")
st.markdown(
    "Compile and run a Sift program through lexical, syntax, semantic, "
    "type, and code-generation stages."
)

DEFAULT_PROGRAM = '''analysis StudentReport
load students from "students.csv" with (name text, age number, grade number, major text)
let average = mean(students.grade)
let total = sum(students.grade)
let message = "Average grade: " + average
show message
show total
keep students where grade >= 90
sort students by grade desc
show students
end'''

if "editor_code" not in st.session_state:
    st.session_state.editor_code = DEFAULT_PROGRAM
if "pipeline_result" not in st.session_state:
    st.session_state.pipeline_result = None

class _OutputProxy:
    """Collect generated SHOW output without coupling the generator to Streamlit."""
    def __init__(self, output):
        self.output = output

    def write(self, value):
        self.output.append(value)

    def pyplot(self, figure):
        self.output.append(figure)


with st.sidebar:
    st.header("Input files")
    uploaded_files = st.file_uploader(
        "Upload CSV file(s) used by LOAD statements",
        type=["csv"],
        accept_multiple_files=True,
        help="The uploaded filename must match the filename in your Sift LOAD statement.",
    )
    st.caption("If no file is uploaded, CSV files in this project folder are available by filename.")

    sample_programs = sorted(TESTS_DIR.glob("*.sift")) if TESTS_DIR.exists() else []
    if sample_programs:
        selected = st.selectbox(
            "Load sample program",
            ["(keep current code)"] + [p.name for p in sample_programs],
        )
        if selected != "(keep current code)" and st.button("Load selected sample"):
            st.session_state.editor_code = (TESTS_DIR / selected).read_text(encoding="utf-8")
            st.session_state.pipeline_result = None
            st.rerun()

left, right = st.columns([1, 1.25], gap="large")
with left:
    st.subheader("Sift source code")
    source = st.text_area(
        "Program",
        key="editor_code",
        height=430,
        label_visibility="collapsed",
    )
    run_clicked = st.button("Run full Phase 3 pipeline", type="primary", use_container_width=True)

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
    }

    try:
        # 1. Lexical analysis
        tokens, symbols, lexical_errors = scan(source)
        result.update(tokens=tokens, symbols=symbols, lexical_errors=lexical_errors)

        if not lexical_errors:
            # 2. Syntax analysis
            parsed = parse(tokens)
            result["parse"] = parsed

            if parsed.get("success"):
                tree = parsed["tree"]

                # 3. Scope and symbol resolution
                scope_result = ScopeChecker().check(tree)
                result["scope"] = scope_result

                if scope_result.get("success"):
                    # 4. Static type checking
                    type_result = TypeChecker().check(tree)
                    result["types"] = type_result

                    if type_result.get("success"):
                        # 5. Python code generation
                        generated = generate(tree)
                        compile(generated, "<sift-generated>", "exec")
                        result["generated_code"] = generated

                        # 6. Execute generated code with uploaded/local CSV files.
                        csv_files = {}
                        for file in uploaded_files or []:
                            csv_files[file.name] = BytesIO(file.getvalue())
                        for csv_path in BASE_DIR.glob("*.csv"):
                            csv_files.setdefault(csv_path.name, str(csv_path))

                        output_capture = []
                        execution_namespace = {
                            "csv_files": csv_files,
                            "st": _OutputProxy(output_capture),
                        }
                        exec(compile(generated, "<sift-generated>", "exec"), execution_namespace)
                        result["output"] = output_capture
                        result["execution_complete"] = True

    except Exception as exc:
        result["execution_error"] = f"{type(exc).__name__}: {exc}"
        result["traceback"] = traceback.format_exc()

    st.session_state.pipeline_result = result


with right:
    st.subheader("Compiler results")
    saved = st.session_state.pipeline_result

    if saved is None or saved.get("source") != source:
        st.info("Write a Sift program and run the full Phase 3 pipeline.")
    else:
        stages = [
            ("Scanner", not saved["lexical_errors"]),
            ("Parser", bool(saved["parse"] and saved["parse"].get("success"))),
            ("Scope checker", bool(saved["scope"] and saved["scope"].get("success"))),
            ("Type checker", bool(saved["types"] and saved["types"].get("success"))),
            ("Code generator", saved["generated_code"] is not None),
            ("Execution", saved["execution_complete"]),
        ]
        for stage_name, passed in stages:
            if passed:
                st.success(f"{stage_name}: passed")
            else:
                st.error(f"{stage_name}: not passed")
                break

        token_tab, parse_tab, semantic_tab, code_tab, output_tab = st.tabs(
            ["Tokens", "Parse tree", "Semantic checks", "Generated Python", "Execution"]
        )
        with token_tab:
            st.write(f"Total tokens: {len(saved['tokens'])}")
            if saved["tokens"]:
                st.dataframe(saved["tokens"], hide_index=True, use_container_width=True)
            st.subheader("Scanner symbol table")
            st.dataframe(
                [{"Identifier": name, "First line": line} for name, line in saved["symbols"].items()],
                hide_index=True,
                use_container_width=True,
            )
            for error in saved["lexical_errors"]:
                st.error(f"Line {error['line']}: {error['message']}")

        with parse_tab:
            parsed = saved["parse"]
            if parsed is None:
                st.info("Parsing is skipped until lexical analysis succeeds.")
            elif parsed.get("success"):
                st.success("Parsing successful")
                st.dataframe(parsed.get("trace", []), hide_index=True, use_container_width=True)
                st.code(format_tree(parsed["tree"]), language="text")
            else:
                st.error(parsed.get("error", "Parsing failed."))
                st.dataframe(parsed.get("trace", []), hide_index=True, use_container_width=True)

        with semantic_tab:
            for label, key in [("Scope checker", "scope"), ("Type checker", "types")]:
                stage = saved[key]
                st.markdown(f"**{label}**")
                if stage is None:
                    st.info("Not run because an earlier stage did not pass.")
                elif stage.get("success"):
                    st.success("No errors found.")
                else:
                    st.error(stage.get("error", "Check failed."))
            if saved["scope"] and saved["scope"].get("success"):
                table = saved["scope"]["table"]
                st.markdown("**Resolved symbol table**")
                st.dataframe(table.entries, hide_index=True, use_container_width=True)

        with code_tab:
            if saved["generated_code"]:
                st.code(saved["generated_code"], language="python")
            else:
                st.info("Code generation runs only after all static checks pass.")

        with output_tab:
            if saved["execution_complete"]:
                st.success("Program executed successfully.")
                for item in saved["output"]:
                    if isinstance(item, pd.DataFrame):
                        st.dataframe(item, use_container_width=True)
                    elif hasattr(item, "savefig"):
                        st.pyplot(item)
                    else:
                        st.write(item)
            elif saved["execution_error"]:
                st.error(saved["execution_error"])
                st.caption("The generated program failed during execution.")
            else:
                st.info("Execution runs only after code generation succeeds.")
