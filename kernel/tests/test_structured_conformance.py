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
            "[[1],[],[2,3],Vector([i]),Matrix([[x]])]",
            "[[1],[],[2,3],Vector([i]),Matrix([[x]])]",
        ),
        ("Vector(Vector([1,x]))", "Vector([1,x])"),
        ("Matrix(Matrix([[1,x]]))", "Matrix([[1,x]])"),
        ("Vector([])", "Vector([])"),
        ("Vector([1,2]) [2/2]", "1"),
        ("[Vector([7,8]),[9]][1][2]", "8"),
        ("Matrix([[1,2],[3,4]])[2,1]", "3"),
        ("k=2\nVector([7,8])[k]", "8"),
        ("-Vector([2])[1]^2", "-4"),
        ("Vector([2]).^3.^2", "Vector([512])"),
        ("1.+Vector([2,3]).*2.^3", "Vector([17,25])"),
        (".5.*Vector([2,4])", "Vector([1,2])"),
        ("1.25.*Vector([4])", "Vector([5])"),
        ("1.e2.*Vector([2])", "Vector([200])"),
        ("Sum k,k=1..3", "6"),
        ("Vector([1,2])+3", "Vector([4,5])"),
        ("3-Vector([1,2])", "Vector([2,1])"),
        ("Matrix([[1,2]])+Matrix([[3,4]])", "Matrix([[4,6]])"),
        ("Matrix([[3,4]])-Matrix([[1,2]])", "Matrix([[2,2]])"),
        ("2*Vector([1,2])", "Vector([2,4])"),
        ("Matrix([[1,2]])*2", "Matrix([[2,4]])"),
        ("Vector([1,2])/2", "Vector([1/2,1])"),
        ("-Matrix([[1,-2],[i,x]])", "Matrix([[-1,2],[-i,-x]])"),
        ("Matrix([[1],[2]]).+Matrix([[10,20,30]])", "Matrix([[11,21,31],[12,22,32]])"),
        ("Vector([3]).-Vector([1,2])", "Vector([2,1])"),
        ("Vector([2,3]).*Vector([4,5])", "Vector([8,15])"),
        ("Vector([2,4])./Vector([2])", "Vector([1,2])"),
        ("2.^Vector([2,3])", "Vector([4,8])"),
        ("Vector([2,3]).^2", "Vector([4,9])"),
        ("Transpose(Vector([1,i]))", "Vector([1,i])"),
        ("Transpose(Matrix([[1,i]]))", "Matrix([[1],[i]])"),
        ("Asrow(Vector([1,i]))", "Matrix([[1,i]])"),
        ("Ascolumn(Vector([1,i]))", "Matrix([[1],[i]])"),
        ("Conjugate(Matrix([[1,i]]))", "Matrix([[1,-i]])"),
        ("Conjugate(Vector([i]))", "Vector([-i])"),
        ("Conjugate(i)", "-i"),
        ("Row(Matrix([[1,2],[3,4]]),2/2)", "Vector([1,2])"),
        ("Column(Matrix([[1,2],[3,4]]),2)", "Vector([2,4])"),
        ("Shape(1+i)", "[]"),
        ("Shape(Vector([1,2]))", "[2]"),
        ("Shape(Matrix([[1,2,3],[4,5,6]]))", "[2,3]"),
        ("Length([1,[2,3],Vector([])])", "3"),
        ("Length(Vector([1,2]))", "2"),
        ("Total(Matrix([[1,2],[3,4]]))", "10"),
        ("Mean(Vector([1,2]))", "3/2"),
        ("Mean(Matrix([[1,2],[3,4]]))", "5/2"),
        ("Matrix([[1,2],[3,4]]).+Asrow(Vector([10,20]))", "Matrix([[11,22],[13,24]])"),
        (
            "Matrix([[1,2],[3,4]]).+Ascolumn(Vector([10,20]))",
            "Matrix([[11,12],[23,24]])",
        ),
        ("Linsolve(Matrix([[x,1],[x-1,1]]),Vector([1,1]))", "Vector([0,1])"),
        ("Linsolve(Matrix([[i]]),Vector([1]))", "Vector([-i])"),
        ("Linsolve(Matrix([[2]]),Matrix([[3]]))", "Matrix([[3/2]])"),
    ],
)
def test_values_syntax_and_entrywise_operations(source: str, expected: str) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize("operation", ["*", "@", "matmul"])
@pytest.mark.parametrize(
    ("left", "right", "expected"),
    [
        ("Matrix([[1,2],[3,4]])", "Matrix([[2,0],[0,3]])", "Matrix([[2,6],[6,12]])"),
        ("Matrix([[1,2],[3,4]])", "Vector([2,3])", "Vector([8,18])"),
        ("Vector([2,3])", "Matrix([[1,2],[3,4]])", "Vector([11,16])"),
    ],
)
def test_contraction_rank_table(
    operation: str, left: str, right: str, expected: str
) -> None:
    source = (
        f"Matmul({left},{right})"
        if operation == "matmul"
        else f"{left}{operation}{right}"
    )
    assert _value(source) == _value(expected)


