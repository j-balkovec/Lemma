"""Reference-parser analysis never evaluates source or imports the document cwd."""

import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

from lemma_math import Session
from lemma_math.forms import FORMS
from lemma_math.lexer import KEYWORDS
from lemma_math.parser import parse_line
from lemma_math.vocabulary import STRUCTURED_NAMES
from lemma_tooling.analysis import MAX_SOURCE_BYTES, analyze
from lemma_tooling.catalog import load_catalog
from lemma_tooling.execution import execute, operation_label
from lemma_tooling.server import dispatch
from lemma_tooling.snapshot_cache import SnapshotCache


def test_analysis_extracts_symbols_parameters_aliases_and_original_coordinates() -> (
    None
):
    result = analyze(
        [{"uri": "file:///example.lemma", "text": "a=3\nf(x,y)=a*x+y\ng=f\nθ + $"}]
    )
    assert [item["name"] for item in result["symbols"]] == ["a", "f", "g"]
    assert result["symbols"][1]["parameters"] == ["x", "y"]
    assert result["symbols"][2]["kind"] == "function"
    assert result["symbols"][2]["parameters"] == ["x", "y"]
    error = result["diagnostics"][0]
    assert (error["line"], error["column"]) == (4, 5)


def test_analysis_is_parse_only_and_recovers_after_bad_lines(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Editing must not execute mathematical source.")

    monkeypatch.setattr(Session, "evaluate", forbidden)
    result = analyze(
        [{"uri": "untitled:lemma", "text": "a=1/0\nintegrate(exp(exp(x)),x)\nx^\nb=7"}]
    )
    assert [item["name"] for item in result["symbols"]] == ["a", "b"]
    assert len(result["diagnostics"]) == 1
    assert result["diagnostics"][0]["line"] == 3


def test_worker_import_does_not_load_snapshot_cache_for_parse_only() -> None:
    kernel = str(Path(__file__).parents[1])
    program = "import sys; sys.path.insert(0, sys.argv[1]); import lemma_tooling.server; assert 'lemma_tooling.snapshot_cache' not in sys.modules"
    subprocess.run(
        [sys.executable, "-I", "-c", program, kernel], check=True, timeout=10
    )


def test_execution_returns_values_and_continues_after_line_errors() -> None:
    result = dispatch(
        {
            "protocol": 1,
            "id": 7,
            "method": "run",
            "source": "a=3\nf(x)=a*x\nf(2)\nx^\nb=7",
        }
    )
    assert result["id"] == 7
    lines = result["lines"]
    assert [item["line"] for item in lines] == [1, 2, 3, 4, 5]
    assert lines[0]["name"] == "a"
    assert lines[0]["text"] == "a = 3"
    assert lines[0]["latex"] == "a = 3"
    assert lines[1]["name"] == "f"
    assert lines[2]["text"] == "6"
    assert lines[3]["kind"] == "error"
    assert lines[3]["error"]["line"] == 4
    assert lines[4]["name"] == "b"


@pytest.mark.parametrize(
    ("source", "label"),
    [
        ("a=3", "DEFINITION"),
        ("f(x)=x^2", "FUNCTION"),
        ("f'(x)", "DERIVATIVE"),
        ("g=f'", "DERIVATIVE → g"),
        ("Diff(x^2,x)", "DERIVATIVE"),
        ("d/dx x^2", "DERIVATIVE"),
        ("Integrate(x,x)", "INTEGRAL"),
        ("Integrate x dx from 0 to 1", "INTEGRAL"),
        ("Limit x->0 x", "LIMIT"),
        ("Limit(x,x,0)", "LIMIT"),
        ("Sum(k,k,1,3)", "SUM"),
        ("Solve x=0 for x", "SOLVE"),
        ("LinSolve(A,b)", "LINEAR SOLVE"),
        ("Simplify(x)", "SIMPLIFY"),
        ("Expand(x)", "EXPAND"),
        ("Factor(x)", "FACTOR"),
        ("Approx(x)", "APPROXIMATE"),
        ("Approx(x)", "APPROXIMATE"),
        ("At(x,x=2)", "SUBSTITUTE"),
        ("Assuming(x,real(x))", "ASSUMING"),
        ("1+Diff(x,x)", "EVALUATE"),
    ],
)
def test_operation_labels_follow_outermost_ast(source: str, label: str) -> None:
    assert operation_label(parse_line(source, 1)) == label


def test_run_binding_deltas_and_revision() -> None:
    result = execute("a=1\na=2\nf(x)=a*x\na=1/0")
    assert len(result["revision"]) == 64
    lines = result["lines"]
    assert [item["binding"]["line"] for item in lines[:3]] == [1, 2, 3]
    assert lines[0]["binding"]["text"] == "1"
    assert lines[1]["binding"]["text"] == "2"
    assert lines[2]["binding"]["kind"] == "function"
    assert lines[3]["binding"] is None


def test_cached_runs_match_fresh_runs_across_seeded_edits() -> None:
    examples = Path(__file__).parents[2] / "docs/examples"
    fixtures = Path(__file__).parent / "fixtures/programs"
    rng = random.Random(381)
    cache = SnapshotCache()
    for path in (
        examples / "editor-tour.lemma",
        fixtures / "linear_system.txt",
        fixtures / "assumptions.txt",
    ):
        lines = path.read_text().split("\n")
        for _ in range(12):
            index = rng.randrange(len(lines) + 1)
            action = rng.choice(("insert", "replace", "delete"))
            if action == "insert" or not lines:
                lines.insert(index, rng.choice(("a=3", "f(x)=a*x", "x^", "# note", "")))
            elif action == "replace" and index < len(lines):
                lines[index] = rng.choice(("a=5", "f(2)", "1/0", "assuming(x,real(x))"))
            elif index < len(lines):
                lines.pop(index)
            source = "\n".join(lines)
            assert cache.run(path.name, source) == execute(source)


def test_cache_reuses_prefix_and_respects_bounds(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cache = SnapshotCache(max_bytes=100000, max_documents=1)
    assert cache.run("a", "x=3\ny=x+1\ny")["lines"][-1]["text"] == "4"
    calls: list[int] = []
    original = Session.evaluate

    def counted(self: Session, source: str, line: int = 1, **kwargs: object) -> object:
        calls.append(line)
        return original(self, source, line, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(Session, "evaluate", counted)
    assert cache.run("a", "x=3\ny=x+1\ny+1")["lines"][-1]["text"] == "5"
    assert calls == [3]
    assert cache.retained_bytes <= cache.max_bytes
    cache.run("b", "z=2")
    calls.clear()
    cache.run("a", "x=3\ny=x+1\ny+1")
    assert calls == [1, 2, 3]
    tiny = SnapshotCache(max_bytes=1)
    source = "a=1\na+1\na+2"
    assert tiny.run("tiny", source) == execute(source)
    assert tiny.retained_bytes == 0


def test_execution_enforces_source_and_line_limits() -> None:
    oversized = dispatch(
        {
            "protocol": 1,
            "id": 8,
            "method": "run",
            "source": "x" * (MAX_SOURCE_BYTES + 1),
        }
    )
    too_many_lines = dispatch(
        {
            "protocol": 1,
            "id": 9,
            "method": "run",
            "source": "\n" * 10000,
        }
    )
    assert "limit" in oversized["error"]
    assert "line limit" in too_many_lines["error"]


def test_reserved_definition_checks_and_source_document_identity() -> None:
    result = analyze(
        [
            {"uri": "file:///one.lemma", "text": "f(x)=x^2"},
            {"uri": "file:///two.lemma", "text": "g=f\npi=3"},
        ]
    )
    assert result["symbols"][1]["uri"] == "file:///two.lemma"
    assert result["symbols"][1]["parameters"] == ["x"]
    assert result["diagnostics"][0]["uri"] == "file:///two.lemma"
    assert result["diagnostics"][0]["message"] == "'pi' is reserved."


def test_alias_source_widths_and_partial_parameters_use_original_spans() -> None:
    result = analyze([{"uri": "x", "text": "θ=3\nf(θ)=θ+\ng=Sin"}])
    assert result["symbols"][0]["name"] == "theta"
    assert result["symbols"][0]["endColumn"] == 2
    partial = result["symbols"][1]
    assert partial["partial"] is True
    assert partial["parameterSpans"] == [{"name": "theta", "column": 3, "endColumn": 4}]
    assert result["symbols"][2]["parameters"] == ["x"]


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {"protocol": 2},
        {"protocol": 1, "method": "eval", "id": 1},
        {"protocol": 1, "method": "analyze", "id": True, "documents": []},
        {"protocol": 1, "method": "analyze", "id": 0, "documents": []},
        {"protocol": 1, "method": "analyze", "id": 1, "documents": [{"uri": "x"}]},
        {"protocol": 1, "method": "run", "id": 1, "source": None},
    ],
)
def test_worker_rejects_malformed_and_executable_requests(payload: object) -> None:
    assert "error" in dispatch(payload)


def test_source_budget_and_deep_nesting_are_controlled() -> None:
    with pytest.raises(ValueError, match="limit"):
        analyze([{"uri": "x", "text": "x" * (MAX_SOURCE_BYTES + 1)}])
    result = analyze([{"uri": "x", "text": "(" * 2000 + "x"}])
    assert result["diagnostics"][0]["message"] == "This line is too deeply nested."


def test_help_catalog_matches_implemented_vocabulary() -> None:
    entries = load_catalog()
    names = {entry.name for entry in entries}
    assert len(names) == len(entries)
    assert (
        STRUCTURED_NAMES
        | FORMS
        | KEYWORDS
        | {"pi", "e", "i", "infinity", "Piecewise", "Assuming"}
        <= names
    )
    assert {entry.name for entry in entries if entry.kind == "declaration"} == {
        "real",
        "positive",
        "negative",
        "integer",
    }


def test_isolated_worker_handles_multiple_snapshots_without_cwd_imports(
    tmp_path: Path,
) -> None:
    (tmp_path / "sympy.py").write_text(
        "raise RuntimeError('A document cwd must not be imported')"
    )
    launcher = Path(__file__).parents[1] / "lemma_tooling/launch.py"
    requests = [
        {
            "protocol": 1,
            "id": i,
            "method": method,
            **payload,
        }
        for i, method, payload in (
            (
                1,
                "analyze",
                {"documents": [{"uri": "file:///test.lemma", "text": "a=3"}]},
            ),
            (2, "run", {"source": "a=3\nf(x)=a*x\nf(2)"}),
            (
                3,
                "analyze",
                {"documents": [{"uri": "file:///test.lemma", "text": "f(x)=x^2\nx^"}]},
            ),
        )
    ]
    process = subprocess.run(
        [sys.executable, "-I", str(launcher)],
        input="\n".join(json.dumps(item) for item in requests) + "\n",
        text=True,
        capture_output=True,
        cwd=tmp_path,
        timeout=10,
        check=True,
    )
    responses = [json.loads(line) for line in process.stdout.splitlines()]
    assert [item["id"] for item in responses] == [1, 2, 3]
    assert responses[0]["symbols"][0]["name"] == "a"
    assert responses[1]["lines"][2]["text"] == "6"
    assert responses[2]["diagnostics"][0]["line"] == 2
    assert not process.stderr


def test_worker_streams_ordered_lines_for_multiple_cached_runs(tmp_path: Path) -> None:
    launcher = Path(__file__).parents[1] / "lemma_tooling/launch.py"
    requests = [
        {
            "protocol": 1,
            "id": i,
            "method": "run",
            "document": "file:///a",
            "stream": True,
            "source": source,
        }
        for i, source in ((1, "a=1\na+1"), (2, "a=1\na+2"))
    ]
    process = subprocess.run(
        [sys.executable, "-I", str(launcher)],
        input="\n".join(json.dumps(item) for item in requests) + "\n",
        text=True,
        capture_output=True,
        cwd=tmp_path,
        timeout=10,
        check=True,
    )
    messages = [json.loads(line) for line in process.stdout.splitlines()]
    for identifier in (1, 2):
        events = [item for item in messages if item["id"] == identifier]
        assert [(event["event"], event["line"]) for event in events[:-1]] == [
            ("line-start", 1),
            ("line", 1),
            ("line-start", 2),
            ("line", 2),
        ]
        assert events[-1]["complete"] is True
        assert events[3]["result"]["text"] == str(identifier + 1)
