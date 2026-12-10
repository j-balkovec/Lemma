"""Derive presentation snapshots from mathematical values."""

import re

import sympy as sp
from sympy.printing.str import StrPrinter

from .ast import (
    AssumingExpr,
    Binary,
    BooleanLiteral,
    Call,
    Comparison,
    Derivative,
    Expr,
    FunctionReference,
    Group,
    Index,
    Integral,
    Limit,
    ListLiteral,
    Logical,
    LogicalNot,
    Name,
    Negative,
    Number,
    OperationExpr,
    PiecewiseExpr,
    Position,
    RootBracket,
    Substitute,
    Summation,
    Transform,
    VectorDerivative,
)
from .errors import fail
from .quantities import unit_text
from .results import MathResult
from .values import (
    BooleanValue,
    CaseSplitValue,
    ConditionalValue,
    DomainAssumption,
    EigenvaluesValue,
    FunctionTemplate,
    FunctionValue,
    ListValue,
    MatrixValue,
    QuantityValue,
    ScalarValue,
    SolutionPoint,
    SolutionSetValue,
    Value,
    VectorValue,
)


class _LemmaPrinter(StrPrinter):  # type: ignore[misc]
    """Print supported scalar expressions using Lemma input spellings."""

    def _print_Pow(self, expr: sp.Expr, rational: bool = False) -> str:
        return (
            str(super()._print_Pow(expr, rational=rational))
            .replace("**", "^")
            .replace("sqrt(", "Sqrt(")
        )

    def _print_Function(self, expr: sp.Expr) -> str:
        names = {
            "sin": "Sin",
            "cos": "Cos",
            "tan": "Tan",
            "asin": "Asin",
            "acos": "Acos",
            "atan": "Atan",
            "exp": "Exp",
            "log": "Ln",
            "Abs": "Abs",
        }
        return (
            str(names.get(expr.func.__name__, expr.func.__name__))
            + "("
            + str(self.stringify(expr.args, ", "))
            + ")"
        )

    def _print_Symbol(self, expr: sp.Expr) -> str:
        name = str(super()._print_Symbol(expr))
        if re.fullmatch(r"C[0-9]+", name):
            # Integration constants display as C₁; C₁ lexes back to C1.
            return "C" + name[1:].translate(_SUBSCRIPTS)
        return name

    def _print_Exp1(self, expr: sp.Expr) -> str:
        return "e"

    def _print_ImaginaryUnit(self, expr: sp.Expr) -> str:
        return "i"

    def _print_Infinity(self, expr: sp.Expr) -> str:
        return "infinity"

    def _print_NegativeInfinity(self, expr: sp.Expr) -> str:
        return "-infinity"

    def _print_Float(self, expr: sp.Expr) -> str:
        digits = sp.core.evalf.prec_to_dps(expr._prec)
        if digits != 15:
            value = sp.Rational(expr)
            exact = f"{value.p}/{value.q}" if value.q != 1 else f"{value.p}"
            return f"Approx({exact}, {digits})"
        try:
            decimal = repr(float(expr))
            if sp.Rational(decimal).evalf() == expr:
                return f"Approx({decimal})"
        except (OverflowError, TypeError, ValueError):
            pass
        value = sp.Rational(expr)
        return f"Approx({value.p}/{value.q})" if value.q != 1 else f"Approx({value.p})"

    def _print_Relational(self, expr: sp.Basic) -> str:
        operator = "==" if expr.rel_op == "==" else expr.rel_op
        return f"{self._print(expr.lhs)} {operator} {self._print(expr.rhs)}"

    def _print_And(self, expr: sp.Basic) -> str:
        return " and ".join(f"({self._print(arg)})" for arg in expr.args)

    def _print_Or(self, expr: sp.Basic) -> str:
        return " or ".join(f"({self._print(arg)})" for arg in expr.args)

    def _print_Not(self, expr: sp.Basic) -> str:
        return f"not ({self._print(expr.args[0])})"

    def _print_Derivative(self, expr: sp.Basic) -> str:
        variables = ", ".join(
            self._print(variable) + (f", {count}" if count != 1 else "")
            for variable, count in expr.variable_count
        )
        return f"Diff({self._print(expr.expr)}, {variables})"

    def _print_Integral(self, expr: sp.Basic) -> str:
        return self._bound_form("Integrate", expr)

    def _print_Sum(self, expr: sp.Basic) -> str:
        return self._bound_form("Sum", expr)

    def _print_Limit(self, expr: sp.Basic) -> str:
        expression, variable, point = expr.args[:3]
        return f"Limit({self._print(expression)}, {self._print(variable)}, {self._print(point)})"

    def _bound_form(self, name: str, expr: sp.Basic) -> str:
        """Print an unevaluated binder in Lemma call syntax, innermost first."""
        text = str(self._print(expr.function))
        for limit in expr.limits:
            arguments = [text, self._print(limit[0])]
            arguments.extend(self._print(bound) for bound in limit[1:])
            text = f"{name}(" + ", ".join(arguments) + ")"
        return text

    def _print_Piecewise(self, expr: sp.Basic) -> str:
        args = []
        for value, condition in expr.args:
            args.append(self._print(value))
            if condition is not sp.true:
                args.append(self._print(condition))
        return "Piecewise(" + ", ".join(args) + ")"


_SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def _text(expression: sp.Basic) -> str:
    return str(_LemmaPrinter().doprint(_readable_binders(expression)))


def _readable_binders(expression: sp.Basic) -> sp.Basic:
    """Give hygienic integration and summation variables fresh readable names."""
    if not expression.has(sp.Integral, sp.Sum):
        return expression

    def rename(node: sp.Basic) -> sp.Basic:
        taken = {str(symbol) for symbol in node.free_symbols}
        replacements = {}
        for limit in node.limits:
            variable = limit[0]
            if len(limit) == 1:
                continue  # an indefinite integral's variable is free
            spelling = (
                variable.name
                if variable.name.isidentifier() and not variable.name.startswith("_")
                else "t"
            )
            candidate, suffix = spelling, 1
            while candidate in taken:
                candidate, suffix = f"{spelling}{suffix}", suffix + 1
            taken.add(candidate)
            replacements[variable] = sp.Symbol(candidate)
        return node.xreplace(replacements)

    return expression.replace(
        lambda node: isinstance(node, (sp.Integral, sp.Sum)), rename
    )


def condition_text(condition: sp.Basic) -> str:
    """Spell an explicit predicate in Lemma input syntax."""
    return _text(condition)


def _fact_latex(fact: DomainAssumption) -> str:
    if fact.property == "nonzero":
        return str(sp.latex(sp.Ne(*fact._nonzero_sides(), evaluate=False)))
    if fact.property == "positive":
        return rf"{sp.latex(fact._expression)} > 0"
    if fact.property == "negative":
        return rf"{sp.latex(fact._expression)} < 0"
    if fact.property != "predicate":
        return rf"\operatorname{{{fact.property}}}\left({sp.latex(fact._expression)}\right)"
    latex = str(sp.latex(fact._expression))
    if fact.otherwise is not None:
        region = (
            ""
            if fact.otherwise.region is None
            else r"\ " + str(sp.latex(fact.otherwise.region))
        )
        latex += rf"\ \left(\text{{{fact.otherwise.statement}}}{region}\right)"
    return latex