@pytest.mark.parametrize("operation", ["Dot", "Matmul", "@"])
def test_vector_contraction_is_bilinear_and_hermitian_product_is_explicit(
    operation: str,
) -> None:
    source = (
        "Vector([i])@Vector([i])"
        if operation == "@"
        else f"{operation}(Vector([i]),Vector([i]))"
    )
    assert _value(source) == _value("-1")
    assert _value("Dot(Conjugate(Vector([i])),Vector([i]))") == _value("1")


@pytest.mark.parametrize(
    ("name", "argument", "expected"),
    [
        ("Sin", "pi/2", "1"),
        ("Cos", "0", "1"),
        ("Tan", "0", "0"),
        ("Asin", "1", "pi/2"),
        ("Acos", "1", "0"),
        ("Atan", "1", "pi/4"),
        ("Exp", "0", "1"),
        ("Ln", "e", "1"),
        ("Log", "e", "1"),
        ("Sqrt", "-1", "i"),
        ("Abs", "i", "1"),
        ("Approx", "1/3", "Approx(1/3)"),
    ],
)
@pytest.mark.parametrize(
    "container", ["Vector([{entry},{entry}])", "Matrix([[{entry}],[{entry}]])"]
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
        ("Shape(Vector([]))", "[0]"),
        ("Length([])", "0"),
        ("Length(Vector([]))", "0"),
        ("Total(Vector([]))", "0"),
        ("Dot(Vector([]),Vector([]))", "0"),
        ("Vector([])@Vector([])", "0"),
        ("Transpose(Vector([]))", "Vector([])"),
        ("Sin(Vector([]))", "Vector([])"),
        ("Diff(Vector([]),x)", "Vector([])"),
        ("Map(Sin,[])", "[]"),
        ("Map(Sin,Vector([]))", "Vector([])"),
    ],
)
def test_empty_values_have_defined_shapes_and_reductions(
    source: str, expected: str
) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize("operator", [".+", ".-", ".*", "./", ".^"])
@pytest.mark.parametrize(
    "left,right", [("Vector([])", "Vector([0])"), ("Vector([0])", "Vector([])")]
)
def test_empty_singleton_broadcast_never_creates_or_evaluates_leaves(
    operator: str, left: str, right: str
) -> None:
    assert _value(f"{left}{operator}{right}") == _value("Vector([])")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        (
            "Diff([x^2,Vector([x,1]),Matrix([[x^3]]),[]],x)",
            "[2*x,Vector([1,0]),Matrix([[3*x^2]]),[]]",
        ),
        ("x=Vector([9])\nDiff(Vector([x^2,x]),x)", "Vector([2*x,1])"),
        ("Integrate(Vector([x,x^2]),x)", "Vector([x^2/2,x^3/3])"),
        ("Integrate(Matrix([[x,x^2]]),x,0,1)", "Matrix([[1/2,1/3]])"),
        ("x=Vector([8,9])\nIntegrate(Vector([x]),x,0,Length(x))", "Vector([2])"),
        ("x=Vector([2])\nLimit(Vector([x^2]),x,Total(x))", "Vector([4])"),
        ("Integrate [x,x^2] dx from 0 to 1", "[1/2,1/3]"),
        ("d/dx Vector([x,x^2])", "Vector([1,2*x])"),
        ("Limit(Matrix([[Sin(x)/x,x+1]]),x,0)", "Matrix([[1,1]])"),
        ("Limit x->0 Vector([Sin(x)/x,x])", "Vector([1,0])"),
        ("Sum([k,Vector([k^2])],k,1,3)", "[6,Vector([14])]"),
        ("Sum Vector([k,k^2]), k=1..3", "Vector([6,14])"),
        ("Simplify([Sin(x)^2+Cos(x)^2,Vector([x-x])])", "[1,Vector([0])]"),
        ("Expand(Matrix([[(x+1)^2]]))", "Matrix([[x^2+2*x+1]])"),
        ("Factor(Vector([x^2-1]))", "Vector([(x-1)*(x+1)])"),
        ("Approx(Vector([1/3,pi]))", "Vector([Approx(1/3),Approx(pi)])"),
        ("Approx Matrix([[1/3]])", "Matrix([[Approx(1/3)]])"),
        (
            "At([x+y,Vector([x,y]),Matrix([[x,y]])],x=y,y=1)",
            "[y+1,Vector([y,1]),Matrix([[y,1]])]",
        ),
        ("x=7\na=Matrix([[x^2]])\nAt(a,x=2)", "Matrix([[49]])"),
        ("x=Vector([9])\nAt(Vector([x^2]),x=2)", "Vector([4])"),
        ("f(t)=At(Vector([x^2,x]),x=t)\nf(3)", "Vector([9,3])"),
        (
            "f(x)=x^2\nMap(f,[x,[2],Vector([3]),Matrix([[4]]),[]])",
            "[x^2,[4],Vector([9]),Matrix([[16]]),[]]",
        ),
        ("Map(Sin,[0,Vector([pi/2]),Matrix([[pi]])])", "[0,Vector([1]),Matrix([[0]])]"),
        ("f(x)=x^3\nMap(f',Vector([2,3]))", "Vector([12,27])"),
        ("f(x)=x^2\ng=f\nf(x)=x^3\nMap(g,Vector([2]))", "Vector([4])"),
        ("f(x)=Dot(Vector([x]),Vector([x]))\nMap(f,Vector([2]))", "Vector([4])"),
    ],
)
def test_scalar_calculus_transformations_and_mapping_preserve_containers(
    source: str, expected: str
) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("f(v)=v[1]\nf(Vector([4,8]))", "4"),
        ("f(x)=[x,x^2]\nf(3)", "[3,9]"),
        ("f(v)=v.+1\nf(Vector([2,3]))", "Vector([3,4])"),
        ("f(v)=v@v\nf(Vector([2,3]))", "13"),
        ("f(v)=Total(v)\nf(Vector([2,3]))", "5"),
        ("g(v)=Dot(v,v)\nf(v)=g(v)\ng(v)=Total(v)\nf(Vector([2,3]))", "13"),
        ("a=Vector([1,2])\nf(v)=Dot(v,a)\na=Vector([9,9])\nf(Vector([3,4]))", "11"),
        ("f(t)=Vector([t,t^2])\ng=f'\nf(t)=Vector([t^3])\ng(3)", "Vector([1,6])"),
        ("f(t)=Vector([t,t^3])\nf''(2)", "Vector([0,12])"),
        ("f(x,y)=Vector([x,y])\nf(y,1)", "Vector([y,1])"),
        ("g(t,v)=Diff(Dot(v,Vector([t,t^2])),t)\ng(2,Vector([t,1]))", "t+4"),
        ("f(v,k)=v[k]\nf([Vector([4,8])],1)", "Vector([4,8])"),
        ("f(v)=v.^2\nf(3)", "9"),
        ("f(t)=Matrix([[t,t^2]])\nf'(3)", "Matrix([[1,6]])"),
        ("f(t)=[t,t^2]\nf'(3)", "[1,6]"),
        ("f(t)=Vector([a*t])\na=9\nf(2)", "Vector([2*a])"),
        ("f(x,y)=Vector([Diff(x*y,x)])\nf(y,x)", "Vector([x])"),
    ],
)
def test_structured_functions_capture_snapshots_and_specialize_actual_values(
    source: str, expected: str
) -> None:
    assert _value(source) == _value(expected)


