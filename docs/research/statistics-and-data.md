# Statistics and data: research and proposed scope

Research date: **2026-11-27**. Status: planning, not implemented language syntax.
Snapshot note: S0/S1 were delivered 2026-11-28; statistics extensions below remain
proposals. Consult the [current roadmap](../roadmap.md) for delivered status.
This note supports the [roadmap](../roadmap.md); it does not change the
[v0.3 contract](../../kernel/specs/v0.3.md) or add dependencies.

## Recommendation

Build a small, coherent statistics layer: exact summaries, explicit probability
models, reproducible sampling, then fitted models with diagnostics. Connect every
stage to plots. A list of statistical functions alone will not make Lemma useful
for experiments: observations, uncertainty and model limitations need a contract.

Wolfram connects distributions, probability, expectation, simulation and fitting
in one model. Borrow that coherence before its breadth; stochastic processes,
survival analysis and spatial statistics can wait for concrete acceptance cases.
See its [probability and statistics guide][wolfram].

## What works now

- Lists, vectors, matrices, explicit one-based indexing and `map` already exist.
- `total` and `mean` accept vectors/matrices and reduce **all scalar entries**;
  they do not accept lists. Empty-vector total is 0; its mean is a located error.
- [statistics.txt](../../kernel/examples/statistics.txt) demonstrates Gaussian
  likelihood derivatives, curvature and normalization using scalar calculus.
- [workflow tests](../../kernel/tests/test_workflows.py) independently check those
  results. They do not establish a distribution package, sampling or inference.
- [values](../../kernel/lemma_math/values.py) have no distribution, random-variable,
  missing-data, table or fitted-model kind. Those are future semantic decisions.

## Sequence and prerequisites

| Stage | Statistics contribution | Exit evidence |
| --- | --- | --- |
| S0: correctness | Preserve current reductions and fix the documented L2 regressions | Existing conformance green |
| S1: plots and host | Shared plot-value/data and renderer boundary for function curves; data views follow in S5 | Stable plot data and renderer tests |
| S2: foundations | Explicit options, assumptions, conditions and scoped bindings | Syntax, capture and diagnostics specified |
| S3: numerics | Numeric adapters, stable tails, QR/SVD fitting and solver statuses | Independent numeric oracles |
| S4: quantities/physics | Measured values, units and uncertainty distinctions | Dimensionally valid experiment fixtures |
| S5: statistics | Distribution values, sampling and inference | All acceptance fixtures below |
| S6: advanced | Multivariate probability, resampling, time series and Bayesian work | Separate scoped proposals |

Exact descriptive statistics can ship after S2 without waiting for S4 or all S5.
S5 can proceed alongside S4 if quantity-aware statistics remains a separate gate.
S2 is the expanded foundation work formerly grouped under L3; prerequisite syntax
must be specified before examples using options, strings or namespaces become real.

## Specify data conventions before expanding the API

| Question | Proposed contract |
| --- | --- |
| Numeric observations | Finite real vectors first; symbolic sums may stay exact, but ordering needs decidable real comparisons |
| Existing matrix reductions | Preserve `mean(A)` and `total(A)` over all entries; never silently turn them into column reductions |
| Axis reductions | Explicit one-based axis and documented output rank; no flattening or reshaping guesses |
| Missing data | No NaN-as-missing shortcut; reject missing values initially; later omission is explicit and reports retained count |
| Invalid values | Located errors for nonfinite inputs, undecidable ordering, invalid probabilities and insufficient observations |
| Variance | Explicit population/sample distinction; denominator `n-ddof`, proposed sample default `ddof=1`, population `ddof=0` |
| Small samples | Population variance of a singleton is 0; sample variance needs at least two; no empty-set estimate |
| Quantiles | Default linear interpolation at position `(n-1)q` in sorted data; exact rational interpolation; `0<=q<=1` |
| Weights | Reject initially; later distinguish frequency, probability and inverse-variance weights rather than one ambiguous parameter |
| Covariance | Specify row observations/column variables for the dedicated operation; same correction and missing-row policy as variance |
| Complex samples | Defer; no accidental bilinear/Hermitian convention inherited from `dot` |

