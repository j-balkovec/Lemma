# 0018: Begin numerical roots with exact rational brackets

Status: implemented for the bounded v0.15 slice.

The first numerical-root workflow uses exact bisection on a restricted
rational-coefficient polynomial rather than a floating-point root solver.
It returns a standard Lemma list containing an estimate, residual and bracket,
so no new public runtime value type or dependency is required. The bracket is
certified by exact sign tests and polynomial continuity; it does not claim the
root is unique or certify convergence for arbitrary functions. Inputs that do
not satisfy the narrow contract are rejected. This is a first numerical-methods
slice, not a substitute for the planned accuracy/status metadata and general
numerical evaluator.

The operation requires a new locally bound AST form, specified in v0.15.
The existing worker deadline remains responsible for interrupting expensive
calculations; syntactic degree, literal and iteration budgets limit work.