def render_value(
    value: Value, position: Position, name: str | None = None
) -> MathResult:
    """Render and validate a value before its definition is committed."""
    match value:
        case ConditionalValue(payload, facts):
            payload_presentation = render_value(payload, position)
            text = ", ".join(fact.text for fact in facts)
            latex = ", ".join(_fact_latex(fact) for fact in facts)
            condition_latex = (
                rf"\begin{{gathered}}{payload_presentation.latex}\\"
                rf"\text{{where }} {latex}\end{{gathered}}"
                if isinstance(payload, (VectorValue, MatrixValue))
                else rf"{payload_presentation.latex}\quad\text{{where }} {latex}"
            )
            return _container(
                f"{payload_presentation.text} where {text}",
                condition_latex,
                name,
            )
        case CaseSplitValue(branches, shared):
            branch_results = tuple(
                (render_value(branch.value, position), branch.condition)
                for branch in branches
            )
            # Shared requirements are shown with each branch's own condition.
            shared_text = "".join(f"{fact.text}, " for fact in shared)
            shared_latex = "".join(f"{_fact_latex(fact)}, " for fact in shared)
            return _container(
                "; ".join(
                    f"{answer.text} where {shared_text}{condition_text(condition)}"
                    for answer, condition in branch_results
                ),
                r"\begin{cases} "
                + r" \\ ".join(
                    rf"{answer.latex} & \text{{if }} {shared_latex}"
                    rf"{sp.latex(condition)}"
                    for answer, condition in branch_results
                )
                + r" \end{cases}",
                name,
            )
        case BooleanValue(expression):
            truth = value.truth
            if truth is not None:
                text = "true" if truth else "false"
                return _container(text, rf"\mathrm{{{text}}}", name)
            return _container(_text(expression), str(sp.latex(expression)), name)
        case EigenvaluesValue(items):
            pairs = []
            for item in items:
                assert isinstance(item, ListValue) and len(item.items) == 2
                eigenvalue = render_value(item.items[0], position)
                multiplicity = render_value(item.items[1], position)
                pairs.append((eigenvalue, multiplicity))
            # Simple eigenvalues are the norm; only repeated ones show a count.
            return _container(
                ", ".join(
                    f"λ{str(index).translate(_SUBSCRIPTS)} = {value.text}"
                    + ("" if count.text == "1" else f" (multiplicity {count.text})")
                    for index, (value, count) in enumerate(pairs, 1)
                ),
                r",\quad ".join(
                    rf"\lambda_{{{index}}} = {value.latex}"
                    + (
                        ""
                        if count.text == "1"
                        else rf"\ (\text{{multiplicity }} {count.latex})"
                    )
                    for index, (value, count) in enumerate(pairs, 1)
                ),
                name,
            )
        case ListValue(items):
            rendered = tuple(render_value(item, position) for item in items)
            return _container(
                "[" + ", ".join(item.text for item in rendered) + "]",
                r"\left[" + ", ".join(item.latex for item in rendered) + r"\right]",
                name,
            )
        case VectorValue(entries):
            rendered = tuple(render_value(entry, position) for entry in entries)
            return _container(
                "Vector([" + ", ".join(entry.text for entry in rendered) + "])",
                r"\left[" + ", ".join(entry.latex for entry in rendered) + r"\right]",
                name,
            )
        case MatrixValue(rows):
            rendered_rows = tuple(
                tuple(render_value(entry, position) for entry in row) for row in rows
            )
            text = (
                "Matrix(["
                + ", ".join(
                    "[" + ", ".join(entry.text for entry in row) + "]"
                    for row in rendered_rows
                )
                + "])"
            )
            latex = str(
                sp.latex(
                    sp.ImmutableMatrix(
                        [[entry._expression for entry in row] for row in rows]
                    )
                )
            )
            return _container(text, latex, name)
        case QuantityValue(magnitude, dimensions):
            units = unit_text(dimensions)
            latex_units = r"\,".join(
                rf"\mathrm{{{unit}}}" + ("" if power == 1 else rf"^{{{power}}}")
                for unit, power in zip(
                    ("meter", "kilogram", "second"), dimensions, strict=True
                )
                if power
            )
            return _container(
                f"Quantity({_text(magnitude)}, {units})",
                rf"{sp.latex(magnitude)}\,{latex_units}",
                name,
            )
        case ScalarValue(expression):
            _validate(expression, position)
            text, latex = _text(expression), sp.latex(_readable_binders(expression))
            if name is not None:
                return MathResult(f"{name} = {text}", f"{_name(name)} = {latex}")
            return MathResult(text, latex)
        case FunctionValue(parameters, body, requirements, origin) if (
            origin is not None
        ):
            answer = render_value(
                FunctionValue(parameters, body, requirements),
                position,
                name or origin.function,
            )
            return MathResult(
                answer.text,
                r",\quad ".join(
                    _ode_latex(item, origin.function) for item in origin._problem
                )
                + r" \;\Longrightarrow\; "
                + answer.latex,
            )
        case FunctionValue(parameters, body, requirements) if requirements:
            plain = render_value(FunctionValue(parameters, body), position, name)
            return MathResult(
                plain.text + " where " + ", ".join(fact.text for fact in requirements),
                plain.latex
                + r"\quad\text{where } "
                + ", ".join(_fact_latex(fact) for fact in requirements),
            )
        case FunctionValue(parameters, body):
            arguments = ", ".join(parameters)
            latex_arguments = ", ".join(_name(parameter) for parameter in parameters)
            if isinstance(body, FunctionTemplate):
                source = body.source
                for variable in body.derivatives:
                    source = f"Diff({source},{variable})"
                text = f"({arguments}) -> {source}"
                try:
                    rendered_body = _template_expression(body.expression)
                    for variable in body.derivatives:
                        rendered_body = rf"\operatorname{{diff}}\left({rendered_body}, {_name(variable)}\right)"
                except (RecursionError, TypeError, ValueError):
                    rendered_body = _literal_source(source)
                latex = rf"\left({latex_arguments}\right) \mapsto {rendered_body}"
                if name is not None:
                    text = f"{name}({arguments}) = {source}"
                    latex = rf"{_function_name(name)}\left({latex_arguments}\right) = {rendered_body}"
                return MathResult(text, latex)
            _validate(body, position)
            if name is not None:
                return MathResult(
                    f"{name}({arguments}) = {_text(body)}",
                    rf"{_name(name)}{{\left({latex_arguments} \right)}} = {sp.latex(body)}",
                )
            return MathResult(
                f"({arguments}) -> {_text(body)}",
                rf"\left({latex_arguments}\right) \mapsto {sp.latex(body)}",
            )
        case SolutionPoint(variables, values, requirements):
            rendered_values = tuple(render_value(item, position) for item in values)
            text = (
                "{"
                + ", ".join(
                    f"{variable} = {item.text}"
                    for variable, item in zip(variables, rendered_values, strict=True)
                )
                + "}"
            )
            latex = (
                r"\left\{"
                + ", ".join(
                    f"{_name(variable)} = {item.latex}"
                    for variable, item in zip(variables, rendered_values, strict=True)
                )
                + r"\right\}"
            )
            return _labeled(text, latex, requirements, name)
        case SolutionSetValue(variables, points, requirements):
            if not points:
                return _labeled(
                    "no solution", r"\text{no solution}", requirements, name
                )
            if len(variables) == 1:
                rendered = tuple(render_value(point[0], position) for point in points)
                return _labeled(
                    ", ".join(f"{variables[0]} = {item.text}" for item in rendered),
                    r", \quad ".join(
                        f"{_name(variables[0])} = {item.latex}" for item in rendered
                    ),
                    requirements,
                    name,
                )
            parts = tuple(
                render_value(SolutionPoint(variables, point), position)
                for point in points
            )
            return _labeled(
                ", ".join(part.text for part in parts),
                r",\quad ".join(part.latex for part in parts),
                requirements,
                name,
            )
    raise AssertionError(f"Unhandled value: {value!r}")