NumPy documents the correction divisor and multiple quantile estimators; those
choices are scientific semantics, not backend defaults to inherit accidentally.
See [variance][np-var] and [quantiles][np-quantile]. The proposed sample default
deliberately differs from NumPy's default; record it in the eventual language spec.

Begin with count, median, minimum/maximum, variance, standard deviation, quantiles,
covariance and Pearson correlation. Keep exact arithmetic when possible and expose
undefined constant-data correlation as a diagnostic, not a plausible number.
Stable approximate algorithms must avoid catastrophic cancellation on large offsets.

## Probability models are values, not samples

Propose an immutable `DistributionValue` holding a family, validated parameters,
support and assumptions, with CAS objects private. Start with Bernoulli, binomial,
Poisson, uniform, normal and exponential, including parameterization in help text.
Normal scale means standard deviation; exponential rate and scale must not share
an ambiguous positional name. Symbolic validity may require assumptions or remain
conditional; an unresolved parameter must never be silently treated as valid.

Density/mass, CDF, quantile, expectation and distribution variance are pure queries.
Keep discrete probability mass distinct from continuous density, which can exceed 1.
Unknown closed forms may remain explicit unevaluated values; they are not zeros.
SymPy already supplies symbolic probability and moments, making it the first
adapter to investigate rather than implementing probability algebra ourselves.
Its [statistics documentation][sympy-stats] demonstrates these operations.

A distribution description is not a random variable with identity. Defer general
random-expression algebra until `RandomVariableValue`, aliasing, independence,
joint laws and conditioning have a spec. Two variables with the same normal law
are not automatically the same variable or independent variables. Copying a
binding preserves identity; independent draws require an explicit construction.
Probability predicates additionally depend on S2 comparisons and scoped binders.
Conditioning on zero-probability events needs a defined conditional-density model,
not naive division by an event probability of zero.

Candidate examples, **not supported syntax or a final naming decision**:

```text
d = normal(0, 1)
cdf(d, 0)
quantile(d, 1/2)
variance(vector([1,2,3]), ddof=0)
```

Named arguments such as `ddof=0` need S2 grammar and collision rules; distribution
names need reserved-name or namespace policy. Do not add their spellings piecemeal.

## Numeric statistics and randomness

Use a narrow SciPy adapter for numeric PDF/PMF, CDF, quantile and stable survival
and log-tail functions. The [normal distribution interface][scipy-normal] exposes
these directly; computing a tiny upper tail as `1-cdf(x)` loses accuracy.
Numeric evaluation must report precision limitations and validate concrete inputs;
requesting extra digits must not dress binary64 results up as arbitrary precision.

