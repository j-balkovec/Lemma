"""The v0.3 language contract through immutable Session values."""

from dataclasses import FrozenInstanceError

import pytest

from lemma_math import ErrorResult, FunctionValue, Session, Value, ValueResult
from lemma_math.values import ListValue, MatrixValue, ScalarValue, VectorValue


def _value(source: str, session: Session | None = None) -> Value:
    active = session if session is not None else Session()
    results = [
        active.evaluate(text, line) for line, text in enumerate(source.splitlines(), 1)
    ]
    assert all(not isinstance(result, ErrorResult) for result in results), results
    result = results[-1]
    assert isinstance(result, ValueResult), result
    return result.value


def _error(source: str, session: Session | None = None) -> ErrorResult:
    active = session if session is not None else Session()
    lines = source.splitlines()
    for text in lines[:-1]:
        assert not isinstance(active.evaluate(text), ErrorResult), text
    result = active.evaluate(lines[-1], line=19)
    assert isinstance(result, ErrorResult), result
    return result


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("[]", "[]"),
        ("[1,2,]", "[1,2]"),
        (
            "[[1],[],[2,3],vector([i]),matrix([[x]])]",
            "[[1],[],[2,3],vector([i]),matrix([[x]])]",
        ),
        ("vector(vector([1,x]))", "vector([1,x])"),
        ("matrix(matrix([[1,x]]))", "matrix([[1,x]])"),
        ("vector([])", "vector([])"),
        ("vector([1,2]) [2/2]", "1"),
        ("[vector([7,8]),[9]][1][2]", "8"),
        ("matrix([[1,2],[3,4]])[2,1]", "3"),
        ("k=2\nvector([7,8])[k]", "8"),
        ("-vector([2])[1]^2", "-4"),
        ("vector([2]).^3.^2", "vector([512])"),
        ("1.+vector([2,3]).*2.^3", "vector([17,25])"),
        (".5.*vector([2,4])", "vector([1,2])"),
        ("1.25.*vector([4])", "vector([5])"),
        ("1.e2.*vector([2])", "vector([200])"),
        ("sum k,k=1..3", "6"),
        ("vector([1,2])+3", "vector([4,5])"),
        ("3-vector([1,2])", "vector([2,1])"),
        ("matrix([[1,2]])+matrix([[3,4]])", "matrix([[4,6]])"),
        ("matrix([[3,4]])-matrix([[1,2]])", "matrix([[2,2]])"),
        ("2*vector([1,2])", "vector([2,4])"),
        ("matrix([[1,2]])*2", "matrix([[2,4]])"),
        ("vector([1,2])/2", "vector([1/2,1])"),
        ("-matrix([[1,-2],[i,x]])", "matrix([[-1,2],[-i,-x]])"),
        ("matrix([[1],[2]]).+matrix([[10,20,30]])", "matrix([[11,21,31],[12,22,32]])"),
        ("vector([3]).-vector([1,2])", "vector([2,1])"),
        ("vector([2,3]).*vector([4,5])", "vector([8,15])"),
        ("vector([2,4])./vector([2])", "vector([1,2])"),
        ("2.^vector([2,3])", "vector([4,8])"),
        ("vector([2,3]).^2", "vector([4,9])"),
        ("transpose(vector([1,i]))", "vector([1,i])"),
        ("transpose(matrix([[1,i]]))", "matrix([[1],[i]])"),
        ("asrow(vector([1,i]))", "matrix([[1,i]])"),
        ("ascolumn(vector([1,i]))", "matrix([[1],[i]])"),
        ("conjugate(matrix([[1,i]]))", "matrix([[1,-i]])"),
        ("conjugate(vector([i]))", "vector([-i])"),
        ("conjugate(i)", "-i"),
        ("row(matrix([[1,2],[3,4]]),2/2)", "vector([1,2])"),
        ("column(matrix([[1,2],[3,4]]),2)", "vector([2,4])"),
        ("shape(1+i)", "[]"),
        ("shape(vector([1,2]))", "[2]"),
        ("shape(matrix([[1,2,3],[4,5,6]]))", "[2,3]"),
        ("length([1,[2,3],vector([])])", "3"),
        ("length(vector([1,2]))", "2"),
        ("total(matrix([[1,2],[3,4]]))", "10"),
        ("mean(vector([1,2]))", "3/2"),
        ("mean(matrix([[1,2],[3,4]]))", "5/2"),
        ("matrix([[1,2],[3,4]]).+asrow(vector([10,20]))", "matrix([[11,22],[13,24]])"),
        (
            "matrix([[1,2],[3,4]]).+ascolumn(vector([10,20]))",
            "matrix([[11,12],[23,24]])",
        ),
        ("linsolve(matrix([[x,1],[x-1,1]]),vector([1,1]))", "vector([0,1])"),
        ("linsolve(matrix([[i]]),vector([1]))", "vector([-i])"),
        ("linsolve(matrix([[2]]),matrix([[3]]))", "matrix([[3/2]])"),
    ],
)
def test_values_syntax_and_entrywise_operations(source: str, expected: str) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize("operation", ["*", "@", "matmul"])
@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        ("matrix([[1,2],[3,4]])", "matrix([[2,0],[0,3]])", "matrix([[2,6],[6,12]])"),
        ("matrix([[1,2],[3,4]])", "vector([2,3])", "vector([8,18])"),
        ("vector([2,3])", "matrix([[1,2],[3,4]])", "vector([11,16])"),
    ],
)
def test_contraction_rank_table(
    operation: str, left: str, right: str, expected: str
) -> None:
    source = (
        f"matmul({left},{right})"
        if operation == "matmul"
        else f"{left}{operation}{right}"
    )
    assert _value(source) == _value(expected)