@pytest.mark.parametrize(
    "source",
    [
        "At([Integrate(x^x+y,x,0,1)],y=x)",
        "f(y)=Vector([Integrate(x^x+y,x,0,1)])\nf(x)",
        "f(y)=Matrix([[Integrate(x^x+y,x,0,1)]])\nf(x)",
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
        "At(Vector([Sum(k^k+x,k,1,n)]),x=k)",
        "f(x)=Vector([Sum(k^k+x,k,1,n)])\nf(k)",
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
        "Vector()",
        "Vector(1)",
        "Vector([[1]])",
        "Vector([Vector([1])])",
        "Vector(Matrix([[1]]))",
        "Matrix(1)",
        "Matrix([1])",
        "Matrix([Vector([1])])",
        "Matrix([[[1]]])",
        "Matrix(Vector([1]))",
        "[Sin]",
        "f(x)=x\n[f]",
        "[1,2]x",
        "[1,2](x)",
        "2[1,2]",
        "2([1,2])",
        "([1,2])x",
        "v=Vector([1])\nv[1]=2",
        "Vector([1])^2",
        "2/Vector([1])",
        "2@Vector([1])",
        "Matmul(2,Vector([1]))",
        "Dot(Matrix([[1]]),Vector([1]))",
        "Dot(Vector([1]),1)",
        "Asrow(Vector([]))",
        "Ascolumn(Vector([]))",
        "Shape([])",
        "Length(Matrix([[1]]))",
        "Total([1,2])",
        "Mean(1)",
        "Row(Vector([1]),1)",
        "Column(Matrix([[1]]))",
        "Sin([0])",
        "Map(Sin,1)",
        "Map(1,Vector([1]))",
        "f(x,y)=x+y\nMap(f,Vector([1]))",
        "f(x)=Vector([x])\nMap(f,Vector([1]))",
        "f(x)=x^2\nf(Vector([1]))",
        "f(v)=v.^2\nf'(Vector([1]))",
        "f(x,y)=Vector([x,y])\nf'",
        "At(Vector([x]),x=Vector([1]))",
        "At(Matrix([[x]]),x=[1])",
        "Diff(Vector([x]),Vector([x]))",
        "Solve Vector([x])=0 for x",
        "f(v)=missing(Vector([1]))",
        "f(v)=Vector([f(v)])",
        "f(v)=Dot(v,v)\nf(Vector([1]),Vector([2]))",
        "Linsolve(Matrix([[1,2]]),Vector([1]))",
        "Linsolve(Matrix([[1]]),Vector([1,2]))",
        "Linsolve(Matrix([[1]]),Matrix([[1],[2]]))",
        "Linsolve(Matrix([[1]]),1)",
        "Vector([1,2])./Vector([1,0])",
        "Tan(Vector([0,pi/2]))",
    ],
)
def test_invalid_kinds_deferred_features_and_undefined_leaves_return_errors(
    source: str,
) -> None:
    assert _error(source).error.suggestion