def _labeled(
    text: str,
    latex: str,
    requirements: tuple[DomainAssumption, ...],
    name: str | None,
) -> MathResult:
    """Label a display that already contains = with name: instead of name =."""
    if requirements:
        text += " where " + ", ".join(fact.text for fact in requirements)
        latex += r"\quad\text{where } " + ", ".join(
            _fact_latex(fact) for fact in requirements
        )
    if name is None:
        return MathResult(text, latex)
    return MathResult(f"{name}: {text}", rf"{_name(name)}\colon\ {latex}")


def _ode_latex(expression: sp.Basic, function: str) -> str:
    """Typeset an ODE or initial condition with prime notation for the unknown."""
    names: dict[sp.Symbol, str] = {}
    replacements: dict[sp.Basic, sp.Symbol] = {}

    def placeholder(order: int, point: sp.Basic) -> sp.Symbol:
        symbol = sp.Dummy(f"p{len(names)}")
        primes = "^{" + r"\prime" * order + "}" if order else ""
        names[symbol] = (
            rf"{_function_name(function)}{primes}\left({sp.latex(point)}\right)"
        )
        return symbol

    for item in expression.atoms(sp.Subs):
        replacements[item] = placeholder(item.args[0].derivative_count, item.args[2][0])
    for item in expression.atoms(sp.Derivative):
        if item not in replacements:
            replacements[item] = placeholder(item.derivative_count, item.variables[0])
    for item in expression.atoms(sp.core.function.AppliedUndef):
        replacements.setdefault(item, placeholder(0, item.args[0]))
    ordered = sorted(
        replacements.items(), key=lambda pair: -sp.count_ops(pair[0], visual=False)
    )
    shown = expression
    for original, symbol in ordered:
        shown = shown.xreplace({original: symbol})
    return str(sp.latex(shown, symbol_names=names))