Any RNG belongs to `Session`, with explicit seed and bit-generator identity.
Require a seed for reproducible programs; hosts may offer an explicit entropy-seed
action and must return the chosen seed. Never touch module-global random state.
Validate sizes before drawing; cap samples and allocations. Failed evaluation,
including failure after drawing or during rendering, restores RNG state as well
as bindings. Re-running a document starts a fresh session with the same seed.
Record seed, generator algorithm, package/build versions and draw call sequence.
[NumPy's compatibility policy][np-rng] limits stream guarantees to strict matching
conditions; do not promise identical samples across arbitrary upgrades/platforms.
Parallel streams and seed splitting require their own policy before parallel draws.

NumPy/SciPy are recommended candidates for S3/S5, not approved dependencies here.
Before adoption, write an ADR covering pinned releases, licenses/transitives,
platform wheels, package size, import time and precision. SymPy remains the exact
backend. Do not add pandas, statsmodels or an MCMC engine before a demonstrated need.

## Fitting, uncertainty and plots

Start with linear least squares, then weighted/nonlinear least squares and simple
maximum likelihood. Reuse S3 numeric solvers rather than redefining `linsolve`.
The current exact square-system solver must retain its unique-solution contract.
Use QR/SVD, not production normal equations; expose effective rank, cutoff,
residual norm, parameter estimates and convergence status. Rank-deficient fits
must identify non-identifiability; a minimum-norm answer requires explicit intent.
The [SciPy least-squares interface][scipy-lstsq] provides rank and singular values.

Propose immutable fit results with model, parameter ordering, data count, objective,
residuals, solver metadata and assumptions. A small residual is not physical proof.
Separate confidence intervals for estimated parameters/mean response from prediction
intervals for future observations. Standard errors and significance tests require
documented residual assumptions; [SciPy regression][scipy-regression] exposes this
distinction in its reported errors. Do not label a fit band as measurement uncertainty.
Bootstrap/permutation methods follow explicit resampling and RNG contracts. MCMC
needs convergence/effective-sample diagnostics; time-series fitting needs ordered
time semantics and chronological evaluation. Keep both in S6, beyond the first release.

Histograms, scatter, empirical CDF, density curves and residual plots should all
produce the same proposed `PlotData` boundary as function plots. Specify histogram
edges, last-edge inclusion, count/probability/density normalization and weights.
A density histogram's area, not the sum of bar heights, is 1. Curves and observations
must share units and axes; plotting never silently resamples a random expression.
The host reads CSV/other formats and supplies immutable data through a specified
typed API; the core performs no file/network I/O and never executes Python source.

## Proposed acceptance fixtures: independent evidence required

These are future tests, not claims that implementation or experiments ran today.

1. **Exact summaries.** For `vector([1,2,3])`: mean 2, population variance `2/3`,
   sample variance 1, median 2 and linearly interpolated quartiles `3/2`, `5/2`.
   Derive goldens from rational arithmetic; test empty/singleton and invalid axes.
   Preserve today's matrix mean `5/2` for `matrix([[1,2],[3,4]])`.
2. **Probability.** Standard-normal CDF at 0 and median equal `1/2` and 0 exactly;
   binomial `n=3,p=1/2` mass at 2 is `3/8`. Use symmetry and finite enumeration
   as independent oracles. Check normal survival at 8 against 80-digit `erfc`
   evaluation; require `|error| <= 1e-30 + 1e-10*|reference|`.
   Test parameter bounds and CDF/quantile round trips away from endpoints.
3. **RNG atomicity.** Equal seed/generator/build and call sequence give identical
   output; two sessions do not interfere. A single line must consume a draw and
   then fail later in that same evaluation; compare the next successful draw to a
   control session that omitted the failed line. Record versions; do not
   invent golden sample numbers before measuring the chosen backend.
4. **Linear fit.** Rows `[1,0],[1,1],[1,2]` and observations `[1,2,2]` give intercept
   `7/6`, slope `1/2`, residuals `[-1/6,1/3,-1/6]` and squared residual norm `1/6`.
   Exact rational projection is the oracle; numeric error at most `1e-12`.
   Duplicate-column data must expose deficient rank and avoid a uniqueness claim.
5. **Physics experiment.** For `t=i/10`, `i=0..20`, set `g=exp(-t/5)cos(2t)` and
   observations `y=3g/2+(-1)^i/200`. Fit amplitude with decay/frequency fixed;
   compare to independent high-precision `sum(g*y)/sum(g^2)` within `1e-10`.
   Plot data/model/residuals; nonlinear decay/frequency fitting is a later extension
   with identifiability, initialization and bound tests, not exact noisy recovery.

## Sources

Primary documentation consulted on 2026-11-27; recommendations above are Lemma
design proposals. Moving documentation must be rechecked against pinned versions.

[wolfram]: https://reference.wolfram.com/language/guide/ProbabilityAndStatistics.html
[sympy-stats]: https://docs.sympy.org/latest/modules/stats.html
[np-var]: https://numpy.org/doc/stable/reference/generated/numpy.var.html
[np-quantile]: https://numpy.org/doc/stable/reference/generated/numpy.quantile.html
[np-rng]: https://numpy.org/doc/stable/reference/random/compatibility.html
[scipy-normal]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.norm.html
[scipy-regression]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.linregress.html
[scipy-lstsq]: https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.lstsq.html