@pytest.mark.parametrize(
    "name",
    "Vector Matrix Dot Matmul Transpose Conjugate Asrow Ascolumn Row Column Linsolve Total Mean Length Shape Map".split(),
)
def test_new_names_are_reserved_for_values_functions_and_parameters(name: str) -> None:
    for source in (f"{name}=1", f"{name}(x)=x", f"f({name})={name}"):
        assert _error(source).error.suggestion


@pytest.mark.parametrize(
    "name",
    "Vector Matrix Dot Matmul Transpose Conjugate Asrow Ascolumn Row Column Linsolve Total Mean Length Shape Map".split(),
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
            "Vector([1])*Vector([2])",
            "Operator * is ambiguous for two vectors.",
            "Use Dot(u,v) for a scalar product or u .* v for elementwise multiplication.",
            "*",
        ),
        (
            "Vector([1])+Vector([1,2])",
            "Operator + requires equal shapes or a scalar; got (1,) and (2,).",
            "Use .+ for singleton expansion, or Asrow/Ascolumn to choose an orientation.",
            "+",
        ),
        (
            "Matrix([[1,2]]).*Vector([1,2])",
            "Cannot broadcast shapes (1, 2) and (2,): ranks 2 and 1 differ.",
            "Use Asrow or Ascolumn explicitly; broadcasting never inserts an axis.",
            ".*",
        ),
        (
            "Matrix([[1,2],[3,4]]).+Matrix([[1,2,3],[4,5,6]])",
            "Cannot broadcast shapes (2, 2) and (2, 3): axis 2 has lengths 2 and 3.",
            "At each axis, lengths must be equal or one must be 1.",
            ".+",
        ),
        (
            "Matrix([[1,2]])@Vector([1])",
            "Cannot multiply shapes (1, 2) and (1,): inner dimensions 2 and 1 differ.",
            "Matrix multiplication requires left columns to equal right rows. Use .* for an elementwise product if intended.",
            "@",
        ),
        (
            "Dot(Vector([1]),Vector([1,2]))",
            "Cannot take dot product of vectors of lengths 1 and 2.",
            "Use vectors with equal lengths; dot does not flatten matrices.",
            "Dot",
        ),
        (
            "[1]+2",
            "Operation + does not accept a list.",
            "Convert scalar lists with Vector(...) or rectangular rows with Matrix(...).",
            "+",
        ),
        (
            "Vector([1])[0]",
            "Index 0 is out of bounds for axis 1 of length 1.",
            "Indices start at 1; use an integer from 1 to 1.",
            "0",
        ),
        (
            "Matrix([[1]])[1,2]",
            "Index 2 is out of bounds for axis 2 of length 1.",
            "Use an integer from 1 to 1 for axis 2.",
            "2",
        ),
        (
            "Vector([])[1]",
            "Index 1 is out of bounds for axis 1 of length 0.",
            "This axis is empty and has no valid indices.",
            "1",
        ),
        (
            "Matrix([[1,2],[3]])",
            "Matrix row 2 has length 1; expected 2.",
            "Give every matrix row the same number of entries.",
            "[3]",
        ),
        (
            "Mean(Vector([]))",
            "Cannot take the mean of an empty vector.",
            "Provide at least one entry.",
            "Mean",
        ),
        (
            "Matrix([])",
            "A matrix must have at least one row and one column.",
            "Use a nonempty rectangular list of scalar rows.",
            "Matrix",
        ),
        (
            "Linsolve(Matrix([[1,2],[2,4]]),Vector([1,2]))",
            "Linear system has no unique solution.",
            "Use an invertible square matrix; least-squares and parametric solutions require separate operations.",
            "Linsolve",
        ),
        (
            "Linsolve(Matrix([[x,0],[0,1]]),Vector([1,2]))",
            "Cannot establish a unique solution: matrix invertibility depends on symbols.",
            "Substitute values or provide a matrix with provably nonzero determinant.",
            "Linsolve",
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
        ("Approx(1)", "1.00000000000000"),
        ("1/2", "1/2"),
        ("i", "I"),
        ("k", "k"),
        ("[1]", "list"),
    ],
)
def test_index_type_errors_anchor_the_full_evaluated_index(
    index: str, rendered: str
) -> None:
    source = f"Vector([1,2])[{index}]"
    error = _error(source).error
    start = len("Vector([1,2])[") + 1
    assert error.message == f"Index must be a concrete exact integer; got {rendered}."
    assert (
        error.suggestion
        == "Use an integer index, such as 1; approximate and symbolic indices are not accepted."
    )
    assert (error.column, error.end_column) == (start, start + len(index))


