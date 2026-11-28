# Scoped assumptions in v0.6

Use `assuming` when a calculation needs an explicit domain. The result keeps
unknown requirements alongside its value, so a later substitution can check them.
The [v0.6 specification](../../kernel/specs/v0.6.md) owns exact rules.

## Simplify under a domain

```text
sqrt(x^2)                          # sqrt(x**2): x is unrestricted
assuming(sqrt(x^2),real(x))         # Abs(x) where real(x)
assuming(sqrt(x^2),positive(x))     # x where positive(x)
assuming(sqrt(x^2),negative(x))     # -x where negative(x)
assuming(sqrt(x^2),integer(x))      # Abs(x) where integer(x)
```

Supported properties are finite real, strictly positive/negative finite real,
and exact integer. Infinities do not satisfy them. Approximate `N(2)` is not
silently certified as an exact integer; an unknown requirement stays visible.

The property spellings are contextual inside declarations. A user function
`positive(x)=x>0` remains valid elsewhere. Only `assuming` is newly reserved.
Write one bare name per declaration; arbitrary inequalities are not assumptions
in this packet. Up to 32 declarations per scope and 128 distinct retained facts
are allowed. Contradictory or known-false requirements return located errors.

## Keep requirements through later calculations

```text
a=assuming(x/x,positive(x))
a                                 # 1 where positive(x)
a-a                               # 0 where positive(x)
at(a,x=2)                         # 1
at(a-a,x=0)                       # error: positive(0) is false
at(a,x=y)                         # 1 where positive(y)
```

Arithmetic, comparisons, Boolean logic, scalar built-ins, transforms and ordinary
function calls retain the requirements of evaluated operands. Inactive syntax
keeps its existing short-circuit behavior. Unknown piecewise branches conservatively
combine the requirements of every retained branch.

`at` substitutes into payloads and fact subjects simultaneously. True facts
discharge, false facts error, and undecided facts remain visible. Replacements
can themselves be conditional scalars; their requirements are preserved too.

```text
root(t)=assuming(sqrt(t^2),positive(t))
root(3)                           # 3
root(-3)                          # assumption violation
root(y)                           # y where positive(y)
```

Functions and aliases capture immutable values and requirements. A later assignment
does not change a stored result. Temporary assumed symbols are restored to their
original identities on scope exit. No process-global assumption context is used.

Local calculus/sum/substitution binders keep their lexical shadowing rules:
`assuming(integrate(sqrt(x^2),x,-1,1),positive(x))` is `1 where positive(x)`.
The integral's local x ranges over its specified bounds; the outer positive fact
does not rewrite that bound integrand. This is separate from future conditional
calculus and integration over restricted domains.

## Plot a conditional curve

```text
plot(root(x),x,-2,2)
plot(assuming(x/x,positive(x)))
```

Only samples satisfying every requirement are included. The positive half-domain
remains explicit in the summary and warnings. Guard dependencies participate in
variable inference even if the scalar payload is constant. Integer-domain line
plots are rejected until discrete plotting has its own specification.

Export the [example program](../../kernel/examples/assumptions.txt) from `kernel/`:

```sh
uv sync --python 3.12 --extra plotting
uv run --extra plotting python -m lemma_host examples/assumptions.txt --output assumptions.svg
```

Sampling is finite and retains unknown coverage; it does not certify continuity.
See the [plotting guide](plotting.md) for host behavior and deadlines.

![Positive-domain square-root curve exported through the host](../examples/assumptions-preview.png)

The [SVG export](../examples/assumptions.svg) preserves the vector graph.

## Python inspection

```python
from lemma_math import ConditionalValue, Session, ValueResult

result = Session().evaluate("assuming(x/x,positive(x))")
assert isinstance(result, ValueResult)
assert isinstance(result.value, ConditionalValue)
assert result.value.free_symbols == frozenset({"x"})
assert result.value.assumptions[0].property == "positive"
assert result.value.assumptions[0].text == "positive(x)"
```

The payload is in `.value`; requirements are immutable DomainAssumption values.
Backend subjects remain private. Existing `eval_line` and `run` still return the
same outer display/error result types.

## Limits and next decisions

Conditional collections, indexing, structured operations, calculus, sums and
equations return explicit errors. Establish all requirements with concrete
substitution first, or use ordinary unconditional inputs. A scope also cannot
wrap a function, collection, solution or entire plot; scope the scalar curve.

This retains explicit `assuming` facts. It does not reconstruct every historical
domain hole from unwrapped algebra, infer all contradictory inequalities, or change
v0.5's captured-CAS substitution order. Piecewise boundary calculus remains deferred.
[ADR 0007](../decisions/0007-scoped-assumptions.md) records why later solver/result
types must preserve these conditions. Complete S2 remains in progress.