@pytest.mark.parametrize("operation", ["dot", "matmul", "@"])
def test_vector_contraction_is_bilinear_and_hermitian_product_is_explicit(
    operation: str,
) -> None:
    source = (
        "vector([i])@vector([i])"
        if operation == "@"
        else f"{operation}(vector([i]),vector([i]))"
    )
    assert _value(source) == _value("-1")
    assert _value("dot(conjugate(vector([i])),vector([i]))") == _value("1")


@pytest.mark.parametrize(
    ("name", "argument", "expected"),
    [
        ("sin", "pi/2", "1"),
        ("cos", "0", "1"),
        ("tan", "0", "0"),
        ("asin", "1", "pi/2"),
        ("acos", "1", "0"),
        ("atan", "1", "pi/4"),
        ("exp", "0", "1"),
        ("ln", "e", "1"),
        ("log", "e", "1"),
        ("sqrt", "-1", "i"),
        ("abs", "i", "1"),
        ("N", "1/3", "N(1/3)"),
    ],
)
@pytest.mark.parametrize(
    "container", ["vector([{entry},{entry}])", "matrix([[{entry}],[{entry}]])"]
)
def test_known_unary_builtins_lift_without_changing_shape(
    name: str, argument: str, expected: str, container: str
) -> None:
    assert _value(f"{name}({container.format(entry=argument)})") == _value(
        container.format(entry=expected)
    )


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("shape(vector([]))", "[0]"),
        ("length([])", "0"),
        ("length(vector([]))", "0"),
        ("total(vector([]))", "0"),
        ("dot(vector([]),vector([]))", "0"),
        ("vector([])@vector([])", "0"),
        ("transpose(vector([]))", "vector([])"),
        ("sin(vector([]))", "vector([])"),
        ("diff(vector([]),x)", "vector([])"),
        ("map(sin,[])", "[]"),
        ("map(sin,vector([]))", "vector([])"),
    ],
)
def test_empty_values_have_defined_shapes_and_reductions(
    source: str, expected: str
) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize("operator", [".+", ".-", ".*", "./", ".^"])
@pytest.mark.parametrize(
    "left,right", [("vector([])", "vector([0])"), ("vector([0])", "vector([])")]
)
def test_empty_singleton_broadcast_never_creates_or_evaluates_leaves(
    operator: str, left: str, right: str
) -> None:
    assert _value(f"{left}{operator}{right}") == _value("vector([])")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "diff([x^2,vector([x,1]),matrix([[x^3]]),[]],x)",
            "[2*x,vector([1,0]),matrix([[3*x^2]]),[]]",
        ),
        ("x=vector([9])\ndiff(vector([x^2,x]),x)", "vector([2*x,1])"),
        ("integrate(vector([x,x^2]),x)", "vector([x^2/2,x^3/3])"),
        ("integrate(matrix([[x,x^2]]),x,0,1)", "matrix([[1/2,1/3]])"),
        ("x=vector([8,9])\nintegrate(vector([x]),x,0,length(x))", "vector([2])"),
        ("x=vector([2])\nlimit(vector([x^2]),x,total(x))", "vector([4])"),
        ("integrate [x,x^2] dx from 0 to 1", "[1/2,1/3]"),
        ("d/dx vector([x,x^2])", "vector([1,2*x])"),
        ("limit(matrix([[sin(x)/x,x+1]]),x,0)", "matrix([[1,1]])"),
        ("lim x->0 vector([sin(x)/x,x])", "vector([1,0])"),
        ("sum([k,vector([k^2])],k,1,3)", "[6,vector([14])]"),
        ("sum vector([k,k^2]), k=1..3", "vector([6,14])"),
        ("simplify([sin(x)^2+cos(x)^2,vector([x-x])])", "[1,vector([0])]"),
        ("expand(matrix([[(x+1)^2]]))", "matrix([[x^2+2*x+1]])"),
        ("factor(vector([x^2-1]))", "vector([(x-1)*(x+1)])"),
        ("approx(vector([1/3,pi]))", "vector([N(1/3),N(pi)])"),
        ("approx matrix([[1/3]])", "matrix([[N(1/3)]])"),
        (
            "at([x+y,vector([x,y]),matrix([[x,y]])],x=y,y=1)",
            "[y+1,vector([y,1]),matrix([[y,1]])]",
        ),
        ("x=7\na=matrix([[x^2]])\nat(a,x=2)", "matrix([[49]])"),
        ("x=vector([9])\nat(vector([x^2]),x=2)", "vector([4])"),
        ("f(t)=at(vector([x^2,x]),x=t)\nf(3)", "vector([9,3])"),
        (
            "f(x)=x^2\nmap(f,[x,[2],vector([3]),matrix([[4]]),[]])",
            "[x^2,[4],vector([9]),matrix([[16]]),[]]",
        ),
        ("map(sin,[0,vector([pi/2]),matrix([[pi]])])", "[0,vector([1]),matrix([[0]])]"),
        ("f(x)=x^3\nmap(f',vector([2,3]))", "vector([12,27])"),
        ("f(x)=x^2\ng=f\nf(x)=x^3\nmap(g,vector([2]))", "vector([4])"),
        ("f(x)=dot(vector([x]),vector([x]))\nmap(f,vector([2]))", "vector([4])"),
    ],
)
def test_scalar_calculus_transformations_and_mapping_preserve_containers(
    source: str, expected: str
) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("f(v)=v[1]\nf(vector([4,8]))", "4"),
        ("f(x)=[x,x^2]\nf(3)", "[3,9]"),
        ("f(v)=v.+1\nf(vector([2,3]))", "vector([3,4])"),
        ("f(v)=v@v\nf(vector([2,3]))", "13"),
        ("f(v)=total(v)\nf(vector([2,3]))", "5"),
        ("g(v)=dot(v,v)\nf(v)=g(v)\ng(v)=total(v)\nf(vector([2,3]))", "13"),
        ("a=vector([1,2])\nf(v)=dot(v,a)\na=vector([9,9])\nf(vector([3,4]))", "11"),
        ("f(t)=vector([t,t^2])\ng=f'\nf(t)=vector([t^3])\ng(3)", "vector([1,6])"),
        ("f(t)=vector([t,t^3])\nf''(2)", "vector([0,12])"),
        ("f(x,y)=vector([x,y])\nf(y,1)", "vector([y,1])"),
        ("g(t,v)=diff(dot(v,vector([t,t^2])),t)\ng(2,vector([t,1]))", "t+4"),
        ("f(v,k)=v[k]\nf([vector([4,8])],1)", "vector([4,8])"),
        ("f(v)=v.^2\nf(3)", "9"),
        ("f(t)=matrix([[t,t^2]])\nf'(3)", "matrix([[1,6]])"),
        ("f(t)=[t,t^2]\nf'(3)", "[1,6]"),
        ("f(t)=vector([a*t])\na=9\nf(2)", "vector([2*a])"),
        ("f(x,y)=vector([diff(x*y,x)])\nf(y,x)", "vector([x])"),
    ],
)
def test_structured_functions_capture_snapshots_and_specialize_actual_values(
    source: str, expected: str
) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize(
    "source",
    [
        "at([integrate(x^x+y,x,0,1)],y=x)",
        "f(y)=vector([integrate(x^x+y,x,0,1)])\nf(x)",
        "f(y)=matrix([[integrate(x^x+y,x,0,1)]])\nf(x)",
    ],
)
def test_structured_substitution_and_arguments_cannot_capture_integral_binders(
    source: str,
) -> None:
    value = _value(source)
    assert isinstance(value, (ListValue, VectorValue, MatrixValue))
    assert value.free_symbols == frozenset({"x"})