def _container(text: str, latex: str, name: str | None) -> MathResult:
    return (
        MathResult(text, latex)
        if name is None
        else MathResult(f"{name} = {text}", f"{_name(name)} = {latex}")
    )


def _name(name: str) -> str:
    return str(sp.latex(sp.Symbol(name)))


def _function_name(name: str) -> str:
    conventional = {
        "Sin": r"\sin",
        "Cos": r"\cos",
        "Tan": r"\tan",
        "Asin": r"\arcsin",
        "Acos": r"\arccos",
        "Atan": r"\arctan",
        "Exp": r"\exp",
        "Ln": r"\ln",
        "Log": r"\log",
    }
    if name in conventional:
        return conventional[name]
    if name in {
        "Vector",
        "Matrix",
        "Dot",
        "Transpose",
        "Conjugate",
        "AsRow",
        "AsColumn",
        "Row",
        "Column",
        "LinSolve",
        "Total",
        "Mean",
        "Length",
        "Shape",
        "Map",
    }:
        name = name.lower()
    if len(name) == 1:
        return _name(name)
    return r"\operatorname{" + name.replace("_", r"\_") + "}"


def _literal_source(source: str) -> str:
    escaped = "".join(
        {
            "\\": r"\textbackslash{}",
            "{": r"\{",
            "}": r"\}",
            "_": r"\_",
            "#": r"\#",
            "%": r"\%",
            "&": r"\&",
            "$": r"\$",
            "^": r"\^{}",
            "~": r"\~{}",
        }.get(char, char)
        for char in source
    )
    return r"\texttt{" + escaped + "}"


