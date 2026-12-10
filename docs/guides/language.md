# Getting started with Lemma

Lemma is an exact mathematical language. Write a plain-text `.lemma` file and
open it in VS Code; the [VS Code guide](vscode.md) explains installation,
Workspace Trust, running, and the Infoview. The Infoview follows your cursor and
shows the result and definitions available at that line.

Each program is evaluated from top to bottom in a fresh session. Each line is
a statement; `#` starts a comment. Results are exact unless you ask for an
approximation. Try these lines in a new file:

```lemma
1/3 + 1/2 # => 5/6
Approx(1/3) # => Approx(0.3333333333333333)
a = 3 # => a = 3
f(x) = x^2 + a*x # => f(x) = x^2 + 3*x
f(2) # => 10
Diff(f(x), x) # => 2*x + 3
Solve x^2 = 4 for x # => x = -2, x = 2
```

The first result is `5/6`, and `f(2)` is `10`. Unbound names such as `x` are
symbolic; calling an undefined function is an error. `2x` means `2*x`, but
`xy` is a single name. Function call parentheses must touch the name: write
`f(x)`, not `f (x)`. See [syntax and precedence](../reference/syntax.md).

## Definitions and scope

Definitions are evaluated in source order. A function captures the bindings
available when it is defined:

```lemma
a = 2 # => a = 2
f(x) = a*x # => f(x) = 2*x
a = 5 # => a = 5
f(3) # => 6
```

To change the captured value, put the new definition of `a` before the
definition of `f`. Editing a file makes previous results stale until the next
automatic or manual run. Built-in operations use capitalized names such as
`Sin`, `Diff`, and `Assuming`; lowercase names such as `sin` are available for
your own definitions. Names are case-sensitive.

## Algebra, calculus, and linear algebra

```lemma
Expand((x+1)^2) # => x^2 + 2*x + 1
Factor(x^2-1) # => (x - 1)*(x + 1)
At(x^2, x=3) # => 9
Integrate(x^2, x) # => x^3/3
Dot(Vector([1,2]), Vector([3,4])) # => 11
LinSolve(Matrix([[2,0],[0,1]]), Vector([4,3])) # => Vector([2, 3])
```

`Solve` has both a statement form and a composable call form. For example,
`roots = Solve(x^2 == 4, x)` binds a solution set, and `roots[1]` accesses
its first value. Neither form binds a name unless you assign its result.
Vectors and matrices are distinct from lists, and indexing starts
at 1. For signatures and limitations, see [algebra](../reference/algebra.md),
[calculus](../reference/calculus.md), and [structures](../reference/structures.md).

## Conditions and domains

Use `==` for equality in a condition and `=` for a definition or binding.
`Piecewise` chooses branches in order and requires a final fallback.
`Assuming` introduces explicit local facts and retains unresolved requirements
in its result:

```lemma
Piecewise(2, x>0, 0) # => Piecewise(2, x > 0, 0)
Assuming(Sqrt(x^2), positive(x)) # => x where x > 0
```

The second expression returns `x where x > 0`. Supported declarations
are `real`, `positive`, `negative`, and `integer`; they are contextual inside
`Assuming` and in solve-variable declarations. Some operations preserve
requirements on structured values or solution sets, while other consumers
reject them. See [logic and domains](../reference/logic-domains.md) for the
boundaries.

The [complete language reference](../reference/index.md) is the lookup for
implemented syntax, functions, diagnostics, and examples. The versioned specs
are the contracts for language behavior; older guides and plans may describe
earlier or proposed syntax.