@pytest.mark.parametrize(
    "source",
    [
        "at(vector([sum(k^k+x,k,1,n)]),x=k)",
        "f(x)=vector([sum(k^k+x,k,1,n)])\nf(k)",
    ],
)
def test_structured_substitution_and_arguments_cannot_capture_sum_binders(
    source: str,
) -> None:
    value = _value(source)
    assert isinstance(value, VectorValue)
    assert value.free_symbols == frozenset({"k", "n"})


@pytest.mark.parametrize(
    "source",
    [
        "vector()",
        "vector(1)",
        "vector([[1]])",
        "vector([vector([1])])",
        "vector(matrix([[1]]))",
        "matrix(1)",
        "matrix([1])",
        "matrix([vector([1])])",
        "matrix([[[1]]])",
        "matrix(vector([1]))",
        "[sin]",
        "f(x)=x\n[f]",
        "[1,2]x",
        "[1,2](x)",
        "2[1,2]",
        "2([1,2])",
        "([1,2])x",
        "v=vector([1])\nv[1]=2",
        "vector([1])^2",
        "2/vector([1])",
        "2@vector([1])",
        "matmul(2,vector([1]))",
        "dot(matrix([[1]]),vector([1]))",
        "dot(vector([1]),1)",
        "asrow(vector([]))",
        "ascolumn(vector([]))",
        "shape([])",
        "length(matrix([[1]]))",
        "total([1,2])",
        "mean(1)",
        "row(vector([1]),1)",
        "column(matrix([[1]]))",
        "sin([0])",
        "map(sin,1)",
        "map(1,vector([1]))",
        "f(x,y)=x+y\nmap(f,vector([1]))",
        "f(x)=vector([x])\nmap(f,vector([1]))",
        "f(x)=x^2\nf(vector([1]))",
        "f(v)=v.^2\nf'(vector([1]))",
        "f(x,y)=vector([x,y])\nf'",
        "at(vector([x]),x=vector([1]))",
        "at(matrix([[x]]),x=[1])",
        "diff(vector([x]),vector([x]))",
        "solve vector([x])=0 for x",
        "f(v)=missing(vector([1]))",
        "f(v)=vector([f(v)])",
        "f(v)=dot(v,v)\nf(vector([1]),vector([2]))",
        "linsolve(matrix([[1,2]]),vector([1]))",
        "linsolve(matrix([[1]]),vector([1,2]))",
        "linsolve(matrix([[1]]),matrix([[1],[2]]))",
        "linsolve(matrix([[1]]),1)",
        "vector([1,2])./vector([1,0])",
        "tan(vector([0,pi/2]))",
    ],
)
def test_invalid_kinds_deferred_features_and_undefined_leaves_return_errors(
    source: str,
) -> None:
    assert _error(source).error.suggestion


