# Physics, quantities and numerical computing

Research date: **2026-11-27**. Status: **proposed roadmap, no implementation**.
Snapshot note: S0's six regressions and S1 plotting were completed 2026-11-28;
the [current roadmap](../roadmap.md) owns status. Physics/numerical extensions
below remain research proposals.
This supports the stages in the [roadmap](../roadmap.md); future names below are
design sketches, not accepted grammar or available functions.

## Recommendation

Build reliable scientific workflows around the existing Python/SymPy core:
symbolic model → explicit assumptions → verified solution → numerical evaluation
→ plot. Reuse established algorithms. “Hard physics” needs trustworthy domains,
units, precision and diagnostics as much as a long list of functions.
Wolfram's [equation solving](https://reference.wolfram.com/language/guide/EquationSolving.html),
[linear algebra](https://reference.wolfram.com/language/guide/MatricesAndLinearAlgebra.html)
and [physics guide](https://reference.wolfram.com/language/guide/PhysicsAndChemistryDataAndComputation.html)
are a capability map, not a compatibility promise or evidence that a general
problem can be solved automatically.

## What exists already

The [v0.3 spec](../../kernel/specs/v0.3.md) and current implementation provide:

- Exact scalar expressions, complex values, calculus and scalar `solve`.
- Explicit lists, vectors and matrices; one-based indexing; matrix multiplication,
  bilinear dot products, transpose and explicit conjugation.
- `linsolve(A,b)` for nonempty square matrices whose determinant is provably
  nonzero; vector and matrix right-hand sides retain their rank.
- Entrywise calculus, `map`, immutable captures, and shape diagnostics.
- `pi`, `e`, `i`, `inf`; `N(expr)`/`approx` at the default 15 significant digits.

Current `linsolve` rejects singular and undecidably invertible systems; it does not
return parametric families or silently choose least squares. The
[implementation](../../kernel/lemma_math/structured_linalg.py) enforces this before
calling SymPy. Keep that contract when adding separate general-system operations.
There are no quantities, physical-constant catalogue, ODE/PDE values, eigenvalue
operations or adjustable-precision language options today. L2 has six known
regressions; S0 closes those before feature work relies on their semantics.

## S2: mathematical foundations before broad solver promises

Specify these together with the symbolic-programming work:

1. Relations, Boolean values, real/complex domains, intervals and finite/infinite
   sets. A relation is distinct from assignment and from a Boolean conclusion.
2. Lexically scoped assumptions with explicit capture rules; no process-global
   assumption context. An undecided predicate remains unknown, not false.
3. Piecewise expressions, boundary conventions and ordered branch selection.
4. A solution-set value representing empty, finite, parameterized, conditional
   and unevaluated results; retain the current scalar solution API compatibly.
5. Records/options, strings and namespaces before claiming options such as
   precision, method names, constants metadata or solver reports are valid syntax.
6. Explicit decimal precision and exact-to-numeric conversion policy, including
   complex inputs, cancellation, overflow and requested-but-unattainable accuracy.

SymPy assumptions use three-valued logic and cannot decide every query; their
documented limitations constrain the first supported predicates. Do not promise
arbitrary relational reasoning. [Source](https://docs.sympy.org/latest/guides/assumptions.html)
SymPy's `ConditionSet` can retain unresolved conditions rather than misreport no
solutions. That motivates a richer Lemma result type, not exposing CAS objects.
[Source](https://docs.sympy.org/latest/modules/solvers/solveset.html)

Acceptance: `sqrt(x^2)` retains its complex-domain meaning without assumptions;
under a real assumption it can become `abs(x)`, under positive assumptions `x`.
Test scope isolation, contradictory assumptions, branch boundaries, multiple roots,
excluded denominator zeros, infinite sets and incomplete solver outcomes.
Every proposed simplification must preserve its conditions and branch choices.

## S3: a bounded numerical layer

Keep exact operations exact. Introduce visibly numerical operations for roots,
quadrature, ODE initial-value problems, numerical matrix decompositions and least
squares. Add them incrementally, each with a separate supported-input contract.

| Workload | Candidate established backend | Required result contract |
| --- | --- | --- |
| Bracketed scalar root | SciPy `root_scalar` | Value, convergence flag, bracket, residual, iterations; no claim of all roots |
| Definite quadrature | SciPy `quad` | Value, error estimate, interval, warnings and evaluation limit |
| ODE initial value problem | SciPy `solve_ivp` | Trajectory/interpolant, valid interval, events, status, tolerances and evaluation counts |
| Dense numerical linear algebra | SciPy linear algebra | Rank/tolerance policy, residuals, shape and conditioning diagnostics |
| Higher precision evaluation | SymPy `evalf`; evaluate mpmath where needed | Requested precision, achieved status and explicit unsupported-operation errors |

These are dependency candidates requiring ADRs, supported-platform checks and
version pinning, not dependencies added by this research. Consult the official
[root](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.root_scalar.html),
[quadrature](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.quad.html),
[ODE](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html)
and [least-squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.lstsq.html)
contracts before specifying adapters.

Start with finite real intervals, smooth scalar functions, bracketed roots and
small nonstiff ODE systems. Specify failures for poles, discontinuities, invalid
brackets, complex samples, nonfinite output and budget exhaustion. Later add stiff
methods and events with dedicated tests; ODE “success” may mean an event ended the
run, not that the requested final time was reached. Convergence is not proof of a
root's uniqueness, a complete solution set or global trajectory accuracy.

Use float64/complex128 for an explicitly documented first SciPy adapter; this is
distinct from arbitrary-precision symbolic evaluation. Raising display digits does
not recover accuracy lost in binary floating-point computation. SymPy likewise
warns that printed precision does not model measurement uncertainty.
[Source](https://docs.sympy.org/latest/modules/evalf.html)
Tolerances need dimensional scales, absolute and relative components and a
documented failure policy. Record backend/method versions for reproducibility.

### Numerical callbacks without executing generated source

The core currently forbids running Python source. SymPy `lambdify` generates and
executes Python source, so it cannot be adopted silently even for parsed inputs.
[Source](https://docs.sympy.org/latest/modules/utilities/lambdify.html)
Begin with direct substitution/`evalf` over captured expressions, profile it, then
consider a restricted interpreter dispatching approved expression nodes to numeric
functions without `eval`, `exec`, string parsing or generated source. This is an
evaluation adapter, not a new CAS. Unknown nodes produce a located error.
Benchmark complete plot/ODE workloads before choosing the faster adapter; changing
the no-source-execution boundary would need a separate architectural decision.

## S3: extend linear algebra deliberately

Prioritize determinant/rank/nullspace, eigenvalues/eigenvectors, Hermitian adjoint,
QR/SVD, pseudoinverse and explicit least squares. Keep exact and numerical variants
distinguishable; exact rank and tolerance-based numerical rank answer different
questions. General symbolic systems should preserve parameter conditions.
Eigenvectors are not uniquely ordered, scaled or phased; test invariant subspaces,
residuals and reconstruction rather than snapshotting a chosen basis.
Repeated eigenvalues and defective matrices need explicit representation and tests.
For least squares report rank and residual even for rank-deficient inputs; define
whether the result is the minimum-norm solution and what tolerance controls rank.
SciPy documents rank thresholds and driver-dependent diagnostics, so the Lemma
contract must normalize these differences. [Source](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.lstsq.html)
Do not recommend forming matrix inverses as the ordinary way to solve systems.
Sparse matrices, iterative solvers and large allocations belong to later packages
with independent memory and iteration budgets.

## S4: quantities and physical constants

Use a first-class quantity with magnitude, dimension and display unit, not ordinary
symbols named `m` and `s`. Namespace units and constants so `c`, `h`, `g`, `m` and
`T` remain available for user variables. FUTURE sketches such as `units.meter`,
`constants.speed_of_light` and `quantity(3, units.meter)` depend on S2 namespaces;
they do not authorize dotted access or new reserved names today.

Start with multiplicative SI units and explicit conversion, then specify:

- Dimension checks for addition, equations, solver residuals and plot axes.
- Dimensionless transcendental arguments, radians/degrees and angular frequency.
- Unit behavior under derivatives/integrals and numerical nondimensionalization.
- Absolute temperature versus temperature difference; offset conversions must not
  follow ordinary multiplication rules. [Pint's documented behavior](https://pint.readthedocs.io/en/stable/user/nonmult.html)
  is a useful comparison, not a dependency decision.

Spike SymPy units against these cases first, then compare Pint only if needed;
hide either engine behind Lemma-owned values. SymPy supports dimension systems and
unit conversion, but that alone does not settle language arithmetic or diagnostics.
[Source](https://docs.sympy.org/latest/modules/physics/units/index.html)

Bake in a small, versioned, offline catalogue with canonical names, aliases, units,
source edition, exact/measured status and standard uncertainty. SI defining
constants such as the speed of light and Planck constant have exact fixed values;
measured constants must retain their published uncertainty and significant digits.
[BIPM](https://www.bipm.org/en/measurement-units/)
NIST currently publishes **2022 CODATA** at this research date.
Pin that edition; never fetch changing data during core
evaluation. [NIST](https://physics.nist.gov/cuu/Constants/)
SciPy exposes CODATA values, units and precision metadata, useful as an adapter
candidate rather than an excuse to discard provenance.
[Source](https://docs.scipy.org/doc/scipy/reference/constants.html)
Distinguish standard gravity from a measured local acceleration. Precision is
not uncertainty; automatic uncertainty propagation and correlated constants need
a later explicit specification, not an implicit promise of independent errors.

## S6: physics breadth after the shared foundations

Next: Taylor/asymptotic series, supported special functions, Fourier/Laplace
transforms, vector gradient/divergence/curl/Laplacian and symbolic ODEs. Each needs
domain conditions, coordinate conventions and transform normalization in its spec.
Explicit orthonormal Cartesian coordinates are a sensible first vector-calculus
scope; curvilinear coordinates require metric/scale-factor semantics.
Tensor calculus, reference frames, variational mechanics, constrained dynamics,
quantum operators and PDE boundary/initial-value systems belong to S6 packages.
Require index variance/contraction rules and noncommutative operator semantics
before advertising general relativity or quantum mechanics support.
For PDE numerics choose a maintained solver adapter and a narrow equation/mesh
scope; never promise automatic solution of arbitrary geometry, turbulence or
arbitrary nonlinear PDEs. Neither a CAS nor ODE integrator supplies that by itself.

## Independent acceptance workflows and release gates

These are proposed test oracles, not results already measured. Fixtures use
dimensionless/scaled parameters; physical quantities add unit checks in S4.
Do not validate an adapter solely by comparing it to the same backend call.

| Workflow | Independent oracle and proposed gate |
| --- | --- |
| Projectile motion, no drag | Closed form `y(t)=v0*t-g*t^2/2`; exact dimensions; positive impact time versus `2*v0/g`; numerical error ≤ `1e-8` on fixed scaled fixtures |
| Harmonic oscillator | `q(t)=cos(t)`, `p(t)=-sin(t)` over `[0,20]`; max state error ≤ `1e-7` and max energy drift ≤ `1e-6` at pinned tighter solver tolerances |
| Two coupled equal masses | Stiffness `[[2,-1],[-1,2]]`, identity mass; exact squared frequencies `1,3`; normalized eigen residual ≤ `1e-10`; reconstruct repeated-mode test subspaces |
| Two-level matrix model | S4: `H=diag(1,-1)`, `psi=(1,i)/sqrt(2)`; using explicit conjugation, exact norm 1, energy expectation 0 and eigenvalues ±1; general operator/Hilbert-space APIs remain S6 |
| Diffusion on a unit interval | S6: analytic mode `exp(-pi^2*t)*sin(pi*x)` with zero boundaries; verify observed refinement order and decreasing error on three meshes before accepting a PDE adapter |
| Particle in a one-dimensional box | S6: eigenenergies proportional to `n^2`; test boundary conditions, normalization and orthogonality; numerical energies improve under refinement, with method-specific tolerances fixed in the spec |

Each release also needs failure fixtures, near-singular systems, complex branches,
pole-crossing roots, nonsmooth ODE right-hand sides and precision-loss cases.
Gate old language conformance independently from new numerical tolerances. Pin
sampling/interpolation settings so plot screenshots do not become the sole oracle.
The existing warm p95 budget applies to established typical expressions; expensive
solves need their own published workloads, budgets, progress and host cancellation.
No universal latency or mathematical-completeness guarantee is proposed.