def _template_expression(node: Expr) -> str:
    """Typeset stored syntax without evaluating deferred function bodies."""
    match node:
        case Number(text, _):
            mantissa, separator, exponent = text.lower().partition("e")
            return (
                rf"{mantissa} \times 10^{{{exponent.lstrip(chr(43))}}}"
                if separator
                else text
            )
        case Name(name, _):
            return _name(name)
        case BooleanLiteral(value, _):
            return r"\mathrm{true}" if value else r"\mathrm{false}"
        case Group(operand, _):
            return rf"\left({_template_expression(operand)}\right)"
        case Negative(operand, _):
            return "-" + _template_child(operand)
        case Binary(operator, left, right, _):
            a, b = _template_child(left), _template_child(right)
            if operator == "/":
                return rf"\frac{{{_template_expression(left)}}}{{{_template_expression(right)}}}"
            if operator == "^":
                return rf"{a}^{{{_template_expression(right)}}}"
            symbol = {
                "*": r"\cdot",
                "@": r"\mathbin{@}",
                ".+": r"\mathbin{.+}",
                ".-": r"\mathbin{.-}",
                ".*": r"\mathbin{.*}",
                "./": r"\mathbin{./}",
                ".^": r"\mathbin{.^}",
            }.get(operator, operator)
            return f"{a} {symbol} {b}"
        case Comparison(operator, left, right, _):
            symbol = {"==": "=", "!=": r"\ne", "<=": r"\le", ">=": r"\ge"}.get(
                operator, operator
            )
            return (
                f"{_template_expression(left)} {symbol} {_template_expression(right)}"
            )
        case Logical(operator, left, right, _):
            symbol = r"\land" if operator == "and" else r"\lor"
            return (
                f"{_template_expression(left)} {symbol} {_template_expression(right)}"
            )
        case LogicalNot(operand, _):
            return r"\neg " + _template_child(operand)
        case PiecewiseExpr(branches, fallback, _):
            rows = [
                f"{_template_expression(value)} & {_template_expression(condition)}"
                for value, condition in branches
            ]
            rows.append(_template_expression(fallback) + r" & \text{otherwise}")
            return r"\begin{cases} " + r" \\ ".join(rows) + r" \end{cases}"
        case Call(name, call_arguments, primes, _, _):
            suffix = "^{" + r"\prime" * primes + "}" if primes else ""
            return (
                _function_name(name)
                + suffix
                + r"\left("
                + ", ".join(_template_expression(arg) for arg in call_arguments)
                + r"\right)"
            )
        case FunctionReference(name, primes, _):
            return _function_name(name) + (
                "^{" + r"\prime" * primes + "}" if primes else ""
            )
        case ListLiteral(elements, _):
            return (
                r"\left["
                + ", ".join(_template_expression(item) for item in elements)
                + r"\right]"
            )
        case Index(base, indices, _):
            return (
                _template_child(base)
                + "_{"
                + ", ".join(_template_expression(index) for index in indices)
                + "}"
            )
        case Substitute(expression, bindings, _):
            rendered_arguments = [
                _template_expression(expression),
                *[
                    f"{_name(binding.target.name)} = {_template_expression(binding.expression)}"
                    for binding in bindings
                ],
            ]
            return (
                r"\operatorname{at}\left(" + ", ".join(rendered_arguments) + r"\right)"
            )
        case AssumingExpr(expression, declarations, _):
            rendered_arguments = [
                _template_expression(expression),
                *[
                    rf"\operatorname{{{item.property}}}\left({_name(item.target.name)}\right)"
                    for item in declarations
                ],
            ]
            return (
                r"\operatorname{assuming}\left("
                + ", ".join(rendered_arguments)
                + r"\right)"
            )
        case OperationExpr(operation, _):
            if isinstance(operation, VectorDerivative):
                return (
                    rf"\operatorname{{{operation.kind}}}\left("
                    + _template_expression(operation.expression)
                    + r", \left["
                    + ", ".join(
                        _name(variable.name) for variable in operation.variables
                    )
                    + r"\right]\right)"
                )
            if isinstance(operation, Transform):
                name, arguments = operation.operation, [operation.expression]
                if operation.precision is not None:
                    arguments.append(
                        Number(str(operation.precision), operation.expression.position)
                    )
            elif isinstance(operation, Derivative):
                name, arguments = "diff", [operation.expression, operation.variable]
            elif isinstance(operation, Integral):
                name, arguments = (
                    "integrate",
                    [operation.expression, operation.variable],
                )
                if operation.bounds is not None:
                    arguments += [operation.bounds.lower, operation.bounds.upper]
            elif isinstance(operation, Limit):
                name, arguments = (
                    "limit",
                    [operation.expression, operation.variable, operation.point],
                )
            elif isinstance(operation, Summation):
                name, arguments = (
                    "sum",
                    [
                        operation.expression,
                        operation.variable,
                        operation.bounds.lower,
                        operation.bounds.upper,
                    ],
                )
            elif isinstance(operation, RootBracket):
                name, arguments = (
                    "RootBracket",
                    [
                        operation.expression,
                        operation.variable,
                        operation.bounds.lower,
                        operation.bounds.upper,
                        Number(str(operation.steps), operation.expression.position),
                    ],
                )
            else:
                raise TypeError("Unsupported template operation")
            return (
                rf"\operatorname{{{name}}}\left("
                + ", ".join(_template_expression(arg) for arg in arguments)
                + r"\right)"
            )
    raise TypeError("Unsupported template expression")


def _template_child(node: Expr) -> str:
    rendered = _template_expression(node)
    return (
        rf"\left({rendered}\right)"
        if isinstance(node, (Binary, Comparison, Logical))
        else rendered
    )


def _validate(expression: sp.Expr, position: Position) -> None:
    if expression.has(sp.nan, sp.zoo):
        fail(
            "The result is undefined.",
            position,
            "Check the function domain and remove undefined arithmetic.",
        )
