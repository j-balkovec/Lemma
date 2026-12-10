# Diagnostics

Errors are returned with a one-based line and column, a message, and a suggested repair. Where a range is available, the end is exclusive; structured errors may include related operand or function-body spans. Definitions that fail do not commit, and execution continues on later lines. Braces below stand for runtime values in messages; consult the returned suggestion for the exact case.

For example, an undefined name used as a call needs a function definition;
an incorrect argument count needs the signature shown in the relevant reference
section; invalid shapes need compatible dimensions or explicit orientation;
and an assumption violation requires different values or a different scope.
The editor's parse-only worker can additionally report `This line is too deeply
nested.`: split that line into smaller expressions. Worker startup, request
limits and timeouts are host errors described in the [VS Code guide](../guides/vscode.md), not language diagnostics.

## Assumptions

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Assumption violated: {fact.text}.` | [Checking retained assumptions](../../kernel/lemma_math/assumptions.py#L39) | Use values satisfying every retained assumption, or choose a different scope. |
| `Contradictory assumptions.` | [Checking retained assumptions](../../kernel/lemma_math/assumptions.py#L50) | A value cannot be both strictly positive and strictly negative. |
| `Too many retained assumptions; the limit is 128.` | [Checking retained assumptions](../../kernel/lemma_math/assumptions.py#L58) | Split the calculation into smaller scopes or establish some requirements with exact values. |
| `Conditional collections are not supported yet.` | [Retaining assumption requirements](../../kernel/lemma_math/assumptions.py#L87) | Use conditional scalar results, or substitute values that establish their requirements first. |
| `Contradictory assumptions.` | [Combining assumption declarations](../../kernel/lemma_math/assumptions.py#L165) | Use compatible real, sign and integer facts. |

## Conditions

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Calculus of piecewise expressions is not supported yet.` | [Applying calculus to piecewise data](../../kernel/lemma_math/conditions.py#L79) | Evaluate a branch at a concrete input, or work with a smooth branch; boundary-aware calculus needs a separate specification. |
| `Ordered comparisons require real operands.` | [Ordering non-real values](../../kernel/lemma_math/conditions.py#L88) | Use real-valued operands, or == and != for complex equality. |

## Diagnostics

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Index must be a concrete exact integer; got {value}.` | [Using a non-exact index](../../kernel/lemma_math/diagnostics.py#L117) | Use an integer index, such as 1; approximate and symbolic indices are not accepted. |
| `Index {index} is out of bounds for axis {axis} of length {length}.` | [Indexing outside an axis](../../kernel/lemma_math/diagnostics.py#L133) | Use an integer in the reported one-based range; an empty axis has no valid indices. |
| `Expected {rank} indices for shape {shape}; got {count}.` | [Indexing with the wrong rank](../../kernel/lemma_math/diagnostics.py#L149) | Use one index for rank one or row and column for rank two. |
| `Matrix row {row} has length {actual}; expected {expected}.` | [Constructing a ragged matrix](../../kernel/lemma_math/diagnostics.py#L159) | Give every matrix row the same number of entries. |
| `Invalid arguments for {name}.` | [Checking operation arguments](../../kernel/lemma_math/diagnostics.py#L169) | Use {signature}. |
| `Structured result has {count} entries; the limit is 100000.` | [Allocating a structured result](../../kernel/lemma_math/diagnostics.py#L180) | Use smaller shapes; this exact-math engine bounds structured allocations. |
| `Operation {operation} does not accept a list.` | [Using a list in numeric arithmetic](../../kernel/lemma_math/diagnostics.py#L191) | Convert scalar lists with Vector(...) or rectangular rows with Matrix(...). |

## Evaluator

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `{name.name!r} is reserved.` | [Defining a reserved name](../../kernel/lemma_math/evaluator.py#L74) | Choose a different name; built-in names and constants are reserved. |
| `A derivative function requires a defined function.` | [Evaluating a value](../../kernel/lemma_math/evaluator.py#L194) | Define {name}(x) first, then use {name}' or {name}'(x). |
| `This operation does not support conditional values yet.` | [Expecting a mathematical value](../../kernel/lemma_math/evaluator.py#L258) | Substitute values satisfying all requirements first, or use a supported scalar operation. |
| `A Boolean value cannot be used as a mathematical operand.` | [Expecting a mathematical value](../../kernel/lemma_math/evaluator.py#L265) | Use predicates as conditions; use scalar expressions for arithmetic and collections. |
| `A function cannot be used as a scalar.` | [Expecting a mathematical value](../../kernel/lemma_math/evaluator.py#L273) | Call {name}(x), or store the function with g = {name}. |
| `A Boolean condition is required.` | [Expecting a predicate](../../kernel/lemma_math/evaluator.py#L284) | Use true, false, or a comparison such as x>0. |
| `A Boolean value cannot be used as a mathematical operand.` | [Expecting a mathematical operand](../../kernel/lemma_math/evaluator.py#L304) | Use predicates as conditions; use scalar expressions for arithmetic and collections. |
| `A scalar expression is required.` | [Expecting a scalar operand](../../kernel/lemma_math/evaluator.py#L317) | Use a scalar value; this argument cannot be a collection. |
| `A Boolean condition is required.` | [Expecting a Boolean condition](../../kernel/lemma_math/evaluator.py#L330) | Use true, false, or a comparison such as x>0. |
| `Assumption scopes require a scalar or Boolean result.` | [Evaluating an assumption scope](../../kernel/lemma_math/evaluator.py#L359) | Put the scope on individual scalar expressions, not a collection or function. |
| `A scalar expression is required.` | [Expecting a scalar expression](../../kernel/lemma_math/evaluator.py#L413) | Use a scalar value; this argument cannot be a collection. |
| `Piecewise needs branches and a fallback.` | [Resolving a name](../../kernel/lemma_math/evaluator.py#L423) | Use Piecewise(value, condition, fallback). |
| `A joined name is ambiguous with existing definitions.` | [Resolving a name](../../kernel/lemma_math/evaluator.py#L446) | Write {left} {right} for multiplication, or define {node.name} explicitly. |
| `Primes on structured built-ins are not supported.` | [Resolving a function call](../../kernel/lemma_math/evaluator.py#L455) | Define f(t) with a scalar parameter, then use f'(t). |
| `{node.name!r} is not a defined function.` | [Resolving a function call](../../kernel/lemma_math/evaluator.py#L503) | For multiplication write {node.name} {node.argument_source} or {node.name}*{node.argument_source}; otherwise define the function first. |
| `Incorrect number of function arguments.` | [Calling a function](../../kernel/lemma_math/evaluator.py#L531) | Call {node.name} with {len(function.parameters)} argument(s). |
| `A Boolean function cannot be differentiated.` | [Evaluating a structured or conditional function](../../kernel/lemma_math/evaluator.py#L585) | Differentiate a scalar-valued function instead. |
| `Calculus of conditional values is not supported yet.` | [Evaluating a structured or conditional function](../../kernel/lemma_math/evaluator.py#L593) | Establish the requirements first, or differentiate an unconditional smooth expression. |
| `Primes on a multi-variable function are ambiguous.` | [Differentiating a function](../../kernel/lemma_math/evaluator.py#L694) | Use d/dx f(x,y) for a partial derivative. |
| `The expression is undefined.` | [Validating an evaluated expression](../../kernel/lemma_math/evaluator.py#L737) | Check the function domain and remove undefined arithmetic. |

## Forms

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Invalid assuming form.` | [Parsing a mathematical form](../../kernel/lemma_math/forms.py#L36) | Use Assuming(expr, real(x), positive(y), ...) with 1 to 32 declarations and no primes. |
| `Invalid assumption declaration.` | [Parsing a mathematical form](../../kernel/lemma_math/forms.py#L51) | Use real(x), positive(x), negative(x), or integer(x) with one bare name. |
| `Invalid piecewise form.` | [Parsing a mathematical form](../../kernel/lemma_math/forms.py#L67) | Use Piecewise(value, condition, ..., fallback) without primes. |
| `A piecewise expression has too many branches; the limit is 64.` | [Parsing a mathematical form](../../kernel/lemma_math/forms.py#L77) | Split the calculation into smaller named functions. |
| `A mathematical form cannot be differentiated with primes.` | [Parsing a mathematical form](../../kernel/lemma_math/forms.py#L92) | Use Diff(expr,x) around the completed expression. |
| `Incorrect number of arguments for {call.name}.` | [Checking a form's argument count](../../kernel/lemma_math/forms.py#L139) | Use {call.name} with {counts} {'argument' if expected == (1,) else 'arguments'}.{hint} |
| `A calculus variable must be a bare name.` | [Checking a calculus variable](../../kernel/lemma_math/forms.py#L149) | Use a variable name such as x, rather than a value or expression. |

## Lexer

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Invalid source line.` | [Tokenizing an input line](../../kernel/lemma_math/lexer.py#L85) | Use a one-based line number, starting at 1. |
| `Expected a single input line.` | [Tokenizing an input line](../../kernel/lemma_math/lexer.py#L92) | Pass one line to eval_line; use Session.run for a complete document. |
| `Unexpected character {source[offset]!r}.` | [Reading an input character](../../kernel/lemma_math/lexer.py#L143) | Use supported ASCII syntax or one of the documented pasted aliases. |

## Operations

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Invalid summation bound.` | [Evaluating calculus or a transform](../../kernel/lemma_math/operations.py#L49) | Use an integer, a symbolic integer bound, or infinity. |
| `Reversed summation bounds are not specified.` | [Evaluating calculus or a transform](../../kernel/lemma_math/operations.py#L55) | Use increasing bounds; reversed-sum conventions need a spec decision. |
| `The limit point depends on the approach variable.` | [Evaluating calculus or a transform](../../kernel/lemma_math/operations.py#L66) | Use a bound independent of the approach variable, such as 0 or a. |
| `The limit does not converge.` | [Parsing or evaluating a limit](../../kernel/lemma_math/operations.py#L111) | This expression does not converge; check the function or choose another approach point. |
| `A two-sided limit could not be established.` | [Parsing or evaluating a limit](../../kernel/lemma_math/operations.py#L120) | The left and right limits disagree or cannot be matched; one-sided syntax needs a spec decision. |
| `A case split cannot be an entry of a collection.` | [Mapping calculus over a collection](../../kernel/lemma_math/operations.py#L117) | Apply the operation to a single scalar, or substitute parameter values first. |
| `The result depends on the sign of a parameter.` | [Evaluating a limit or integral](../../kernel/lemma_math/operations.py#L137) | Declare the sign, for example Assuming(Limit(Exp(-a*x),x,infinity), positive(a)). |
| `This operation could not be evaluated exactly.` | [Evaluating a limit or integral](../../kernel/lemma_math/operations.py#L143) | Try a simpler expression, or substitute concrete parameter values first. |

## Multivariable derivatives

| Message | Cause/context | Repair |
| --- | --- | --- |
| `A derivative order must be a positive integer literal after a variable.` | [Lowering Diff](../../kernel/lemma_math/forms.py) | Write the order right after its variable, such as Diff(f, x, 2). |
| `Derivative order is limited to 64.` | [Lowering Diff](../../kernel/lemma_math/forms.py) | Use a smaller total order. |
| `Expected a list of variable names.` | [Lowering Gradient, Hessian or Jacobian](../../kernel/lemma_math/forms.py) | Use a bracketed list of 1 to 16 names, such as [x, y]. |
| `Repeated variable in the list.` | [Lowering Gradient, Hessian or Jacobian](../../kernel/lemma_math/forms.py) | List each variable once, such as [x, y]. |
| `Gradient requires a scalar expression.` | [Evaluating Gradient or Hessian](../../kernel/lemma_math/operations.py) | Use Jacobian for vector-valued expressions, or pass one scalar expression. |
| `Jacobian requires a flat list or vector of scalar components.` | [Evaluating Jacobian](../../kernel/lemma_math/operations.py) | Write Jacobian([F1, F2], [x, y]) or pass a vector-valued expression. |

## Systems

Systems are solved only when the full exact solution set is certified ([v0.11](../specs/v0.11.md)).

| Message | Cause/context | Repair |
| --- | --- | --- |
| `A system needs its variables.` | [Parsing Solve](../../kernel/lemma_math/parser.py) | Name the variables: Solve eq1, eq2 for [x, y]. |
| `Repeated solve variable.` | [Solving a system](../../kernel/lemma_math/systems.py) | List each variable once: Solve eq1, eq2 for [x, y]. |
| `A system is limited to 16 equations and 8 variables.` | [Solving a system](../../kernel/lemma_math/systems.py) | Split the problem into smaller systems. |
| `Systems need exact coefficients.` | [Solving a system](../../kernel/lemma_math/systems.py) | Replace decimal approximations with exact fractions. |
| `Systems with parameters are not supported yet: {names}.` | [Solving a system](../../kernel/lemma_math/systems.py) | Substitute numbers for the parameters, or add them to the variable list. |
| `Only polynomial or rational systems with rational coefficients are supported.` | [Solving a system](../../kernel/lemma_math/systems.py) | Rewrite the equations as polynomials in the variables; transcendental systems need a separate specification. |
| `The system has infinitely many solutions.` | [Solving a system](../../kernel/lemma_math/systems.py) | Add independent equations, or solve for fewer variables. |
| `Could not find every solution exactly.` | [Certifying a solution set](../../kernel/lemma_math/systems.py) | Lemma returns complete exact solution sets only; roots without a closed form in radicals are not supported. |
| `The system is too large to solve exactly.` | [Counting distinct solutions](../../kernel/lemma_math/systems.py) | Reduce the degree or the number of variables. |
| `Whether a solution is {property} could not be decided.` | [Applying a solve declaration](../../kernel/lemma_math/systems.py) | Remove the declaration to see every solution. |

## Differential equations

`DSolve` returns verified explicit closed forms only ([v0.11](../specs/v0.11.md)).

| Message | Cause/context | Repair |
| --- | --- | --- |
| `DSolve needs exactly one differential equation.` | [Classifying DSolve equations](../../kernel/lemma_math/odes.py) | Write one ODE, then initial conditions such as y(0) = 1. |
| `The equation has no derivative of the unknown function.` | [Classifying DSolve equations](../../kernel/lemma_math/odes.py) | Use y' or y'' in the differential equation. |
| `In the differential equation, {y} applies only to {t}.` | [Reading the unknown function](../../kernel/lemma_math/odes.py) | Write y(t) or y; put conditions such as y(0) = 1 after a comma. |
| `Only linear ODEs are supported.` | [Checking the equation](../../kernel/lemma_math/odes.py) | Write an equation linear in the unknown and its derivatives. |
| `An initial value cannot mention the unknown function.` | [Reading initial conditions](../../kernel/lemma_math/odes.py) | Give a value such as y(0) = 1. |
| `An initial condition needs a point free of {t}.` | [Reading initial conditions](../../kernel/lemma_math/odes.py) | Write a fixed point, such as y(0) = 1. |
| `Repeated initial condition.` | [Reading initial conditions](../../kernel/lemma_math/odes.py) | Give each initial value once. |
| `No closed-form solution was found.` | [Solving the ODE](../../kernel/lemma_math/odes.py) | Lemma solves ODEs exactly only; numerical ODE solving is out of scope. |
| `The solution needs special functions ({names}).` | [Checking the solution](../../kernel/lemma_math/odes.py) | Lemma represents elementary closed forms only. |
| `The solution could not be verified.` | [Verifying the solution](../../kernel/lemma_math/odes.py) | Lemma returns only solutions that provably satisfy the equation and its conditions. |
| `The unknown function and its variable need different names.` | [Reading DSolve](../../kernel/lemma_math/odes.py) | Write the unknown as y(t). |

## Quantities

The supported exact quantity and unit subset is described in
[v0.17](../specs/v0.17.md); unsupported consumers reject units rather than
discarding them.

| Diagnostic | How to proceed |
| --- | --- |
| `Quantity dimensions do not match.` | Add like dimensions or convert to a unit with matching dimensions. |
| `Unknown or invalid unit expression.` | Use the supported contextual unit words and multiplicative unit syntax. |
| `Invalid unit exponent.` or `Invalid quantity exponent.` | Use a literal unit exponent or exact quantity exponent between -16 and 16. |
| `A quantity requires an exact rational scalar.` | Use an unconditional exact rational scalar. |
| `This operation does not support quantities.` | Use supported dimensional arithmetic or explicitly extract a magnitude with `InUnit`. |
| `Quantity dimension exceeds the exponent limit.` | Keep each resulting dimension exponent between -16 and 16. |
| `Quantity magnitude exceeds the size limit.` | Use smaller exact rational values. |

## Sampled integration

`Trapz` integrates a stated piecewise-linear interpolation model; it does not
estimate error against an unknown underlying function. See [v0.16](../specs/v0.16.md).

| Diagnostic | How to proceed |
| --- | --- |
| `Invalid sampled integration shape.` | Use equal-length vectors with at least two samples, within the allocation limit. |
| `Sampled integration requires exact rational entries.` | Supply real rational coordinates and values without symbolic or approximate entries. |
| `Sample coordinates must be strictly increasing.` | Sort paired samples by distinct, increasing coordinates. |
| `Sampled integration input exceeds the rational size limit.` | Use fewer samples or smaller exact rational values. |

## Root bracketing

`RootBracket` accepts only the bounded exact-polynomial and rational-interval
subset in [v0.15](../specs/v0.15.md). A sign-changing bracket certifies at least
one root, not uniqueness.

| Diagnostic | How to proceed |
| --- | --- |
| `RootBracket requires a bounded rational polynomial.` | Use only the local variable and supported rational-polynomial syntax within the degree and resource limits. |
| `RootBracket requires direct rational bounds.` | Use direct expressions of numeric literals, not bindings or calls. |
| `RootBracket requires exact rational bounds.` | Use finite, exact rational endpoints without retained requirements. |
| `Invalid root bracket.` | Put the lower endpoint strictly below the upper endpoint. |
| `Root bracket does not change sign.` | Select endpoints with opposite polynomial signs or an endpoint that is exactly a root. |
| `Invalid root-bracketing step count.` | Supply a literal integer from 1 through 128. |

## v0.12 syntax traps

Spellings that used to be read silently as products or names are located errors ([v0.12](../specs/v0.12.md)).

| Message | Cause/context | Repair |
| --- | --- | --- |
| `'{word}' is not a command.` | [A lowercase command word followed by an operand](../../kernel/lemma_math/pratt.py) | Did you mean the capitalized command? Use * for a product with a variable of that name. |
| `'where' is not input syntax.` | [Reading a name](../../kernel/lemma_math/pratt.py) | To state a condition use Assuming(expr, positive(x)) or Piecewise(value, condition, fallback). |
| `'**' is not an operator.` | [Lexing](../../kernel/lemma_math/lexer.py) | Use ^ for powers, such as x^2. |
| `This hybrid form was removed in v0.12.` | [Parsing a statement](../../kernel/lemma_math/parser.py) | Write Integrate(f, x) or Integrate f dx; Sum(f, k, 1, 3) or Sum f, k = 1..3. |
| `'{word}' is a declaration word.` | [Reading a name or call](../../kernel/lemma_math/pratt.py) | Write real(x) inside Assuming(...) or a variable list; choose another name. |
| `'{name}' is not a Lemma name.` | [Reading a reserved lookalike](../../kernel/lemma_math/pratt.py) | Did you mean the canonical spelling, such as pi or true? |
| `This is an equation, not a definition.` | [Parsing or committing a definition](../../kernel/lemma_math/parser.py) | Use == to compare, or Solve lhs = rhs for x to solve. |
| `An equation needs = or ==.` | [Reading a Solve or DSolve equation](../../kernel/lemma_math/parser.py) | Solve equations, not inequalities: write lhs = rhs or lhs == rhs. |
| `Inside a call, an equation is written with ==.` | [Reading call arguments](../../kernel/lemma_math/pratt.py) | Write lhs == rhs, as in Solve(x^2 == 4, x); = only binds names in definitions and At. |
| `An equation argument is written lhs == rhs.` | [Lowering Solve or DSolve calls](../../kernel/lemma_math/forms.py) | Use == for each equation, such as x^2 == 4. |
| `Expected a variable, a declaration or a list.` | [Lowering Solve variables](../../kernel/lemma_math/forms.py) | Write x, real(x), or [x, real(y)]. |
| `Several variables are written as a list.` | [Parsing the Solve for clause](../../kernel/lemma_math/parser.py) | Write for [x, y]. |
| `DSolve needs the unknown as its last argument.` | [Lowering DSolve calls](../../kernel/lemma_math/forms.py) | Write DSolve(ode, y(0) == 1, y(t)). |
| `Solve needs at least one equation.` | [Lowering Solve calls](../../kernel/lemma_math/forms.py) | Write Solve(x^2 == 4, x). |
| `A solution set takes one index.` | [Indexing a solution set](../../kernel/lemma_math/evaluator.py) | Write points[1] for the first solution. |
| `A solution set is not a mathematical value.` | [Using a solution set as a value](../../kernel/lemma_math/evaluator.py) | Index it, as in points[1], and pass a solution to At(expr, points[1]). |
| `A solution is a set of bindings, not a mathematical value.` | [Using a solution as a value](../../kernel/lemma_math/evaluator.py) | Substitute it with At(expr, solution), or index a coordinate. |
| `At expects name=value bindings or one solution.` | [Substituting with At](../../kernel/lemma_math/evaluator.py) | Write bindings such as x=2, or pass one solution such as points[1]. |
| `An equation carries a requirement on a solve variable.` | [Solving](../../kernel/lemma_math/systems.py) | Solve the unconditional equation; restrict with a declaration such as positive(x). |
| `The solution needs functions Lemma cannot write ({names}).` | [Solving](../../kernel/lemma_math/systems.py) | Lemma writes solutions with its own functions only. |
| `* multiplies by a scalar only.` | [Multiplying two arrays](../../kernel/lemma_math/structured.py) | Use @ for the matrix product, Dot(u, v) or .* for vectors. |
| `Matrix powers are limited to \|n\| <= 1000.` | [Raising a matrix to a power](../../kernel/lemma_math/structured_linalg.py) | Use a smaller exponent. |
| `Log needs a base.` | [Calling Log](../../kernel/lemma_math/evaluator.py) | Write Ln(x) for the natural logarithm, or Log(x, b) for base b. |
| `At binding {x} does not occur in the expression.` | [Substituting with At](../../kernel/lemma_math/evaluator.py) | Bind only variables of the expression; check the spelling. |

## Calculus results

SymPy conditional answers become Lemma values ([v0.11](../specs/v0.11.md)); these errors replace raw backend text.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `The operation does not converge.` | [An oscillating integral or sum](../../kernel/lemma_math/calculus.py#L50) | The value oscillates; check the bounds or the expression. |
| `The result has several convergence cases.` | [Translating a conditional answer](../../kernel/lemma_math/calculus.py#L79) | Declare parameter signs with Assuming(...) so a single case applies. |
| `The result's conditions cannot be stated in Lemma.` | [Translating a backend condition](../../kernel/lemma_math/calculus.py#L213) | Declare parameter properties with Assuming(..., positive(a)) or substitute values first. |
| `This operation does not accept a case split.` | [Using a case split outside At](../../kernel/lemma_math/evaluator.py#L737) | Select a branch first with At(value, name=number); a case split is never resolved implicitly. |
| `No case applies after substitution.` | [Selecting a case-split branch](../../kernel/lemma_math/assumptions.py#L272) | Substitute values that satisfy one of the case conditions. |
| `A conditional substitution cannot refine a case split.` | [Selecting a case-split branch](../../kernel/lemma_math/evaluator.py#L678) | Substitute values without their own requirements, or select a branch first. |
| `{node.name} supports a symbolic matrix only when it is square, polynomial in exactly one parameter, and has a determinant affine in that parameter.` | [Splitting a symbolic `Rank` or `NullSpace`](../../kernel/lemma_math/structured_linalg.py#L225) | Substitute exact values for the parameters with At(...) first. |

## Parser

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Invalid function parameters.` | [Parsing a definition](../../kernel/lemma_math/parser.py#L109) | Use a function head such as f(x,y) with distinct parameter names. |
| `Repeated function parameter.` | [Parsing a definition](../../kernel/lemma_math/parser.py#L115) | Give every parameter a distinct name, such as f(x,y). |
| `Invalid left side of definition.` | [Parsing a definition](../../kernel/lemma_math/parser.py#L126) | Use a = expr or f(x) = expr; for equations use Solve lhs = rhs for x. |
| `Missing integration differential.` | [Parsing an integral](../../kernel/lemma_math/parser.py#L144) | Write an expression followed by dx or d variable. |
| `Invalid derivative variable.` | [Parsing a derivative](../../kernel/lemma_math/parser.py#L202) | Use a variable: d/dx expr, or d/d velocity expr for a multi-letter name. |
| `Derivative order syntax is not specified.` | [Parsing derivative-order notation](../../kernel/lemma_math/parser.py#L214) | Use d/dx expr for now; higher-order and mixed derivative syntax needs a spec decision. |
| `Ambiguous limit bound.` | [Parsing or evaluating a limit](../../kernel/lemma_math/parser.py#L244) | Put compound bounds in parentheses: Limit x->(a+1) expr; one-sided syntax is not specified. |
| `The limit bound and body run together.` | [Parsing or evaluating a limit](../../kernel/lemma_math/parser.py#L250) | Separate the bound and body with a space: Limit x->0 Sin(x). |
| `Ambiguous differential name.` | [Parsing an integration variable](../../kernel/lemma_math/parser.py#L287) | Write d {last.text} for that name, or d {last.text[1:]} with a space. |

## Pratt

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Expected {text!r}.` | [Expecting a syntax token](../../kernel/lemma_math/pratt.py#L63) | Supply the expected token; follow the specific suggestion returned by the parser. |
| `Unexpected input after expression.` | [Finishing a statement](../../kernel/lemma_math/pratt.py#L68) | Write one statement per line; check parentheses and operators. |
| `Expected a variable name.` | [Resolving a name](../../kernel/lemma_math/pratt.py#L100) | Supply the bare variable name requested by the calling form. |
| `Chained comparisons are not supported.` | [Parsing an expression](../../kernel/lemma_math/pratt.py#L117) | Combine comparisons with and, such as 0<x and x<1. |
| `Adjacent numbers are ambiguous.` | [Parsing an expression](../../kernel/lemma_math/pratt.py#L159) | Check the decimal spelling, or separate numeric factors with an explicit *. |
| `Ambiguous multiplication after division.` | [Parsing an expression](../../kernel/lemma_math/pratt.py#L169) | Use parentheses or an explicit *: (1/2)*x or 1/(2*x). |
| `List literals are not implicit multiplication operands.` | [Parsing an expression](../../kernel/lemma_math/pratt.py#L176) | Use an explicit operator and convert scalar lists with Vector(...) or Matrix(...). |
| `Expected an expression.` | [Parsing the start of an expression](../../kernel/lemma_math/pratt.py#L207) | Add the missing operand, for example x^2. |
| `A command cannot be used as an expression.` | [Parsing the start of an expression](../../kernel/lemma_math/pratt.py#L237) | Write each command on its own line, or use forms such as Diff(expr,x) and Approx(expr). |
| `Nested derivative syntax is not specified.` | [Parsing the start of an expression](../../kernel/lemma_math/pratt.py#L243) | Use one d/dx command; higher-order and mixed derivatives need a spec decision. |
| `Expected an expression.` | [Parsing the start of an expression](../../kernel/lemma_math/pratt.py#L249) | Add an operand; unary + is unsupported, so write x^2 rather than x^+2. |
| `Substitution cannot be differentiated with primes.` | [Parsing a name or call](../../kernel/lemma_math/pratt.py#L264) | Use Diff(At(expr,x=value),x) around the completed expression. |
| `Index ranges are not supported in v0.3.` | [Parsing an index range](../../kernel/lemma_math/pratt.py#L337) | Use individual 1-based indices, Row(A,i), or Column(A,j). |
| `Repeated substitution target.` | [Parsing substitution bindings](../../kernel/lemma_math/pratt.py#L361) | Use distinct target names; replacements are simultaneous. |

## Rendering

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `The result is undefined.` | [Rendering an undefined result](../../kernel/lemma_math/rendering.py#L135) | Check the function domain and remove undefined arithmetic. |

## Session

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `The equation is an identity.` | [Solving an equation](../../kernel/lemma_math/session.py#L169) | An identity holds for every value; write an equation that constrains the variable. |
| `The solve variable is ambiguous.` | [Solving an equation](../../kernel/lemma_math/session.py#L177) | Add for x to choose a variable: Solve lhs = rhs for x. |

## Structured

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `A matrix must have at least one row and one column.` | [Constructing an empty matrix](../../kernel/lemma_math/structured.py#L161) | Use a nonempty rectangular list of scalar rows. |
| `Cannot take the mean of an empty vector.` | [Reducing a collection](../../kernel/lemma_math/structured.py#L200) | Provide at least one entry. |

## Structured Arithmetic

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `The expression is undefined.` | [Validating a structured scalar](../../kernel/lemma_math/structured_arithmetic.py#L40) | Check the function domain and remove undefined arithmetic. |
| `Division by zero.` | [Evaluating scalar arithmetic](../../kernel/lemma_math/structured_arithmetic.py#L58) | Use a nonzero denominator; division by zero is undefined. |

## Structured Indexing

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `Cannot index a scalar.` | [Selecting a collection index](../../kernel/lemma_math/structured_indexing.py#L49) | Index a list, vector, or matrix. |

## Templates

The cause/context identifies the failing stage; the linked source contains the precise trigger and operand constraints.

| Message | Cause/context | Repair |
| --- | --- | --- |
| `{node.name!r} is not a defined function.` | [Defining a structured function](../../kernel/lemma_math/templates.py#L120) | Define {node.name} first, or use explicit multiplication. |

## Shape and solve variants

The following messages are selected by the shape and linear-solve diagnostic helpers. Shapes and dimensions in braces are substituted at runtime.

| Message | Cause | Repair |
| --- | --- | --- |
| `Cannot broadcast shapes {left} and {right}: ranks {left_rank} and {right_rank} differ.` | Dotted operands have different ranks. | Use `AsRow` or `AsColumn`; broadcasting never inserts an axis. |
| `Cannot broadcast shapes {left} and {right}: axis {axis} has lengths {left_length} and {right_length}.` | Corresponding axes cannot broadcast. | Make each pair equal or one. |
| `Cannot take dot product of vectors of lengths {left_length} and {right_length}.` | Vector lengths differ. | Use equal-length vectors. |
| `Operator {operation} requires equal shapes or a scalar; got {left} and {right}.` | Ordinary `+` or `-` has mismatched shapes. | Use the corresponding dotted operator for singleton expansion. |
| `Operator * is ambiguous for two vectors.` | `*` joins two vectors. | Use `dot` or `.*` explicitly. |
| `Cannot multiply shapes {left} and {right}: inner dimensions {left_inner} and {right_inner} differ.` | Matrix contraction dimensions differ. | Match inner dimensions or use `.*` for entrywise multiplication. |
| `Cannot establish a unique solution: matrix invertibility depends on symbols.` | Invertibility is undecidable. | Substitute values or provide a provably invertible matrix. |
| `Linear system has no unique solution.` | The coefficient matrix is singular. | Provide an invertible square matrix. |
| `This expression could not be evaluated.` | The backend raised an unexpected exception caught at the session boundary. | Check the expression and arguments, or try a simpler expression. |

A function-template error may be re-anchored to the call while retaining the original message and suggestion as related context. Detailed shape variants are defined in [diagnostics.py](../../kernel/lemma_math/diagnostics.py).