@pytest.mark.parametrize(
    ("source", "shape", "count", "brackets"),
    [
        ("Vector([1,2])[1,2]", "(2,)", 2, "[1,2]"),
        ("Matrix([[1,2]])[1]", "(1, 2)", 1, "[1]"),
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
        ("Vector([1,2])[-1]", -1, 1, 2),
        ("[1,2][3]", 3, 1, 2),
        ("Row(Matrix([[1]]),0)", 0, 1, 1),
        ("Column(Matrix([[1]]),2)", 2, 2, 1),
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
    error = _error(f"Matrix([[0,0]]){operator}Vector([0,0])").error
    assert (
        error.message
        == "Cannot broadcast shapes (1, 2) and (2,): ranks 2 and 1 differ."
    )
    error = _error(
        f"Matrix([[0,0],[0,0]]){operator}Matrix([[0,0,0],[0,0,0],[0,0,0]])"
    ).error
    assert (
        error.message
        == "Cannot broadcast shapes (2, 2) and (3, 3): axis 1 has lengths 2 and 3."
    )


def test_empty_matrix_rows_and_scalar_indexing_have_exact_diagnostics() -> None:
    error = _error("Matrix([[]])").error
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
        error.suggestion == "Use individual 1-based indices, Row(A,i), or Column(A,j)."
    )
    assert (error.column, error.end_column) == (start, start + len(marker))


def test_shape_failures_label_complete_original_operands() -> None:
    source = "\t(Matrix([[1,2]])) @ Vector([1]) # trailing text"
    error = _error(source).error
    assert [
        (item.label, item.span.start.column, item.span.end.column)
        for item in error.related
    ] == [
        ("Left operand", 2, 19),
        ("Right operand", 22, 33),
    ]


def test_matmul_call_errors_anchor_callee_and_keep_full_arguments() -> None:
    source = "\tMatmul(Matrix([[1,2]]), Vector([1]))"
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
    ) == ("Left operand", "Matrix([[1,2]])")
    assert (
        right.label,
        source[right.span.start.column - 1 : right.span.end.column - 1],
    ) == ("Right operand", "Vector([1])")