@pytest.mark.parametrize(
    "name",
    "vector matrix dot matmul transpose conjugate asrow ascolumn row column linsolve total mean length shape map".split(),
)
def test_new_names_are_reserved_for_values_functions_and_parameters(name: str) -> None:
    for source in (f"{name}=1", f"{name}(x)=x", f"f({name})={name}"):
        assert _error(source).error.suggestion


@pytest.mark.parametrize(
    "name",
    "vector matrix dot matmul transpose conjugate asrow ascolumn row column linsolve total mean length shape map".split(),
)
def test_structured_calls_validate_arity_at_the_callee(name: str) -> None:
    error = _error(f"{name}()").error
    assert error.message == f"Invalid arguments for {name}."
    assert (error.column, error.end_column) == (1, len(name) + 1)


@pytest.mark.parametrize(
    "operator", ["+", "-", "*", "/", "^", "@", ".+", ".-", ".*", "./", ".^"]
)
def test_lists_require_explicit_numeric_construction_for_every_binary_operator(
    operator: str,
) -> None:
    error = _error(f"[1]{operator}2").error
    assert error.message == f"Operation {operator} does not accept a list."
    assert (error.column, error.end_column) == (4, 4 + len(operator))


@pytest.mark.parametrize(
    ("source", "message", "suggestion", "marker"),
    [
        (
            "vector([1])*vector([2])",
            "Operator * is ambiguous for two vectors.",
            "Use dot(u,v) for a scalar product or u .* v for elementwise multiplication.",
            "*",
        ),
        (
            "vector([1])+vector([1,2])",
            "Operator + requires equal shapes or a scalar; got (1,) and (2,).",
            "Use .+ for singleton expansion, or asrow/ascolumn to choose an orientation.",
            "+",
        ),
        (
            "matrix([[1,2]]).*vector([1,2])",
            "Cannot broadcast shapes (1, 2) and (2,): ranks 2 and 1 differ.",
            "Use asrow or ascolumn explicitly; broadcasting never inserts an axis.",
            ".*",
        ),
        (
            "matrix([[1,2],[3,4]]).+matrix([[1,2,3],[4,5,6]])",
            "Cannot broadcast shapes (2, 2) and (2, 3): axis 2 has lengths 2 and 3.",
            "At each axis, lengths must be equal or one must be 1.",
            ".+",
        ),
        (
            "matrix([[1,2]])@vector([1])",
            "Cannot multiply shapes (1, 2) and (1,): inner dimensions 2 and 1 differ.",
            "Matrix multiplication requires left columns to equal right rows. Use .* for an elementwise product if intended.",
            "@",
        ),
        (
            "dot(vector([1]),vector([1,2]))",
            "Cannot take dot product of vectors of lengths 1 and 2.",
            "Use vectors with equal lengths; dot does not flatten matrices.",
            "dot",
        ),
        (
            "[1]+2",
            "Operation + does not accept a list.",
            "Convert scalar lists with vector(...) or rectangular rows with matrix(...).",
            "+",
        ),
        (
            "vector([1])[0]",
            "Index 0 is out of bounds for axis 1 of length 1.",
            "Indices start at 1; use an integer from 1 to 1.",
            "0",
        ),
        (
            "matrix([[1]])[1,2]",
            "Index 2 is out of bounds for axis 2 of length 1.",
            "Use an integer from 1 to 1 for axis 2.",
            "2",
        ),
        (
            "vector([])[1]",
            "Index 1 is out of bounds for axis 1 of length 0.",
            "This axis is empty and has no valid indices.",
            "1",
        ),
        (
            "matrix([[1,2],[3]])",
            "Matrix row 2 has length 1; expected 2.",
            "Give every matrix row the same number of entries.",
            "[3]",
        ),
        (
            "mean(vector([]))",
            "Cannot take the mean of an empty vector.",
            "Provide at least one entry.",
            "mean",
        ),
        (
            "matrix([])",
            "A matrix must have at least one row and one column.",
            "Use a nonempty rectangular list of scalar rows.",
            "matrix",
        ),
        (
            "linsolve(matrix([[1,2],[2,4]]),vector([1,2]))",
            "Linear system has no unique solution.",
            "Use an invertible square matrix; least-squares and parametric solutions require separate operations.",
            "linsolve",
        ),
        (
            "linsolve(matrix([[x,0],[0,1]]),vector([1,2]))",
            "Cannot establish a unique solution: matrix invertibility depends on symbols.",
            "Substitute values or provide a matrix with provably nonzero determinant.",
            "linsolve",
        ),
    ],
)
def test_runtime_diagnostic_templates_have_original_half_open_spans(
    source: str, message: str, suggestion: str, marker: str
) -> None:
    source = "\t" + source
    error = _error(source).error
    start = source.index(marker) + 1
    assert (error.message, error.suggestion) == (message, suggestion)
    assert (error.line, error.column, error.end_line, error.end_column) == (
        19,
        start,
        19,
        start + len(marker),
    )


