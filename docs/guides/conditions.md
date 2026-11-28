# Conditions and piecewise functions in v0.5

Use comparisons to make predicates, and explicit conditions to choose scalar
branches. [v0.5](../../kernel/specs/v0.5.md) implements the first S2 slice; scoped
assumptions, sets, modules and general solution objects remain future work.

## Compare and combine

```text
1/3 < 1/2                 # true
i == sqrt(-1)             # true
positive(x)=x>0
positive(-2)              # false
inside(x)=x>=-1 and x<=1
inside(0)                 # true
not 2<3                   # false
```

Equality uses `==`; `=` keeps its existing role in definitions, `at` bindings and
`solve x^2=4 for x`. Comparisons bind below arithmetic, then `not`, `and`, `or`.
Write `0<x and x<1`; chained comparisons are rejected.

An unresolved comparison stays a predicate. It never becomes false merely because
the backend cannot decide it. `false and ...` and `true or ...` skip the right
operand. Numeric values do not coerce to booleans: `not 1` and `true+1` are errors.
Ordered comparisons require real operands; `i<0` errors, while complex equality
is valid. Formal `x<0` does not make x globally real.

## Guard a calculation

```text
safe(x)=piecewise(1/x,x!=0,0)
safe(0)                   # 0; the inactive reciprocal is skipped
safe(2)                   # 1/2
absval(x)=piecewise(-x,x<0,x)
clip(x)=piecewise(-1,x < -1,1,x > 1,x)
clip(3)                   # 1
clip(1/2)                 # 1/2
plot(clip(x),x,-3,3)
```

Arguments alternate value and condition; the last argument is a required fallback.
The first true branch wins. Unknown branches stay symbolic, so their expressions
must be valid; `piecewise(1/0,x>0,0)` errors. Up to 64 branch pairs are supported.
Branch values are scalars. Predicate values can be bound or passed to template
functions such as `invert(p)=not p`, but cannot enter numeric collections/plots.

Functions capture current bindings and callees. Later redefinitions do not change
an existing function or alias. Concrete function calls evaluate conditions before
their selected values. Undefined callees are still rejected when a template is
defined, even in a currently inactive branch.

Export the [complete example](../../kernel/examples/conditions.txt) from `kernel/`:

```sh
uv sync --python 3.12 --extra plotting
uv run --extra plotting python -m lemma_host examples/conditions.txt --output conditions.svg
```

The sampler splits discovered polynomial switch points and branch poles, reports
unknown coverage and keeps existing budgets. Isolated values exactly at a switch
need not appear in the graph; evaluate the function there. See the
[plotting guide](plotting.md) for host deadlines, exports and general limitations.

![Clipped function exported through the existing host](../examples/conditions-preview.png)

The [SVG export](../examples/conditions.svg) preserves the vector graph.

## Inspect truth from Python

```python
from lemma_math import BooleanValue, Session, ValueResult

result = Session().evaluate("x>0")
assert isinstance(result, ValueResult)
assert isinstance(result.value, BooleanValue)
assert result.value.truth is None
assert result.value.free_symbols == frozenset({"x"})
```

`truth` is True, False or None. Display results remain text/math/error values;
literal text is `true`/`false`. Symbolic predicates use SymPy text/LaTeX spelling.

## Limits that matter

Calculus and sums on remaining symbolic Piecewise expressions are deferred.
For example, differentiating a ReLU branch at zero must not report an ordinary
derivative where none exists. Work with an explicitly smooth branch for now.
This restriction also applies to backend-generated Piecewise inputs. Transforms,
numeric calls, ordinary arithmetic and substitution remain supported.

`at` performs simultaneous substitution into an already constructed symbolic
value. It does not replay source branch order: after
`p=piecewise(1,x>0,2,y>0,3)`, `at(p,x=1,y=i)` rejects the retained nonreal ordering.
The corresponding function call with `(1,i)` skips the later condition and returns
1. Prefer concrete template calls for guarded calculations.

Simplification can also discard domain restrictions. For example,
`at(x<0 or x>=0,x=i)` is true after the predicate has simplified to true;
calling `f(x)=x<0 or x>=0` with i still encounters an invalid ordered comparison.
Explicit [v0.6 assumption scopes](assumptions.md) now retain declared requirements
through simplification. Ordinary unwrapped v0.5 values keep the behavior above;
complete domain inference remains future work.

Newly reserved names are `true`, `false`, `not`, `and`, `or`, `piecewise`; rename
older bindings using them. No new dependencies or Python execution are introduced.