def test_indirect_ragged_matrix_anchors_argument_and_stored_function_anchors_current_call() -> (
    None
):
    session = Session()
    _value("rows=[[1,2],[3]]", session)
    error = _error("Matrix(rows)", session).error
    assert (error.column, error.end_column) == (8, 12)
    assert not isinstance(session.evaluate("f(v)=Dot(v,v)", line=4), ErrorResult)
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
    saved = _value("a=Vector([1,x])", session)
    assert isinstance(saved, VectorValue)
    with pytest.raises(FrozenInstanceError):
        saved.entries = ()  # type: ignore[misc]
    assert _value("At(a,x=2)", session) == _value("Vector([1,2])")
    for bad in (
        "a=Vector([1])*Vector([2])",
        "a=Matrix([[1],[2,3]])",
        "At(a,x=Vector([1]))",
    ):
        _error(bad, session)
        assert _value("a", session) == saved
    _value("f(v)=Dot(v,v)", session)
    function = _value("g=f", session)
    assert isinstance(function, FunctionValue)
    _error("f(v)=missing(Vector([1]))", session)
    assert _value("f(Vector([2,3]))", session) == _value("13")
    _value("a=Vector([9,9])", session)
    assert saved.entries == (_value("1"), _value("x"))


@pytest.mark.parametrize("operator", [".+", "@"])
def test_output_allocation_limit_preflights_small_broadcast_inputs(
    operator: str,
) -> None:
    session = Session()
    _value("r=Matrix([[" + ",".join(["1"] * 317) + "]])", session)
    error = _error(f"Transpose(r){operator}r", session).error
    assert error.message == "Structured result has 100489 entries; the limit is 100000."
    assert (
        error.suggestion
        == "Use smaller shapes; this exact-math engine bounds structured allocations."
    )


def test_constructor_and_direct_list_limits_are_checked() -> None:
    session = Session()
    _value("r=[" + ",".join(["1"] * 317) + "]", session)
    error = _error("Matrix([" + ",".join(["r"] * 317) + "])", session).error
    assert error.message == "Structured result has 100489 entries; the limit is 100000."
    error = _error("[" + ",".join(["0"] * 100001) + "]").error
    assert error.message == "Structured result has 100001 entries; the limit is 100000."


def test_numeric_structure_limit_is_inclusive() -> None:
    session = Session()
    _value("r=[" + ",".join(["0"] * 500) + "]", session)
    value = _value("Matrix([" + ",".join(["r"] * 200) + "])", session)
    assert isinstance(value, MatrixValue) and value.shape == (200, 500)


def test_language_values_expose_kinds_shapes_and_free_symbols() -> None:
    value = _value("[Vector([x]),Matrix([[y,i]]),[]]")
    assert isinstance(value, ListValue)
    assert value.free_symbols == frozenset({"x", "y"})
    vector, matrix, empty = value.items
    assert isinstance(vector, VectorValue) and vector.shape == (1,)
    assert isinstance(matrix, MatrixValue) and matrix.shape == (1, 2)
    assert isinstance(empty, ListValue) and empty.items == ()
    assert all(isinstance(entry, ScalarValue) for entry in matrix.rows[0])