@pytest.mark.parametrize(
    ("index", "rendered"),
    [
        ("N(1)", "1.00000000000000"),
        ("1/2", "1/2"),
        ("i", "I"),
        ("k", "k"),
        ("[1]", "list"),
    ],
)
def test_index_type_errors_anchor_the_full_evaluated_index(
    index: str, rendered: str
) -> None:
    source = f"vector([1,2])[{index}]"
    error = _error(source).error
    start = len("vector([1,2])[") + 1
    assert error.message == f"Index must be a concrete exact integer; got {rendered}."
    assert (
        error.suggestion
        == "Use an integer index, such as 1; approximate and symbolic indices are not accepted."
    )
    assert (error.column, error.end_column) == (start, start + len(index))


@pytest.mark.parametrize(
    ("source", "shape", "count", "brackets"),
    [
        ("vector([1,2])[1,2]", "(2,)", 2, "[1,2]"),
        ("matrix([[1,2]])[1]", "(1, 2)", 1, "[1]"),
    ],
)
def test_index_arity_errors_anchor_brackets(
    source: str, shape: str, count: int, brackets: str
) -> None:
    error = _error(source).error
    start = source.rindex(brackets) + 1
    rank = 2 if shape == "(1, 2)" else 1
    assert error.message == f"Expected {rank} indices for shape {shape}; got {count}."
    assert (error.column, error.end_column) == (start, start + len(brackets))


@pytest.mark.parametrize(
    ("source", "index", "axis", "length"),
    [
        ("vector([1,2])[-1]", -1, 1, 2),
        ("[1,2][3]", 3, 1, 2),
        ("row(matrix([[1]]),0)", 0, 1, 1),
        ("column(matrix([[1]]),2)", 2, 2, 1),
    ],
)
def test_indices_have_the_same_origin_for_lists_vectors_rows_and_columns(
    source: str, index: int, axis: int, length: int
) -> None:
    error = _error(source).error
    assert (
        error.message
        == f"Index {index} is out of bounds for axis {axis} of length {length}."
    )


@pytest.mark.parametrize("operator", [".+", ".-", ".*", "./", ".^"])
def test_broadcast_shapes_are_checked_before_undefined_output_leaves(
    operator: str,
) -> None:
    error = _error(f"matrix([[0,0]]){operator}vector([0,0])").error
    assert (
        error.message
        == "Cannot broadcast shapes (1, 2) and (2,): ranks 2 and 1 differ."
    )
    error = _error(
        f"matrix([[0,0],[0,0]]){operator}matrix([[0,0,0],[0,0,0],[0,0,0]])"
    ).error
    assert (
        error.message
        == "Cannot broadcast shapes (2, 2) and (3, 3): axis 1 has lengths 2 and 3."
    )


def test_empty_matrix_rows_and_scalar_indexing_have_exact_diagnostics() -> None:
    error = _error("matrix([[]])").error
    assert error.message == "A matrix must have at least one row and one column."
    assert error.suggestion == "Use a nonempty rectangular list of scalar rows."
    error = _error("2[1,2]").error
    assert (error.message, error.suggestion) == (
        "Cannot index a scalar.",
        "Index a list, vector, or matrix.",
    )
    assert (error.column, error.end_column) == (2, 7)


@pytest.mark.parametrize("source", ["A[1:2]", "A[:]", "A[1..2]", "A[(1:2)]"])
def test_index_ranges_are_rejected_before_evaluation(source: str) -> None:
    error = _error(source).error
    marker = ".." if ".." in source else ":"
    start = source.index(marker) + 1
    assert error.message == "Index ranges are not supported in v0.3."
    assert (
        error.suggestion == "Use individual 1-based indices, row(A,i), or column(A,j)."
    )
    assert (error.column, error.end_column) == (start, start + len(marker))


def test_shape_failures_label_complete_original_operands() -> None:
    source = "\t(matrix([[1,2]])) @ vector([1]) # trailing text"
    error = _error(source).error
    assert [
        (item.label, item.span.start.column, item.span.end.column)
        for item in error.related
    ] == [
        ("Left operand", 2, 19),
        ("Right operand", 22, 33),
    ]


def test_matmul_call_errors_anchor_callee_and_keep_full_arguments() -> None:
    source = "\tmatmul(matrix([[1,2]]), vector([1]))"
    error = _error(source).error
    assert (
        error.message
        == "Cannot multiply shapes (1, 2) and (1,): inner dimensions 2 and 1 differ."
    )
    assert (error.column, error.end_column) == (2, 8)
    left, right = error.related
    assert (
        left.label,
        source[left.span.start.column - 1 : left.span.end.column - 1],
    ) == ("Left operand", "matrix([[1,2]])")
    assert (
        right.label,
        source[right.span.start.column - 1 : right.span.end.column - 1],
    ) == ("Right operand", "vector([1])")


def test_indirect_ragged_matrix_anchors_argument_and_stored_function_anchors_current_call() -> (
    None
):
    session = Session()
    _value("rows=[[1,2],[3]]", session)
    error = _error("matrix(rows)", session).error
    assert (error.column, error.end_column) == (8, 12)
    assert not isinstance(session.evaluate("f(v)=dot(v,v)", line=4), ErrorResult)
    error = _error("\tf(3)", session).error
    assert (error.line, error.column, error.end_line, error.end_column) == (
        19,
        2,
        19,
        3,
    )
    bodies = [item.span for item in error.related if item.label == "Function body"]
    assert len(bodies) == 1
    assert (bodies[0].start.line, bodies[0].start.column, bodies[0].end.column) == (
        4,
        6,
        9,
    )


def test_snapshots_errors_and_substitution_preserve_existing_bindings() -> None:
    session = Session()
    saved = _value("a=vector([1,x])", session)
    assert isinstance(saved, VectorValue)
    with pytest.raises(FrozenInstanceError):
        saved.entries = ()  # type: ignore[misc]
    assert _value("at(a,x=2)", session) == _value("vector([1,2])")
    for bad in (
        "a=vector([1])*vector([2])",
        "a=matrix([[1],[2,3]])",
        "at(a,x=vector([1]))",
    ):
        _error(bad, session)
        assert _value("a", session) == saved
    _value("f(v)=dot(v,v)", session)
    function = _value("g=f", session)
    assert isinstance(function, FunctionValue)
    _error("f(v)=missing(vector([1]))", session)
    assert _value("f(vector([2,3]))", session) == _value("13")
    _value("a=vector([9,9])", session)
    assert saved.entries == (_value("1"), _value("x"))


@pytest.mark.parametrize("operator", [".+", "@"])
def test_output_allocation_limit_preflights_small_broadcast_inputs(
    operator: str,
) -> None:
    session = Session()
    _value("r=matrix([[" + ",".join(["1"] * 317) + "]])", session)
    error = _error(f"transpose(r){operator}r", session).error
    assert error.message == "Structured result has 100489 entries; the limit is 100000."
    assert (
        error.suggestion
        == "Use smaller shapes; this exact-math engine bounds structured allocations."
    )


def test_constructor_and_direct_list_limits_are_checked() -> None:
    session = Session()
    _value("r=[" + ",".join(["1"] * 317) + "]", session)
    error = _error("matrix([" + ",".join(["r"] * 317) + "])", session).error
    assert error.message == "Structured result has 100489 entries; the limit is 100000."
    error = _error("[" + ",".join(["0"] * 100001) + "]").error
    assert error.message == "Structured result has 100001 entries; the limit is 100000."


def test_numeric_structure_limit_is_inclusive() -> None:
    session = Session()
    _value("r=[" + ",".join(["0"] * 500) + "]", session)
    value = _value("matrix([" + ",".join(["r"] * 200) + "])", session)
    assert isinstance(value, MatrixValue) and value.shape == (200, 500)


def test_language_values_expose_kinds_shapes_and_free_symbols() -> None:
    value = _value("[vector([x]),matrix([[y,i]]),[]]")
    assert isinstance(value, ListValue)
    assert value.free_symbols == frozenset({"x", "y"})
    vector, matrix, empty = value.items
    assert isinstance(vector, VectorValue) and vector.shape == (1,)
    assert isinstance(matrix, MatrixValue) and matrix.shape == (1, 2)
    assert isinstance(empty, ListValue) and empty.items == ()
    assert all(isinstance(entry, ScalarValue) for entry in matrix.rows[0])
