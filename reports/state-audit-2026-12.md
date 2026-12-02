# Lemma repository state audit — 2026-12-01

This is a read-only audit of code and existing documentation; this report is its only intended repository change. The supplied v0.6 baseline is stale: the checkout declares package/extension 0.9.0, implements v0.9 capitalization, and has already removed plotting and the notebook host. Evidence below distinguishes tests, direct probes and source inspection. This is a targeted audit, not a claim that every line of every requested file was individually reviewed or that all documentation drift has been exhausted. In particular, compiled VS Code tests were run from the existing `dist`, not rebuilt from source; results cannot prove the source and build match.

## 1. What actually works today

| Feature | Status | Executed evidence and boundaries |
| --- | --- | --- |
| Core scalar arithmetic, algebra, calculus, functions, structured values, conditions and assumptions | Works for covered cases | Full Python suite: 1,133 passed. This is not a proof of all mathematical inputs or performance budgets. |
| Capitalized names and user lowercase functions | Works | Direct probe: `Sin(pi/2)` gives 1; `sin(pi/2)` is undefined; defining `exp(x)=x+1` makes `exp(2)` 3 while `Exp(2)` remains built-in. The canonical capitalized name itself is reserved. |
| Matrix transpose | Works | `Transpose(Matrix([[1,2],[3,4]]))` returns `matrix([[1, 3], [2, 4]])`; covered by Python tests. Vector transpose retains the vector representation; this is not a distinct row vector. |
| Plotting | Removed as intended | `plot(x^2)` reports an undefined function; ordinary user definitions of `plot` are tested. No maintained renderer or plotting dependency found. |
| `Det`, `Trace`, `Inverse`, `Gcd` | Documented but missing | Proposed in v0.8; direct `Det(Matrix([[1,2],[3,4]]))` reports undefined. The other three are proposals, not individually executed in this audit. |
| Infoview, editing and execution | Works for exercised cases | Existing compiled unit tests: 17 passed. Actual VS Code extension-host integration reports language features, Unicode diagnostics, active-buffer execution and Infoview passed. No independent visual assessment or rebuilt-host verification. |
| Per-line deadlines, migration quick fixes and migration command | Documented but missing | Plans/specification identify these as future work; no execution test established them as implemented. Whole-run timeout exists. |

Commands run from `kernel/`:

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider
.venv/bin/ruff format --check --no-cache .
.venv/bin/ruff check --no-cache .
.venv/bin/mypy --strict --cache-dir=/dev/null .
.venv/bin/python -c 'from lemma_math import Session; s=Session(); [(print(repr(x), s.evaluate(x))) for x in ["Sin(pi/2)", "sin(pi/2)", "exp(x)=x+1", "exp(2)", "Exp(2)", "Transpose(Matrix([[1,2],[3,4]]))", "plot(x^2)", "Det(Matrix([[1,2],[3,4]]))"]]'
```

Commands from `extensions/vscode/`:

```sh
npm run format:check
npm run check
node --test dist/test/unit/*.test.js
node scripts/test-vscode.cjs
```

These avoid the write-mode formatter and source-generating `npm test`/`npm run build`. The latter two test commands exercise previously generated `dist` and payload. The host runner creates and removes a temporary workspace/profile; it used the installed editor.

## 2. Health check

| Check | Result |
| --- | --- |
| Python pytest | **1,133 passed** in 4.40 s; no failures or skips reported. |
| Ruff format check | **72 files already formatted**. |
| Ruff lint | **All checks passed**. |
| Python mypy strict | **No issues in 60 source files**. |
| Extension Prettier check | **Passed**. |
| Extension TypeScript `--noEmit` | **Passed**. |
| Existing compiled Node tests | **17 passed**, zero failed/skipped. Source/build correspondence not checked. |
| Existing compiled VS Code integration | **Passed**, exit 0; startup emitted VS Code API/deprecation and account/marketplace warnings. No claim about a fresh build. |

Initially the sandbox denied execution of Python, mypy, Node and npm; the checks succeeded with authorized elevated execution. System `python3 -m pytest` failed because that interpreter has no pytest; the project virtual environment was then used successfully. No formatter was run in write mode. Git status could not reliably access the user's Git configuration inside the sandbox; this report therefore does not assert a clean initial tree.

## 3. Docs versus reality

- Root `README.md`: v0.7 badge; lowercase `sin`, `lim`, `matrix`, `vector`, `linsolve`, `integrate` and `solve` examples; 0.4.0 VSIX path; Explorer-side inspector and automatic execution described as future. Current v0.9 code uses capitalized built-ins, extension version 0.9.0, Infoview and default on-type execution. The direct lowercase `sin` probe fails. This is the highest-impact drift because it breaks the first-run path.
- `CHANGELOG.md` records v0.6 editor on-save default; current `package.json` and ADR 0013 use on-type. It can be historical, but should say explicitly when that default changed. Its v0.8 pending entry also needs the v0.9 partial adoption context.
- `docs/specs/v0.8.md` says the maintained implementation is v0.7 and the reference is v0.7. `docs/guides/migrating-to-v0.8.md` says the same and describes warnings/aliases as the migration route. v0.9 explicitly skipped aliases and implemented naming directly. These are misleading even if broader v0.8 features remain proposals. `docs/README.md` supplies the necessary distinction, but linked pages should stand alone.
- `docs/AGENTS.md` calls kernel specs the complete set through v0.7; v0.8 and v0.9 live under `docs/specs/`. The roadmap gives editor and calculation status but omits the already-delivered v0.9 capitalization and the relationship to the broader v0.8 proposal.
- v0.4–v0.6 specifications describe plotting as supported. They are historical contracts superseded by v0.7, not current behavior; mark the relevant sections clearly at point of reading rather than deleting historical evidence. ADRs 0004 and 0005 are already superseded by 0012; ADRs 0008 and 0009 already superseded by 0010. Do not supersede them a second time.
- Historical `docs/plans/s0-s1-implementation.md`, `s2-conditions.md`, `s2-assumptions.md`, `repository-organization.md` and `docs/benchmarks/s2-conditions.md`, `s2-assumptions.md` contain old plotting workflows or commands. Their results are historical; commands requiring `--extra plotting` and `lemma_host` are not current instructions. Label the records and commands as historical. `docs/plans/todo.md` mentions a stale external project after plot removal, not a supported plot feature.
- Current non-goals and history mentions in `docs/vision.md`, `docs/reference/index.md`, `docs/specs/v0.8.md`, `docs/decisions/0010-editor-first-host.md`, `0012-exact-calculation-only.md`, `kernel/specs/README.md`, `kernel/specs/v0.7.md` and `CHANGELOG.md` correctly explain removal. `kernel/specs/v0.3.md` contains a historical plot-inference aside; v0.5 and v0.6 include historical plot examples, constraints, sampling and acceptance. ADRs 0008/0009 retain historical notebook/plot instructions, with supersession notices.

## 4. Plotting removal inventory

The removal is **already implemented**, so re-removing it would damage regression coverage and waste effort. Searches of maintained `kernel/lemma_math`, `kernel/lemma_tooling`, extension source, Python dependency metadata and extension manifests found no plotting implementation or Matplotlib dependency. No current plot function, plot value, sampler, plotting host, plot UI feature or plot-specific renderer test was found. `kernel/tests/test_v07_names.py` is a valuable compatibility test for the now-ordinary identifier; retain it.

Plot-reference inventory in documentation: `kernel/specs/v0.3.md`, `v0.4.md`, `v0.5.md`, `v0.6.md`, `v0.7.md`, `kernel/specs/README.md`; `docs/decisions/0004-plot-values-and-host-rendering.md`, `0005-matplotlib-plot-host.md`, `0008-vscode-and-jupyter-hosts.md`, `0009-notebook-presentation.md`, `0010-editor-first-host.md`, `0012-exact-calculation-only.md`; `docs/plans/s0-s1-implementation.md`, `s2-conditions.md`, `s2-assumptions.md`, `repository-organization.md`, `todo.md`; `docs/benchmarks/s2-conditions.md`, `s2-assumptions.md`; `docs/reference/index.md`, `docs/specs/v0.8.md`, `docs/vision.md`, `CHANGELOG.md`. Historical JSON evidence under `docs/benchmarks/data/` also records old plot programs, filenames, hashes and Matplotlib versions. Preserve those immutable historical measurements and label them as such; they are not current dependencies. No current guide with plotting instructions was found.

Safe remaining sequence: (1) retain v0.7 name and Infoview regressions; (2) add prominent historical/supersession notices to old specs, ADRs, plans and benchmark commands; (3) fix current entry points and add a reference to v0.7/ADR 0012; (4) rerun core and extension checks. These are documentation changes, so no panel code needs alteration. No new superseding ADR is required.

## 5. Info panel status

`kernel/lemma_tooling/execution.py` emits line records and binding deltas; `snapshot_cache.py` stores bounded serialized line environments, reuses the longest identical prefix for the same document, and evaluates the changed suffix. The extension decodes records and folds scope for the selected line, including shadowing; unit tests exercise the decoder and webview scope. Cursor-following and a real Infoview are exercised by the existing integration suite. Source creates and reveals the panel using `vscode.ViewColumn.Beside` in `extensions/vscode/src/infoview.ts`: VS Code chooses the adjacent group according to the user's editor layout setting, so this is not an unconditional guarantee of a physically right-hand group. The implementation meets the normal horizontal-default interpretation but should be verified under vertical group settings.

Cancellation of an active run terminates its worker and discards the cache; a timeout retains streamed completed results and marks unfinished lines. These are supported by source and compiled tests, not by a fresh-build manual stress test. Per-line deadlines, pin/pause and inline hints remain open. Whole-run deadlines are not per-line deadlines. Cache internals restore the private `Session._environment` through pickle of locally produced bytes: useful but tightly coupled and worth keeping under conformance tests.

## 6. Syntax overhaul readiness

Capitalization and lowercase user definitions are **already implemented** in v0.9, with no v0.8 deprecation phase. `lemma_math/evaluator.py` resolves scalar built-ins, validates reserved names and consults the environment; `vocabulary.py`, parser/forms and structured dispatch separately classify other built-ins. Built-in spelling is also reflected in the tooling catalog, TextMate grammar, editor features, docs and tests. The owner can define lowercase `exp`; overriding canonical reserved `Exp` is currently rejected, so a requirement to override the capitalized built-in itself would need an explicit semantic decision about fallback, shadowing, binders and capture. Do not assume v0.8 alias migration exists.

`Transpose` and matrix/vector operations already exist in `structured_linalg.py`. Determinant, trace and inverse would need exact scalar/matrix validation, non-square and conditional handling, bounds, singular versus undecidable invertibility, correct output values, documentation, catalog, labels and tests. `Gcd` needs concrete integer/domain rules. Proposed options, block piecewise and composable `Solve` are a larger grammar/evaluator change: statement-versus-expression parsing, `=` ambiguity, source spans, multiline physical-line execution/cache invalidation, diagnostics and editor analysis all need an integrated contract. Coordinate these with the Infoview protocol before implementation.

## 7. Documentation gaps

A new user following the root README cannot reliably run its examples or locate the current package; current built-in capitalization and removed lowercase aliases are obscured. They need a tested first program, correct installation artifact, current Infoview/run behavior, case-sensitive name and reservation rules, common failure repairs, and a concise v0.7-to-v0.9 migration guide. The reference exists and covers much more than the README, so repair and connect it rather than inventing a parallel manual. Before further syntax work, reconcile v0.8/v0.9 status, write examples and exact migration/compatibility contracts, document unsupported conditional/structured cases and define expected source spans and panel behavior for multiline constructs.

## 8. Tech debt and bugs, ranked

1. **High — broken onboarding:** root examples use removed names and the wrong VSIX version; direct `sin` probe demonstrates the failure.
2. **High — misleading migration contract:** current documentation points readers to a planned alias/warning phase that v0.9 skipped; unsafe to migrate based on it.
3. **Medium — naming logic spread across layers:** parser, evaluator, structured vocabulary, tooling catalog, grammar and docs must remain synchronized; lowercase diagnostic wording in `structured_linalg.py` deserves targeted verification against canonical v0.9 names.
4. **Medium — build verification gap:** tests in this audit use pre-existing `dist`; a clean build and packaging verification are required before release. This is an audit limitation, not evidence that the build is broken.
5. **Medium — cache coupling:** private environment restoration and serialization require regression coverage for edits, failed statements, eviction, cancellation and captured values. Tests pass, but changing session internals can silently affect this boundary.
6. **Low — historical commands look current:** obsolete plot extras and host commands in old records invite failed reproduction unless dated and contextualized.
7. **Low — panel placement and visual state:** `Beside` depends on editor layout; integration success is not a visual or accessibility audit.

## 9. Recommended work packets

1. **Fix entry-point documentation.** `README.md`, `docs/README.md`, `docs/roadmap.md`, `docs/AGENTS.md`, `CHANGELOG.md`: use v0.9 names, correct package path and current run behavior. Done when every quick-start example is executed and the described artifact matches a fresh package.
2. **Publish honest migration and syntax status.** `docs/specs/v0.8.md`, `docs/specs/v0.9.md`, `docs/guides/migrating-to-v0.8.md`, reference pages: separate shipped capitalization from deferred v0.8 features; document direct v0.7→v0.9 migration and absence of warnings. Done when each example is tested against its stated version.
3. **Label historical plot records.** Historical specs/ADRs/plans/benchmark reports listed in section 4. Preserve data and 0012/0010 supersession. Done when no old command is presented as a current workflow and regression tests remain green.
4. **Verify the shipped extension from source.** `extensions/vscode/`, `kernel/lemma_tooling/`: run the documented fresh build, unit and extension-host suites, check package contents and right-group behavior under editor layouts. Done when build and host tests pass against newly generated payload and placement is documented.
5. **Close user-reference gaps.** `docs/guides/`, `docs/reference/`: cover names, scope, errors, execution and limitations with executable examples. Done when a clean first-run walkthrough passes and examples have automated checks.
6. **Decide the remaining syntax contract before coding.** `docs/specs/`, `docs/decisions/`, `docs/plans/syntax-redesign-*.md`: resolve canonical override semantics, multiline execution, options, migration and compatibility. Done when examples, errors, spans and acceptance criteria are approved and internally consistent.
7. **Implement one exact operation packet at a time.** `kernel/lemma_math/structured_linalg.py`, parser/evaluator, catalog, reference and tests: start with determinant/trace; specify conditional and resource behavior. Done when independent numerical and symbolic cases, errors, editor labels and full checks pass.
8. **Harden multiline and panel integration before grammar expansion.** `kernel/lemma_tooling/snapshot_cache.py`, execution protocol, extension source and tests: specify logical statement boundaries and changed-prefix behavior. Done when cached and fresh results match across multiline edits, failures and cancellation in freshly built host tests.



## Verification pass — 2026-12-01

### Clean extension rebuild and tests

Built from a temporary copy of the current `kernel/` and `extensions/vscode/` source, excluding all old `dist/`, generated payload and generated source. The copy used the existing installed `node_modules` and Python virtual environment via symlinks; it was a clean source rebuild, not a clean dependency installation. From the temporary extension directory, ran `npm run build`, `node --test dist/test/unit/*.test.js`, and `node scripts/test-vscode.cjs` sequentially. Build succeeded, all **17/17** unit tests passed with no skips, and the actual VS Code integration passed (exit 0; language features, Unicode diagnostics, active-buffer execution and Infoview). There is **no difference in pass/fail results** from the earlier existing-build run. VS Code again emitted startup, marketplace/account, deprecation and shutdown messages; no test failed. The runner temporarily writes a test profile and uses the installed editor. No VSIX packaging or visual layout check was performed.

The requested rebuild portion of work packet 4 is complete; retain only fresh VSIX/package-content verification and physical panel placement under alternate VS Code group layouts as future work. The original source-build caveats above describe the earlier pass and are superseded by this result, not erased.

### Search method and classification

Case-insensitive substring search for `plot|plotting|matplotlib|png|svg|sampling|image` over repository text including hidden and ignored repository files, source, tests, lockfiles, documentation and historical benchmark JSON. Search also included the original report as it stood before this section. Excluded Git internals, external installed dependencies (`node_modules`, `.venv`), generated extension outputs (`dist`, copied `python`, `src/generated`), editor test installations and caches. These exclusions avoid classifying vendor or regenerated copies as independent repository code. Binary assets such as the branding PNG were not content-searched. The report's newly appended inventory cannot recursively inventory itself. `rg` used `--hidden --no-ignore`; paths below are relative to the repository root and line numbers refer to the files at the start of this pass. Search is substring-based, so hash coincidences, statistical sampling and branding are explicitly distinguished from plotting. A fourth category for valid current references and unrelated matches is necessary: calling those dead, historical or live plotting code would be false.

Every matching line follows (one line may match multiple terms). A historical record may contain an obsolete command; its category does not endorse executing it.

- `kernel/tests/test_v07_names.py:1` — **live code: removal regression, keep** — """The retired plotting form is available as an ordinary user name."""
- `kernel/tests/test_v07_names.py:6` — **live code: removal regression, keep** — def test_plot_can_be_defined_as_a_variable() -> None:
- `kernel/tests/test_v07_names.py:8` — **live code: removal regression, keep** — assert isinstance(session.evaluate("plot=3"), ValueResult)
- `kernel/tests/test_v07_names.py:9` — **live code: removal regression, keep** — result = session.evaluate("plot+1")
- `kernel/tests/test_v07_names.py:14` — **live code: removal regression, keep** — def test_plot_can_be_defined_as_a_function_or_parameter() -> None:
- `kernel/tests/test_v07_names.py:16` — **live code: removal regression, keep** — assert isinstance(session.evaluate("plot(x)=x^2"), ValueResult)
- `kernel/tests/test_v07_names.py:17` — **live code: removal regression, keep** — result = session.evaluate("plot(3)")
- `kernel/tests/test_v07_names.py:20` — **live code: removal regression, keep** — assert isinstance(session.evaluate("f(plot)=plot+1"), ValueResult)
- `kernel/tests/test_v07_names.py:26` — **live code: removal regression, keep** — def test_undefined_plot_uses_ordinary_function_diagnostic() -> None:
- `kernel/tests/test_v07_names.py:29` — **live code: removal regression, keep** — result = Session().evaluate("plot(x)", document_id="example", revision="1")
- `kernel/tests/test_v07_names.py:31` — **live code: removal regression, keep** — assert result.error.message == "'plot' is not a defined function."
- `README.md:3` — **current non-plot image: branding** — <img src="branding/logo.png" alt="Lemma logo" width="148">
- `kernel/specs/v0.4.md:1` — **historical record; obsolete as current guidance** — # Lemma Math v0.4: real function plots
- `kernel/specs/v0.4.md:4` — **historical record; obsolete as current guidance** — The [plotting ADR](../docs/decisions/0004-plot-values-and-host-rendering.md)
- `kernel/specs/v0.4.md:6` — **historical record; obsolete as current guidance** — except that 'plot' is newly reserved; rename earlier bindings of that name.
- `kernel/specs/v0.4.md:11` — **historical record; obsolete as current guidance** — plot(x^2)
- `kernel/specs/v0.4.md:13` — **historical record; obsolete as current guidance** — plot(f(x))
- `kernel/specs/v0.4.md:14` — **historical record; obsolete as current guidance** — plot(f(x),x,-pi,pi)
- `kernel/specs/v0.4.md:15` — **historical record; obsolete as current guidance** — plot([sin(x),cos(x)],x,-pi,pi)
- `kernel/specs/v0.4.md:16` — **historical record; obsolete as current guidance** — plot(3,t,-2,2)
- `kernel/specs/v0.4.md:17` — **historical record; obsolete as current guidance** — p=plot(x^2,x,-2,2)
- `kernel/specs/v0.4.md:21` — **historical record; obsolete as current guidance** — Exactly one or four arguments are accepted. Parentheses touch 'plot'; whitespace
- `kernel/specs/v0.4.md:22` — **historical record; obsolete as current guidance** — continues to distinguish ordinary calls from multiplication. Primes on plot are
- `kernel/specs/v0.4.md:24` — **historical record; obsolete as current guidance** — plot-valued function results and plots inside collections are outside this release.
- `kernel/specs/v0.4.md:29` — **historical record; obsolete as current guidance** — numeric scalars, and must increase. They stay exact until sampling. All other
- `kernel/specs/v0.4.md:34` — **historical record; obsolete as current guidance** — multiple free symbols is an error. Thus 'x=3; plot(x^2)' needs the explicit form;
- `kernel/specs/v0.4.md:35` — **historical record; obsolete as current guidance** — 'plot(x^2,x,-2,2)' plots x^2 without changing x. An earlier 'a=x^2' when x=3 has
- `kernel/specs/v0.4.md:36` — **historical record; obsolete as current guidance** — already captured 9; 'plot(a,x,-2,2)' remains constant. Explicit plots reject
- `kernel/specs/v0.4.md:40` — **historical record; obsolete as current guidance** — implicitly converted to curves. At most 16 curves are captured. Plot aliases
- `kernel/specs/v0.4.md:45` — **historical record; obsolete as current guidance** — 'Session.evaluate' returns a 'ValueResult' with immutable 'PlotValue', whose
- `kernel/specs/v0.4.md:52` — **historical record; obsolete as current guidance** — 'plot(1 curve, x in [-10, 10])' (plural 'curves' otherwise); named values prefix
- `kernel/specs/v0.4.md:53` — **historical record; obsolete as current guidance** — 'p = '. LaTeX uses '\operatorname{plot}' with variable/domain, not image bytes.
- `kernel/specs/v0.4.md:57` — **historical record; obsolete as current guidance** — rendering. Sampling is deferred: its later failure never rolls back p. Plots are
- `kernel/specs/v0.4.md:60` — **historical record; obsolete as current guidance** — ## Sampling
- `kernel/specs/v0.4.md:62` — **historical record; obsolete as current guidance** — 'sample_plot(value, policy=None)' returns 'PlotData' or 'ErrorResult'. It performs
- `kernel/specs/v0.4.md:63` — **historical record; obsolete as current guidance** — no I/O, runs no generated Python and imports no renderer. 'SamplingPolicy' pins
- `kernel/specs/v0.4.md:68` — **historical record; obsolete as current guidance** — 'PlotData' contains finite real segments, explicit gaps, labels, exact-origin
- `kernel/specs/v0.4.md:77` — **historical record; obsolete as current guidance** — An analytically proved empty real domain returns a sampling error. Merely finding
- `kernel/specs/v0.4.md:83` — **historical record; obsolete as current guidance** — empty, sampling fails as a whole rather than silently omitting that curve.
- `kernel/specs/v0.4.md:84` — **historical record; obsolete as current guidance** — This deferred failure never removes an already captured plot binding.
- `kernel/specs/v0.4.md:87` — **historical record; obsolete as current guidance** — host runs evaluation, sampling and rendering in a killable child with a deadline;
- `kernel/specs/v0.4.md:94` — **historical record; obsolete as current guidance** — Plot-form errors anchor the callee, variable errors the variable expression,
- `kernel/specs/v0.4.md:99` — **historical record; obsolete as current guidance** — | Arity | 'Incorrect number of arguments for plot.' | 'Use plot(expr) or plot(expr, variable, lower, upper).' |
- `kernel/specs/v0.4.md:100` — **historical record; obsolete as current guidance** — | Primes | 'A plot cannot be differentiated with primes.' | 'Differentiate the expression first, such as plot(diff(f(x),x),x,-5,5).' |
- `kernel/specs/v0.4.md:101` — **historical record; obsolete as current guidance** — | Variable | 'A plotting variable must be a bare name.' | 'Use plot(expr, x, lower, upper) with a variable name.' |
- `kernel/specs/v0.4.md:102` — **historical record; obsolete as current guidance** — | No free name | 'No free plotting variable remains.' | 'Use an explicit variable and range, such as plot(expr,x,-10,10).' |
- `kernel/specs/v0.4.md:103` — **historical record; obsolete as current guidance** — | Several names | 'The plotting variable is ambiguous.' | 'Use plot(expr, variable, lower, upper) and bind all other parameters.' |
- `kernel/specs/v0.4.md:104` — **historical record; obsolete as current guidance** — | Unresolved names | 'Unresolved plot parameters: {sorted names}.' | 'Bind every parameter to a numeric scalar, or substitute values with at(...).' |
- `kernel/specs/v0.4.md:105` — **historical record; obsolete as current guidance** — | Bad curves | 'A plot requires a scalar or a nonempty list of scalars.' | 'Use plot(x^2) or plot([sin(x),cos(x)],x,-pi,pi).' |
- `kernel/specs/v0.4.md:106` — **historical record; obsolete as current guidance** — | Bad bounds | 'Plot bounds must be finite real numeric scalars.' | 'Use finite real bounds, such as plot(x^2,x,-5,5).' |
- `kernel/specs/v0.4.md:107` — **historical record; obsolete as current guidance** — | Ordering | 'Plot bounds must be increasing.' | 'Choose a lower bound strictly smaller than the upper bound.' |
- `kernel/specs/v0.4.md:108` — **historical record; obsolete as current guidance** — | Policy | 'Invalid plot sampling policy.' | 'Use finite positive tolerances and integer sampling limits within the documented bounds.' |
- `kernel/specs/v0.4.md:109` — **historical record; obsolete as current guidance** — | Proved empty | 'Plot has no real values in the requested interval.' | 'Choose a real-valued expression or an interval in its real domain.' |
- `kernel/specs/v0.4.md:111` — **historical record; obsolete as current guidance** — Plot use as a mathematical operand reports 'A plot cannot be used as a mathematical
- `kernel/specs/v0.4.md:112` — **historical record; obsolete as current guidance** — operand.' with 'Use the plot as a top-level result or alias; compute with its original expression instead.'
- `kernel/specs/v0.4.md:113` — **historical record; obsolete as current guidance** — Functions containing plotting forms report 'Functions cannot return plots in v0.4.'
- `kernel/specs/v0.4.md:114` — **historical record; obsolete as current guidance** — with 'Define a mathematical function, then plot(f(x),x,lower,upper) at top level.'
- `kernel/specs/v0.4.md:124` — **historical record; obsolete as current guidance** — The optional Matplotlib host renders PNG/SVG using explicit figures; all file,
- `kernel/specs/v0.4.md:126` — **historical record; obsolete as current guidance** — kernel uses 'uv sync --extra plotting', then 'uv run python -m lemma_host --expr
- `kernel/specs/v0.4.md:127` — **historical record; obsolete as current guidance** — 'plot(x^2)' --output square.svg'. Host help documents file programs, deadlines,
- `kernel/specs/v0.4.md:128` — **historical record; obsolete as current guidance** — multiple plots, warnings and output errors. No browser, cloud or editor is required.
- `kernel/specs/v0.4.md:129` — **historical record; obsolete as current guidance** — The current expression p95 budget remains; plot timings are measured separately.
- `docs/specs/v0.8.md:9` — **current removal/non-goal reference** — implementation. Plotting remains removed. The [decision record](../docs/decisions/0014-v08-syntax.md)
- `CHANGELOG.md:25` — **historical changelog record** — - **Plotting removed; Lemma is for exact calculation only**
- `CHANGELOG.md:27` — **historical changelog record** — [v0.7](../kernel/specs/v0.7.md)). 'plot' is now an ordinary name. The sampler,
- `CHANGELOG.md:28` — **historical changelog record** — the 'lemma_host' package and the Matplotlib dependency were deleted
- `CHANGELOG.md:37` — **historical changelog record** — - 0.4.0: plot support removed from the editor.
- `kernel/specs/v0.5.md:50` — **historical record; obsolete as current guidance** — Numbers/structures/functions/plots never coerce to conditions.
- `kernel/specs/v0.5.md:59` — **historical record; obsolete as current guidance** — plot(absval(x),x,-2,2)
- `kernel/specs/v0.5.md:79` — **historical record; obsolete as current guidance** — Boolean values cannot enter numeric collections, arithmetic, indices, plot curves,
- `kernel/specs/v0.5.md:96` — **historical record; obsolete as current guidance** — Plot sampling separates discovered real polynomial switch points of degree at
- `kernel/specs/v0.5.md:98` — **historical record; obsolete as current guidance** — Isolated values exactly at a switch need not appear as plotted points; consult
- `kernel/specs/v0.5.md:124` — **historical record; obsolete as current guidance** — export an actual piecewise plot. Existing conformance and quality gates stay green.
- `kernel/specs/README.md:11` — **current removal/non-goal reference** — | [v0.4](../kernel/specs/v0.4.md) | Plot capture, inference, bounded sampling, domains and source identity |
- `kernel/specs/README.md:14` — **current removal/non-goal reference** — | [v0.7](../kernel/specs/v0.7.md) | Exact calculation; removes visualization and frees 'plot' as an ordinary name |
- `docs/plans/scientific-language.md:34` — **unrelated: statistical sampling** — | Data reductions       | Lists, map, mean/total, lengths and shapes                                        | Missing data, variance conventions, distributions, sampling and inference      |
- `docs/plans/scientific-language.md:206` — **unrelated: statistical sampling** — Then add symbolic distributions/numerical probabilities, seeded sampling,
- `docs/research/statistics-and-data.md:12` — **unrelated: statistical sampling** — models, reproducible sampling, then fitted models with diagnostics. A list of statistical functions alone will not make Lemma useful
- `docs/research/statistics-and-data.md:28` — **unrelated: statistical sampling** — results. They do not establish a distribution package, sampling or inference.
- `docs/research/statistics-and-data.md:40` — **unrelated: statistical sampling** — | S5: statistics | Distribution values, sampling and inference | All acceptance fixtures below |
- `docs/research/statistics-and-data.md:41` — **unrelated: statistical sampling** — | S6: advanced | Multivariate probability, resampling, time series and Bayesian work | Separate scoped proposals |
- `docs/research/statistics-and-data.md:151` — **unrelated: statistical sampling** — Bootstrap/permutation methods follow explicit resampling and RNG contracts. MCMC
- `docs/plans/s0-s1-implementation.md:4` — **historical record; obsolete as current guidance** — The existing scientific roadmap and plotting research define scope. Routine
- `docs/plans/s0-s1-implementation.md:5` — **historical record; obsolete as current guidance** — decisions and the plotting/dependency ADRs are resolved during implementation;
- `docs/plans/s0-s1-implementation.md:13` — **historical record; obsolete as current guidance** — | S1 contract | v0.4 spec, plotting ADR, plot value/data types and API integration | lead | Acceptance fixtures precede implementation |
- `docs/plans/s0-s1-implementation.md:14` — **historical record; obsolete as current guidance** — | S1 sampling | pure sampling module and independent numeric/domain/budget tests | sampling worker, isolated branch | Deterministic finite segments, explicit gaps/status, limits and no I/O |
- `docs/plans/s0-s1-implementation.md:15` — **historical record; obsolete as current guidance** — | S1 host | optional Matplotlib renderer, isolated process/CLI host, export and host tests | host worker, isolated branch | Headless visible/exported graph and controlled failure/cancella...
- `docs/plans/s0-s1-implementation.md:27` — **historical record; obsolete as current guidance** — - Add a versioned plotting form with one or four positional arguments, explicit
- `docs/plans/s0-s1-implementation.md:29` — **historical record; obsolete as current guidance** — - Plot values store private exact curves and original spans. Sampling returns
- `docs/plans/s0-s1-implementation.md:31` — **historical record; obsolete as current guidance** — - Keep display result unions and MathResult summaries compatible. Permit plot
- `docs/plans/s0-s1-implementation.md:32` — **historical record; obsolete as current guidance** — aliases; reject plots in arithmetic, containers and function results initially.
- `docs/plans/s0-s1-implementation.md:34` — **historical record; obsolete as current guidance** — core never imports Matplotlib/pyplot, opens files or launches a worker.
- `docs/plans/s0-s1-implementation.md:36` — **historical record; obsolete as current guidance** — coverage. Finite sampling cannot certify every pole or oscillation.
- `docs/plans/s0-s1-implementation.md:41` — **historical record; obsolete as current guidance** — 'uv run mypy --strict .'. Add plot grammar/semantic goldens, independent polynomial
- `docs/plans/s0-s1-implementation.md:43` — **historical record; obsolete as current guidance** — fixtures, resource limits, host timeout cleanup and actual PNG/SVG exports.
- `docs/plans/s0-s1-implementation.md:44` — **historical record; obsolete as current guidance** — Measure warm construction/sampling/rendering separately from cold start. Existing
- `docs/plans/s0-s1-implementation.md:45` — **historical record; obsolete as current guidance** — 200 ms acceptance budgets remain; plot targets require measured evidence.
- `docs/plans/s0-s1-implementation.md:54` — **historical record; obsolete as current guidance** — - S1 added versioned plot capture/inference, pure bounded sampling, typed data,
- `docs/plans/s0-s1-implementation.md:59` — **historical record; obsolete as current guidance** — actual evaluated values and plot inference use exact free symbols.
- `docs/plans/s0-s1-implementation.md:60` — **historical record; obsolete as current guidance** — - Any proved-empty curve fails a multi-curve sampling request as a whole.
- `docs/plans/s0-s1-implementation.md:64` — **historical record; obsolete as current guidance** — - [Raw sampling evidence](../docs/benchmarks/data/s1-sampling.json),
- `docs/plans/s0-s1-implementation.md:78` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting pytest -q --tb=short' | 936 passed in 15.35 s; includes all original tests and plot/host regressions |
- `docs/plans/s0-s1-implementation.md:79` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff format --check .' | 66 files already formatted |
- `docs/plans/s0-s1-implementation.md:80` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff check .' | All checks passed |
- `docs/plans/s0-s1-implementation.md:81` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting mypy --strict .' | 53 source files clean |
- `docs/plans/s0-s1-implementation.md:82` — **historical record; obsolete as current guidance** — | Isolated core-only 'uv run --locked pytest -q --tb=short' | 927 passed, 9 renderer-specific tests skipped in 5.36 s; Matplotlib absent |
- `docs/plans/s0-s1-implementation.md:85` — **historical record; obsolete as current guidance** — | Two simultaneous isolated exports | Correct independent 'a=2' / 'a=7' bindings, distinct revisions and genuine SVG bytes |
- `docs/plans/s0-s1-implementation.md:87` — **historical record; obsolete as current guidance** — | CLI example and direct expression | Three real example SVGs and one visually inspected PNG exported |
- `docs/plans/s0-s1-implementation.md:88` — **historical record; obsolete as current guidance** — | Fresh locked plotting environment | Installed 24 packages and exported a real function SVG with the documented workflow |
- `docs/plans/s0-s1-implementation.md:89` — **historical record; obsolete as current guidance** — | External working directory | Host launch with explicit PYTHONPATH kept the SVG in the caller's directory |
- `docs/plans/s0-s1-implementation.md:94` — **historical record; obsolete as current guidance** — plotting extras. It did not remove dependencies from the full test environment.
- `docs/plans/s0-s1-implementation.md:95` — **historical record; obsolete as current guidance** — The skipped tests require actual Matplotlib rendering and passed in the full run.
- `docs/plans/s0-s1-implementation.md:99` — **historical record; obsolete as current guidance** — default x^2 construction 0.18 ms, sampling 31.42 ms, warm PNG/SVG rendering
- `docs/plans/s0-s1-implementation.md:102` — **historical record; obsolete as current guidance** — sampling are slower and can retain unknown coverage; no blanket plot latency or
- `docs/plans/s0-s1-implementation.md:110` — **historical record; obsolete as current guidance** — interactive plotting or S2 implementation was added.
- `docs/plans/s0-s1-implementation.md:113` — **historical record; obsolete as current guidance** — slow; vertical autoscaling can be unhelpful near poles; finite sampling may miss
- `branding/README.md:5` — **current non-plot image: branding** — | [logo.png](../branding/logo.png) | Logo used by the repository README |
- `docs/plans/s2-assumptions.md:12` — **historical record; obsolete as current guidance** — plots; unknown requirements remain visible and false requirements are errors.
- `docs/plans/s2-assumptions.md:29` — **historical record; obsolete as current guidance** — - Plot capture/sampler: infer names from guards, enforce real domains at each
- `docs/plans/s2-assumptions.md:30` — **historical record; obsolete as current guidance** — sample, reject discrete integer-domain line plots and conditional bounds.
- `docs/plans/s2-assumptions.md:32` — **historical record; obsolete as current guidance** — capture/substitution, ambient-context isolation, plot samples and legacy outputs.
- `docs/plans/s2-assumptions.md:37` — **historical record; obsolete as current guidance** — Run full pytest with plotting, format/lint and strict mypy, targeted independent
- `docs/plans/s2-assumptions.md:47` — **historical record; obsolete as current guidance** — - Conditional calculus/solve and integer plotting require separate semantics.
- `docs/plans/s2-assumptions.md:71` — **historical record; obsolete as current guidance** — | 'uv sync --python 3.12 --extra plotting --offline' | 28 packages resolved; only project-version lock metadata changed |
- `docs/plans/s2-assumptions.md:72` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting pytest -q --tb=short' | 1132 passed in 16.42 s |
- `docs/plans/s2-assumptions.md:73` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff format --check .' | 74 files already formatted |
- `docs/plans/s2-assumptions.md:74` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff check .' | All checks passed |
- `docs/plans/s2-assumptions.md:75` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting mypy --strict .' | 62 source files clean |
- `docs/plans/s2-assumptions.md:76` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting python -m benchmarks.compatibility --reference <v05-checkout>/kernel --cases ../docs/benchmarks/data/s2-assumptions-cases.json --output ../docs/benchmarks/data/...
- `docs/plans/s2-assumptions.md:77` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting python -m benchmarks.conditions --suite assumptions --samples 30 --warmups 5 --output ../docs/benchmarks/data/s2-assumptions.json' | Warm scenario p95 0.250–0.4...
- `docs/plans/s2-assumptions.md:78` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting python -m lemma_host examples/assumptions.txt --output ../docs/examples/assumptions.svg' | Genuine SVG; explicit positive-domain/unknown-coverage warnings |
- `docs/plans/s2-assumptions.md:79` — **historical record; obsolete as current guidance** — | Same host command with '--output ../docs/examples/assumptions-preview.png' | Genuine PNG; visually inspected correct positive-only curve |
- `docs/reference/index.md:25` — **current removal/non-goal reference** — plotting. No plotting syntax is built in: 'plot' is an ordinary identifier.
- `docs/plans/todo.md:47` — **historical removal reference** — - Resync the Claude Project docs (stale since the plot removal).
- `kernel/specs/v0.6.md:37` — **historical record; obsolete as current guidance** — Calculus, summation, substitution and explicit plot variable binders keep their
- `kernel/specs/v0.6.md:62` — **historical record; obsolete as current guidance** — a function, plot, solution or collection is also rejected. Ordinary unconditioned
- `kernel/specs/v0.6.md:88` — **historical record; obsolete as current guidance** — ## Plotting
- `kernel/specs/v0.6.md:90` — **historical record; obsolete as current guidance** — 'plot(assuming(expr,positive(x)),x,lower,upper)' and plots of conditional scalar
- `kernel/specs/v0.6.md:93` — **historical record; obsolete as current guidance** — unconditional finite real scalars. Reject integer-domain line plots until discrete
- `kernel/specs/v0.6.md:94` — **historical record; obsolete as current guidance** — plot semantics exist. Scopes cannot wrap an entire plot; put the scope on its curve.
- `kernel/specs/v0.6.md:114` — **historical record; obsolete as current guidance** — plot filtering and discrete rejection; unsupported consumers error; existing full
- `docs/benchmarks/data/s1-legacy-compatibility.json:268` — **historical benchmark evidence** — "kernel/lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s1-legacy-compatibility.json:269` — **historical benchmark evidence** — "kernel/lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s1-legacy-compatibility.json:270` — **historical benchmark evidence** — "kernel/lemma_math/plotting.py": "e0878612802ebb5fa891c2dd6e9997c54ba0ac9602b4ba77fde0af5cc705c6aa",
- `docs/plans/repository-organization.md:17` — **historical record; obsolete as current guidance** — plot assets at their current paths. Preserve the original prototype and all raw
- `docs/plans/repository-organization.md:24` — **historical record; obsolete as current guidance** — suite with plotting plus formatter/linter/strict types, and obtain an independent
- `docs/plans/repository-organization.md:33` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting pytest -q --tb=short' | 936 passed in 15.86 s |
- `docs/plans/repository-organization.md:34` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff format --check .' | 63 files already formatted |
- `docs/plans/repository-organization.md:35` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff check .' | All checks passed |
- `docs/plans/repository-organization.md:36` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting mypy --strict .' | 53 source files clean |
- `docs/plans/repository-organization.md:43` — **historical record; obsolete as current guidance** — the new paths. Existing generated plots and public package paths are unchanged.
- `docs/benchmarks/data/s2-assumptions-compatibility.json:21` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s2-assumptions-compatibility.json:22` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s2-assumptions-compatibility.json:23` — **historical benchmark evidence** — "lemma_math/plotting.py": "c9eb608cf79e7f077b4fa2bce47e00444c4b1fb82b4ce80d332ecc6b948df9ea",
- `docs/benchmarks/data/s2-assumptions-compatibility.json:48` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "bd318c7d68a6944cc8a19160cd20db47b17991bb95f2d94e0fe37eb93c0a7540",
- `docs/benchmarks/data/s2-assumptions-compatibility.json:49` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s2-assumptions-compatibility.json:50` — **historical benchmark evidence** — "lemma_math/plotting.py": "b4d7fd216cb8e9f795171247e3290c2ef633ea8143b1298a2be70984d70f0226",
- `docs/benchmarks/s2-assumptions.md:9` — **historical record; obsolete as current guidance** — local refinement, requirement propagation and rendered summaries. Exclude plot
- `docs/benchmarks/s2-assumptions.md:10` — **historical record; obsolete as current guidance** — sampling/rendering, process startup and I/O. p95 is the inclusive percentile.
- `docs/benchmarks/s2-assumptions.md:18` — **historical record; obsolete as current guidance** — | Domain-restricted plot capture | 0.404 |
- `docs/benchmarks/s2-assumptions.md:23` — **historical record; obsolete as current guidance** — uv run --extra plotting python -m benchmarks.conditions --suite assumptions --samples 30 --warmups 5 --output ../docs/benchmarks/data/assumptions-local.json
- `docs/benchmarks/s2-assumptions.md:27` — **historical record; obsolete as current guidance** — latency bound for arbitrary algebra or sampling.
- `docs/benchmarks/s2-assumptions.md:42` — **historical record; obsolete as current guidance** — uv run --extra plotting python -m benchmarks.compatibility --reference /absolute/path/to/v05/kernel --cases ../docs/benchmarks/data/s2-assumptions-cases.json --output compatibility.json
- `docs/benchmarks/s2-assumptions.md:50` — **historical record; obsolete as current guidance** — guard retention/discharge, budget errors, diagnostic names and plot filtering.
- `docs/benchmarks/s2-assumptions.md:55` — **historical record; obsolete as current guidance** — SVG and PNG
- `docs/benchmarks/s2-assumptions.md:57` — **historical record; obsolete as current guidance** — positive x. Finite-sampling/unknown-domain warnings remain explicit. Full commands
- `docs/plans/s2-conditions.md:28` — **historical record; obsolete as current guidance** — - Operations/sampling: reject unresolved piecewise calculus until boundary-aware
- `docs/plans/s2-conditions.md:29` — **historical record; obsolete as current guidance** — semantics are specified; split known real piecewise switch points in plots.
- `docs/plans/s2-conditions.md:31` — **historical record; obsolete as current guidance** — independent truth tables and numeric plot oracles; update current release docs.
- `docs/plans/s2-conditions.md:35` — **historical record; obsolete as current guidance** — Run focused acceptance cases before implementation, then full pytest with plotting,
- `docs/plans/s2-conditions.md:39` — **historical record; obsolete as current guidance** — Export an actual piecewise plot through the existing host. No dependency changes.
- `docs/plans/s2-conditions.md:65` — **historical record; obsolete as current guidance** — | 'uv sync --python 3.12 --extra plotting --offline' | Resolved 28 packages; lock metadata changes only the local project version |
- `docs/plans/s2-conditions.md:66` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting pytest -q --tb=short' | 1036 passed in 16.50 s |
- `docs/plans/s2-conditions.md:67` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff format --check .' | 69 files already formatted |
- `docs/plans/s2-conditions.md:68` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting ruff check .' | All checks passed |
- `docs/plans/s2-conditions.md:69` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting mypy --strict .' | 58 source files clean |
- `docs/plans/s2-conditions.md:70` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting python -m benchmarks.compatibility --reference <v04-checkout>/kernel --cases ../docs/benchmarks/data/s1-legacy-compatibility.json --output ../docs/benchmarks/da...
- `docs/plans/s2-conditions.md:71` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting python -m benchmarks.conditions --samples 30 --warmups 5 --output ../docs/benchmarks/data/s2-conditions.json' | Local warm scenario p95 0.150–0.486 ms; excludes...
- `docs/plans/s2-conditions.md:72` — **historical record; obsolete as current guidance** — | 'uv run --extra plotting python -m lemma_host examples/conditions.txt --output ../docs/examples/conditions.svg' | Genuine SVG and expected finite-sampling/unknown warnings |
- `docs/plans/s2-conditions.md:73` — **historical record; obsolete as current guidance** — | Same export with '--output ../docs/examples/conditions-preview.png' | Genuine PNG; visually inspected correct clipped curve |
- `docs/vision.md:34` — **current removal/non-goal reference** — - Plotting and visualizations.
- `kernel/specs/v0.3.md:109` — **historical record; obsolete as current guidance** — exact. Plot inference uses evaluated scalar curves, never template metadata.
- `docs/benchmarks/s2-conditions.md:9` — **historical record; obsolete as current guidance** — lines, parsing, capture, evaluation and rendered summaries. They exclude plot
- `docs/benchmarks/s2-conditions.md:10` — **historical record; obsolete as current guidance** — sampling, image rendering, worker startup and I/O. p95 is the inclusive percentile.
- `docs/benchmarks/s2-conditions.md:18` — **historical record; obsolete as current guidance** — | Clip function definition and plot capture | 0.486 |
- `docs/benchmarks/s2-conditions.md:23` — **historical record; obsolete as current guidance** — uv run --extra plotting python -m benchmarks.conditions --samples 30 --warmups 5 --output ../docs/benchmarks/data/conditions-local.json
- `docs/benchmarks/s2-conditions.md:42` — **historical record; obsolete as current guidance** — uv run --extra plotting python -m benchmarks.compatibility --reference /absolute/path/to/v04/kernel --cases ../docs/benchmarks/data/s1-legacy-compatibility.json --output compatibility.json
- `docs/benchmarks/s2-conditions.md:46` — **historical record; obsolete as current guidance** — SVG and PNG
- `docs/benchmarks/s2-conditions.md:48` — **historical record; obsolete as current guidance** — sampling and unknown-coverage warnings remain visible; no plot is a continuity proof.
- `docs/benchmarks/data/s1-sampling.json:22` — **historical benchmark evidence** — "kernel/lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s1-sampling.json:23` — **historical benchmark evidence** — "kernel/lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s1-sampling.json:24` — **historical benchmark evidence** — "kernel/lemma_math/plotting.py": "e0878612802ebb5fa891c2dd6e9997c54ba0ac9602b4ba77fde0af5cc705c6aa",
- `docs/benchmarks/data/s1-sampling.json:48` — **historical benchmark evidence** — "sampling_scope": "sample_plot(captured_value, SamplingPolicy()) including bounded domain analysis, numeric evaluation and data construction",
- `docs/benchmarks/data/s1-sampling.json:52` — **historical benchmark evidence** — "Matplotlib rendering",
- `docs/benchmarks/data/s1-sampling.json:71` — **historical benchmark evidence** — "program": "plot(x^2)",
- `docs/benchmarks/data/s1-sampling.json:84` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-sampling.json:99` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity."
- `docs/benchmarks/data/s1-sampling.json:105` — **historical benchmark evidence** — "sampling_ms": 31.52670899999066
- `docs/benchmarks/data/s1-sampling.json:110` — **historical benchmark evidence** — "sampling_ms": 31.073916999957873
- `docs/benchmarks/data/s1-sampling.json:115` — **historical benchmark evidence** — "sampling_ms": 30.436458000167477
- `docs/benchmarks/data/s1-sampling.json:120` — **historical benchmark evidence** — "sampling_ms": 30.793832999961523
- `docs/benchmarks/data/s1-sampling.json:125` — **historical benchmark evidence** — "sampling_ms": 30.70233299990832
- `docs/benchmarks/data/s1-sampling.json:130` — **historical benchmark evidence** — "sampling_ms": 30.78437500016662
- `docs/benchmarks/data/s1-sampling.json:135` — **historical benchmark evidence** — "sampling_ms": 31.13925000002382
- `docs/benchmarks/data/s1-sampling.json:140` — **historical benchmark evidence** — "sampling_ms": 30.838708999908704
- `docs/benchmarks/data/s1-sampling.json:145` — **historical benchmark evidence** — "sampling_ms": 30.504332999953476
- `docs/benchmarks/data/s1-sampling.json:150` — **historical benchmark evidence** — "sampling_ms": 30.747249999876658
- `docs/benchmarks/data/s1-sampling.json:155` — **historical benchmark evidence** — "sampling_ms": 30.793833999950948
- `docs/benchmarks/data/s1-sampling.json:160` — **historical benchmark evidence** — "sampling_ms": 30.724957999836988
- `docs/benchmarks/data/s1-sampling.json:165` — **historical benchmark evidence** — "sampling_ms": 30.676915999947596
- `docs/benchmarks/data/s1-sampling.json:170` — **historical benchmark evidence** — "sampling_ms": 30.732582999917213
- `docs/benchmarks/data/s1-sampling.json:175` — **historical benchmark evidence** — "sampling_ms": 37.110541000174635
- `docs/benchmarks/data/s1-sampling.json:180` — **historical benchmark evidence** — "sampling_ms": 47.385957999949824
- `docs/benchmarks/data/s1-sampling.json:185` — **historical benchmark evidence** — "sampling_ms": 31.462959000009505
- `docs/benchmarks/data/s1-sampling.json:190` — **historical benchmark evidence** — "sampling_ms": 31.641499999977896
- `docs/benchmarks/data/s1-sampling.json:195` — **historical benchmark evidence** — "sampling_ms": 30.928874999972322
- `docs/benchmarks/data/s1-sampling.json:200` — **historical benchmark evidence** — "sampling_ms": 31.361874999902284
- `docs/benchmarks/data/s1-sampling.json:205` — **historical benchmark evidence** — "program": "plot(sin(x),x,-pi,pi)",
- `docs/benchmarks/data/s1-sampling.json:218` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-sampling.json:233` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity."
- `docs/benchmarks/data/s1-sampling.json:239` — **historical benchmark evidence** — "sampling_ms": 24.1566669999429
- `docs/benchmarks/data/s1-sampling.json:244` — **historical benchmark evidence** — "sampling_ms": 24.223624999876847
- `docs/benchmarks/data/s1-sampling.json:249` — **historical benchmark evidence** — "sampling_ms": 24.272082999914346
- `docs/benchmarks/data/s1-sampling.json:254` — **historical benchmark evidence** — "sampling_ms": 23.800416999847585
- `docs/benchmarks/data/s1-sampling.json:259` — **historical benchmark evidence** — "sampling_ms": 24.384709000059956
- `docs/benchmarks/data/s1-sampling.json:264` — **historical benchmark evidence** — "sampling_ms": 24.21033299992814
- `docs/benchmarks/data/s1-sampling.json:269` — **historical benchmark evidence** — "sampling_ms": 24.24404099997446
- `docs/benchmarks/data/s1-sampling.json:274` — **historical benchmark evidence** — "sampling_ms": 24.206207999895923
- `docs/benchmarks/data/s1-sampling.json:279` — **historical benchmark evidence** — "sampling_ms": 24.23333299998376
- `docs/benchmarks/data/s1-sampling.json:284` — **historical benchmark evidence** — "sampling_ms": 24.168624999902022
- `docs/benchmarks/data/s1-sampling.json:289` — **historical benchmark evidence** — "sampling_ms": 23.956959000088318
- `docs/benchmarks/data/s1-sampling.json:294` — **historical benchmark evidence** — "sampling_ms": 29.43316699997922
- `docs/benchmarks/data/s1-sampling.json:299` — **historical benchmark evidence** — "sampling_ms": 24.258333000034327
- `docs/benchmarks/data/s1-sampling.json:304` — **historical benchmark evidence** — "sampling_ms": 24.29695899991202
- `docs/benchmarks/data/s1-sampling.json:309` — **historical benchmark evidence** — "sampling_ms": 23.9784170000803
- `docs/benchmarks/data/s1-sampling.json:314` — **historical benchmark evidence** — "sampling_ms": 23.750999999947453
- `docs/benchmarks/data/s1-sampling.json:319` — **historical benchmark evidence** — "sampling_ms": 24.23479200001566
- `docs/benchmarks/data/s1-sampling.json:324` — **historical benchmark evidence** — "sampling_ms": 26.236791999963316
- `docs/benchmarks/data/s1-sampling.json:329` — **historical benchmark evidence** — "sampling_ms": 24.595666999857713
- `docs/benchmarks/data/s1-sampling.json:334` — **historical benchmark evidence** — "sampling_ms": 24.125541000103112
- `docs/benchmarks/data/s1-sampling.json:339` — **historical benchmark evidence** — "program": "plot([sin(x),cos(x)],x,-pi,pi)",
- `docs/benchmarks/data/s1-sampling.json:352` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-sampling.json:367` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity."
- `docs/benchmarks/data/s1-sampling.json:373` — **historical benchmark evidence** — "sampling_ms": 45.701999999891996
- `docs/benchmarks/data/s1-sampling.json:378` — **historical benchmark evidence** — "sampling_ms": 44.714375000012296
- `docs/benchmarks/data/s1-sampling.json:383` — **historical benchmark evidence** — "sampling_ms": 44.973541999979716
- `docs/benchmarks/data/s1-sampling.json:388` — **historical benchmark evidence** — "sampling_ms": 50.6324160000986
- `docs/benchmarks/data/s1-sampling.json:393` — **historical benchmark evidence** — "sampling_ms": 44.93920799995976
- `docs/benchmarks/data/s1-sampling.json:398` — **historical benchmark evidence** — "sampling_ms": 45.42141599995375
- `docs/benchmarks/data/s1-sampling.json:403` — **historical benchmark evidence** — "sampling_ms": 45.208542000182206
- `docs/benchmarks/data/s1-sampling.json:408` — **historical benchmark evidence** — "sampling_ms": 44.885792000059155
- `docs/benchmarks/data/s1-sampling.json:413` — **historical benchmark evidence** — "sampling_ms": 45.26412499990329
- `docs/benchmarks/data/s1-sampling.json:418` — **historical benchmark evidence** — "sampling_ms": 45.403333999956885
- `docs/benchmarks/data/s1-sampling.json:423` — **historical benchmark evidence** — "sampling_ms": 45.14649999987341
- `docs/benchmarks/data/s1-sampling.json:428` — **historical benchmark evidence** — "sampling_ms": 45.11695900009727
- `docs/benchmarks/data/s1-sampling.json:433` — **historical benchmark evidence** — "sampling_ms": 44.98454200006563
- `docs/benchmarks/data/s1-sampling.json:438` — **historical benchmark evidence** — "sampling_ms": 45.04737499996736
- `docs/benchmarks/data/s1-sampling.json:443` — **historical benchmark evidence** — "sampling_ms": 50.339042000132395
- `docs/benchmarks/data/s1-sampling.json:448` — **historical benchmark evidence** — "sampling_ms": 45.643874999996115
- `docs/benchmarks/data/s1-sampling.json:453` — **historical benchmark evidence** — "sampling_ms": 45.41716600010659
- `docs/benchmarks/data/s1-sampling.json:458` — **historical benchmark evidence** — "sampling_ms": 45.08537500009879
- `docs/benchmarks/data/s1-sampling.json:463` — **historical benchmark evidence** — "sampling_ms": 45.611833000066326
- `docs/benchmarks/data/s1-sampling.json:468` — **historical benchmark evidence** — "sampling_ms": 44.82837499995185
- `docs/benchmarks/data/s1-sampling.json:473` — **historical benchmark evidence** — "program": "plot(1/x,x,-1,1)",
- `docs/benchmarks/data/s1-sampling.json:486` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-sampling.json:501` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity.",
- `docs/benchmarks/data/s1-sampling.json:508` — **historical benchmark evidence** — "sampling_ms": 87.32158299994808
- `docs/benchmarks/data/s1-sampling.json:513` — **historical benchmark evidence** — "sampling_ms": 87.5656660000459
- `docs/benchmarks/data/s1-sampling.json:518` — **historical benchmark evidence** — "sampling_ms": 83.06204199993772
- `docs/benchmarks/data/s1-sampling.json:523` — **historical benchmark evidence** — "sampling_ms": 87.73599999994985
- `docs/benchmarks/data/s1-sampling.json:528` — **historical benchmark evidence** — "sampling_ms": 82.3944589999428
- `docs/benchmarks/data/s1-sampling.json:533` — **historical benchmark evidence** — "sampling_ms": 83.76008300001558
- `docs/benchmarks/data/s1-sampling.json:538` — **historical benchmark evidence** — "sampling_ms": 84.65124999997897
- `docs/benchmarks/data/s1-sampling.json:543` — **historical benchmark evidence** — "sampling_ms": 82.57229199989524
- `docs/benchmarks/data/s1-sampling.json:548` — **historical benchmark evidence** — "sampling_ms": 82.08812499992746
- `docs/benchmarks/data/s1-sampling.json:553` — **historical benchmark evidence** — "sampling_ms": 82.0194170000832
- `docs/benchmarks/data/s1-sampling.json:558` — **historical benchmark evidence** — "sampling_ms": 82.02345800009425
- `docs/benchmarks/data/s1-sampling.json:563` — **historical benchmark evidence** — "sampling_ms": 82.31004200001735
- `docs/benchmarks/data/s1-sampling.json:568` — **historical benchmark evidence** — "sampling_ms": 82.03695800011701
- `docs/benchmarks/data/s1-sampling.json:573` — **historical benchmark evidence** — "sampling_ms": 82.06820800000969
- `docs/benchmarks/data/s1-sampling.json:578` — **historical benchmark evidence** — "sampling_ms": 82.35424999998031
- `docs/benchmarks/data/s1-sampling.json:583` — **historical benchmark evidence** — "sampling_ms": 82.2558330000902
- `docs/benchmarks/data/s1-sampling.json:588` — **historical benchmark evidence** — "sampling_ms": 81.98624999999993
- `docs/benchmarks/data/s1-sampling.json:593` — **historical benchmark evidence** — "sampling_ms": 82.1891670000241
- `docs/benchmarks/data/s1-sampling.json:598` — **historical benchmark evidence** — "sampling_ms": 81.59262499998476
- `docs/benchmarks/data/s1-sampling.json:603` — **historical benchmark evidence** — "sampling_ms": 87.09254200016403
- `docs/benchmarks/data/s1-sampling.json:608` — **historical benchmark evidence** — "program": "plot(tan(x),x,-pi,pi)",
- `docs/benchmarks/data/s1-sampling.json:621` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-sampling.json:636` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity.",
- `docs/benchmarks/data/s1-sampling.json:643` — **historical benchmark evidence** — "sampling_ms": 292.17612499996903
- `docs/benchmarks/data/s1-sampling.json:648` — **historical benchmark evidence** — "sampling_ms": 296.2230839998483
- `docs/benchmarks/data/s1-sampling.json:653` — **historical benchmark evidence** — "sampling_ms": 288.4158330000446
- `docs/benchmarks/data/s1-sampling.json:658` — **historical benchmark evidence** — "sampling_ms": 288.34837499994137
- `docs/benchmarks/data/s1-sampling.json:663` — **historical benchmark evidence** — "sampling_ms": 291.00900000003094
- `docs/benchmarks/data/s1-sampling.json:668` — **historical benchmark evidence** — "sampling_ms": 291.08512500010875
- `docs/benchmarks/data/s1-sampling.json:673` — **historical benchmark evidence** — "sampling_ms": 289.2622090000714
- `docs/benchmarks/data/s1-sampling.json:678` — **historical benchmark evidence** — "sampling_ms": 289.6035410001332
- `docs/benchmarks/data/s1-sampling.json:683` — **historical benchmark evidence** — "sampling_ms": 290.7089579998683
- `docs/benchmarks/data/s1-sampling.json:688` — **historical benchmark evidence** — "sampling_ms": 296.0805000000164
- `docs/benchmarks/data/s1-sampling.json:693` — **historical benchmark evidence** — "sampling_ms": 292.8362499999366
- `docs/benchmarks/data/s1-sampling.json:698` — **historical benchmark evidence** — "sampling_ms": 314.76583399989977
- `docs/benchmarks/data/s1-sampling.json:703` — **historical benchmark evidence** — "sampling_ms": 300.08316599992213
- `docs/benchmarks/data/s1-sampling.json:708` — **historical benchmark evidence** — "sampling_ms": 291.717042000073
- `docs/benchmarks/data/s1-sampling.json:713` — **historical benchmark evidence** — "sampling_ms": 293.18445800004156
- `docs/benchmarks/data/s1-sampling.json:718` — **historical benchmark evidence** — "sampling_ms": 290.4460830000062
- `docs/benchmarks/data/s1-sampling.json:723` — **historical benchmark evidence** — "sampling_ms": 312.1491250001327
- `docs/benchmarks/data/s1-sampling.json:728` — **historical benchmark evidence** — "sampling_ms": 292.36762499999713
- `docs/benchmarks/data/s1-sampling.json:733` — **historical benchmark evidence** — "sampling_ms": 290.1382919999378
- `docs/benchmarks/data/s1-sampling.json:738` — **historical benchmark evidence** — "sampling_ms": 287.6395830001002
- `docs/benchmarks/data/s1-sampling.json:743` — **historical benchmark evidence** — "program": "plot(sin(200x),x,0,2pi)",
- `docs/benchmarks/data/s1-sampling.json:756` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-sampling.json:771` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity.",
- `docs/benchmarks/data/s1-sampling.json:772` — **historical benchmark evidence** — "Sampling budget exhausted; coverage is unknown.",
- `docs/benchmarks/data/s1-sampling.json:779` — **historical benchmark evidence** — "sampling_ms": 360.674458999938
- `docs/benchmarks/data/s1-sampling.json:784` — **historical benchmark evidence** — "sampling_ms": 355.2036250000583
- `docs/benchmarks/data/s1-sampling.json:789` — **historical benchmark evidence** — "sampling_ms": 350.53800000014235
- `docs/benchmarks/data/s1-sampling.json:794` — **historical benchmark evidence** — "sampling_ms": 350.96408300000803
- `docs/benchmarks/data/s1-sampling.json:799` — **historical benchmark evidence** — "sampling_ms": 356.39129100013633
- `docs/benchmarks/data/s1-sampling.json:804` — **historical benchmark evidence** — "sampling_ms": 347.7290829998765
- `docs/benchmarks/data/s1-sampling.json:809` — **historical benchmark evidence** — "sampling_ms": 345.4329169999255
- `docs/benchmarks/data/s1-sampling.json:814` — **historical benchmark evidence** — "sampling_ms": 348.2794169999579
- `docs/benchmarks/data/s1-sampling.json:819` — **historical benchmark evidence** — "sampling_ms": 349.2061659999308
- `docs/benchmarks/data/s1-sampling.json:824` — **historical benchmark evidence** — "sampling_ms": 357.53937499998756
- `docs/benchmarks/data/s1-sampling.json:829` — **historical benchmark evidence** — "sampling_ms": 376.87099999993734
- `docs/benchmarks/data/s1-sampling.json:834` — **historical benchmark evidence** — "sampling_ms": 359.29141700012224
- `docs/benchmarks/data/s1-sampling.json:839` — **historical benchmark evidence** — "sampling_ms": 349.915916999862
- `docs/benchmarks/data/s1-sampling.json:844` — **historical benchmark evidence** — "sampling_ms": 348.6595409999609
- `docs/benchmarks/data/s1-sampling.json:849` — **historical benchmark evidence** — "sampling_ms": 348.5418750001372
- `docs/benchmarks/data/s1-sampling.json:854` — **historical benchmark evidence** — "sampling_ms": 349.29524999984096
- `docs/benchmarks/data/s1-sampling.json:859` — **historical benchmark evidence** — "sampling_ms": 348.1812910001736
- `docs/benchmarks/data/s1-sampling.json:864` — **historical benchmark evidence** — "sampling_ms": 348.68712499996946
- `docs/benchmarks/data/s1-sampling.json:869` — **historical benchmark evidence** — "sampling_ms": 355.9016669998982
- `docs/benchmarks/data/s1-sampling.json:874` — **historical benchmark evidence** — "sampling_ms": 349.8112920001404
- `kernel/specs/v0.7.md:1` — **current removal/non-goal reference** — # v0.7: Exact calculation without plotting
- `kernel/specs/v0.7.md:3` — **current removal/non-goal reference** — This version removes plotting from the language and supersedes the plotting
- `kernel/specs/v0.7.md:6` — **current removal/non-goal reference** — 'plot' is an ordinary identifier, not a reserved form or built-in. It can be
- `kernel/specs/v0.7.md:10` — **current removal/non-goal reference** — plot=3
- `kernel/specs/v0.7.md:11` — **current removal/non-goal reference** — plot+1                 # 4
- `kernel/specs/v0.7.md:12` — **current removal/non-goal reference** — plot(x)=x^2
- `kernel/specs/v0.7.md:13` — **current removal/non-goal reference** — plot(3)                # 9
- `kernel/specs/v0.7.md:14` — **current removal/non-goal reference** — f(plot)=plot+1
- `kernel/specs/v0.7.md:18` — **current removal/non-goal reference** — Calls to an undefined 'plot' follow the ordinary rules for an undefined
- `kernel/specs/v0.7.md:23` — **current removal/non-goal reference** — - v0.4 plot syntax and arities, implicit variable and default-domain inference,
- `kernel/specs/v0.7.md:24` — **current removal/non-goal reference** — explicit plot binders and bounds, capture, curve validation, source identity,
- `kernel/specs/v0.7.md:25` — **current removal/non-goal reference** — 'PlotValue', presentation and host rendering.
- `kernel/specs/v0.7.md:26` — **current removal/non-goal reference** — - v0.4 finite numerical sampling, sampling policy, limits, segments, gaps,
- `kernel/specs/v0.7.md:27` — **current removal/non-goal reference** — coverage and warnings, including deferred sampling and plot aliases.
- `kernel/specs/v0.7.md:28` — **current removal/non-goal reference** — - v0.5 piecewise switch-point segmentation and conditional plot sampling.
- `kernel/specs/v0.7.md:29` — **current removal/non-goal reference** — - v0.6 assumption-restricted plot domains, requirement-filtered sampling,
- `kernel/specs/v0.7.md:30` — **current removal/non-goal reference** — discrete-plot rejection and plot-specific assumption restrictions.
- `kernel/specs/v0.7.md:34` — **current removal/non-goal reference** — not introduce a replacement plotting API.
- `docs/benchmarks/data/s2-assumptions-cases.json:291` — **historical benchmark evidence** — "source": "# Explicit predicates and guarded scalar calculations\npositive(x)=x>0\npositive(3)\npositive(-1)\nsafe(x)=piecewise(1/x,x!=0,0)\nsafe(0)\nsafe(2)\nabsval(x)=piecewise(-x,x<0,x...
- `docs/benchmarks/data/s2-conditions.json:8` — **historical benchmark evidence** — "scope": "Warm process; clear SymPy cache before each new Session; includes all scenario lines, parsing/capture/evaluation/rendered summaries. Excludes sampling, image rendering, host sta...
- `docs/benchmarks/data/s2-conditions.json:20` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s2-conditions.json:21` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s2-conditions.json:22` — **historical benchmark evidence** — "lemma_math/plotting.py": "c9eb608cf79e7f077b4fa2bce47e00444c4b1fb82b4ce80d332ecc6b948df9ea",
- `docs/benchmarks/data/s2-conditions.json:185` — **historical benchmark evidence** — "program": "clip(x)=piecewise(-1,x < -1,1,x > 1,x)\nplot(clip(x),x,-3,3)",
- `docs/decisions/0008-vscode-and-jupyter-hosts.md:27` — **historical superseded ADR** — Matplotlib remains the separate optional renderer under ADR 0005. They do not
- `docs/decisions/0008-vscode-and-jupyter-hosts.md:32` — **historical superseded ADR** — plus optional PNG. Errors carry Lemma coordinates/suggestions, not Python traces.
- `docs/decisions/0008-vscode-and-jupyter-hosts.md:33` — **historical superseded ADR** — Since host v0.1.1, plot output contains PNG and a plain-text fallback, without a
- `docs/decisions/0008-vscode-and-jupyter-hosts.md:35` — **historical superseded ADR** — prefers LaTeX to PNG. Other mathematical outputs retain text/LaTeX. Pure-core
- `docs/decisions/0008-vscode-and-jupyter-hosts.md:36` — **historical superseded ADR** — plot presentations are unchanged.
- `docs/decisions/0008-vscode-and-jupyter-hosts.md:78` — **historical superseded ADR** — Matplotlib retains its existing optional role under ADR 0005. These packages are
- `docs/benchmarks/data/s1-integration.json:8` — **historical benchmark evidence** — "matplotlib": "3.11.2",
- `docs/benchmarks/data/s1-integration.json:21` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s1-integration.json:22` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s1-integration.json:23` — **historical benchmark evidence** — "lemma_math/plotting.py": "e0878612802ebb5fa891c2dd6e9997c54ba0ac9602b4ba77fde0af5cc705c6aa",
- `docs/benchmarks/data/s1-integration.json:42` — **historical benchmark evidence** — "policy": "Default SamplingPolicy; clear SymPy cache before each capture/sample pair.",
- `docs/benchmarks/data/s1-integration.json:46` — **historical benchmark evidence** — "rendering_scope": "Warm renderer on precomputed default x^2 data; no sampling or file I/O.",
- `docs/benchmarks/data/s1-integration.json:47` — **historical benchmark evidence** — "cold_cli_scope": "Fresh CLI interpreter plus owned worker, sampling, SVG and export; host font cache primed by a separately timed first run.",
- `docs/benchmarks/data/s1-integration.json:51` — **historical benchmark evidence** — "source": "plot(x^2)",
- `docs/benchmarks/data/s1-integration.json:78` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-integration.json:207` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity."
- `docs/benchmarks/data/s1-integration.json:211` — **historical benchmark evidence** — "source": "plot(sin(x),x,-pi,pi)",
- `docs/benchmarks/data/s1-integration.json:238` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-integration.json:367` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity."
- `docs/benchmarks/data/s1-integration.json:371` — **historical benchmark evidence** — "source": "plot([sin(x),cos(x)],x,-pi,pi)",
- `docs/benchmarks/data/s1-integration.json:398` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-integration.json:527` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity."
- `docs/benchmarks/data/s1-integration.json:531` — **historical benchmark evidence** — "source": "plot(1/x,x,-1,1)",
- `docs/benchmarks/data/s1-integration.json:558` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-integration.json:687` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity.",
- `docs/benchmarks/data/s1-integration.json:692` — **historical benchmark evidence** — "source": "plot(tan(x),x,-pi,pi)",
- `docs/benchmarks/data/s1-integration.json:719` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-integration.json:848` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity.",
- `docs/benchmarks/data/s1-integration.json:853` — **historical benchmark evidence** — "source": "plot(sin(200x),x,0,2pi)",
- `docs/benchmarks/data/s1-integration.json:880` — **historical benchmark evidence** — "sampling": {
- `docs/benchmarks/data/s1-integration.json:1009` — **historical benchmark evidence** — "Finite sampling cannot certify all features or continuity.",
- `docs/benchmarks/data/s1-integration.json:1010` — **historical benchmark evidence** — "Sampling budget exhausted; coverage is unknown.",
- `docs/benchmarks/data/s1-integration.json:1016` — **historical benchmark evidence** — "png": {
- `docs/benchmarks/data/s1-integration.json:1041` — **historical benchmark evidence** — "image_bytes": 35881
- `docs/benchmarks/data/s1-integration.json:1043` — **historical benchmark evidence** — "svg": {
- `docs/benchmarks/data/s1-integration.json:1068` — **historical benchmark evidence** — "image_bytes": 31792
- `docs/benchmarks/data/s1-integration.json:1082` — **historical benchmark evidence** — "limits": "Local measurements; finite sampling is not certified; cold n is small; concurrent local work may affect timings.",
- `docs/benchmarks/data/s1-integration.json:1083` — **historical benchmark evidence** — "sampling_policy": {
- `docs/benchmarks/data/s2-legacy-compatibility.json:20` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s2-legacy-compatibility.json:21` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s2-legacy-compatibility.json:22` — **historical benchmark evidence** — "lemma_math/plotting.py": "e0878612802ebb5fa891c2dd6e9997c54ba0ac9602b4ba77fde0af5cc705c6aa",
- `docs/benchmarks/data/s2-legacy-compatibility.json:46` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "4a58766ed13de9fb6485e22e770183e07d7b31907e33b44dd033784426ca231c",
- `docs/benchmarks/data/s2-legacy-compatibility.json:47` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s2-legacy-compatibility.json:48` — **historical benchmark evidence** — "lemma_math/plotting.py": "c9eb608cf79e7f077b4fa2bce47e00444c4b1fb82b4ce80d332ecc6b948df9ea",
- `docs/benchmarks/data/s2-assumptions.json:10` — **historical benchmark evidence** — "scope": "Warm process; clear SymPy cache before each new Session; includes all scenario lines, parsing/capture/evaluation/rendered summaries. Excludes sampling, image rendering, host sta...
- `docs/benchmarks/data/s2-assumptions.json:23` — **historical benchmark evidence** — "lemma_math/plot_capture.py": "bd318c7d68a6944cc8a19160cd20db47b17991bb95f2d94e0fe37eb93c0a7540",
- `docs/benchmarks/data/s2-assumptions.json:24` — **historical benchmark evidence** — "lemma_math/plot_data.py": "dcdfd708cca77ace8be7ef020269db377177fbe671eb4834b63dea3e538c4456",
- `docs/benchmarks/data/s2-assumptions.json:25` — **historical benchmark evidence** — "lemma_math/plotting.py": "b4d7fd216cb8e9f795171247e3290c2ef633ea8143b1298a2be70984d70f0226",
- `docs/benchmarks/data/s2-assumptions.json:188` — **historical benchmark evidence** — "program": "plot(assuming(sqrt(x^2),positive(x)),x,-2,2)",
- `docs/decisions/0004-plot-values-and-host-rendering.md:1` — **historical superseded ADR** — # 0004: Plot values, bounded sampling and host rendering
- `docs/decisions/0004-plot-values-and-host-rendering.md:9` — **historical superseded ADR** — Plotting is the first new feature priority. Users should write 'plot(x^2)' or
- `docs/decisions/0004-plot-values-and-host-rendering.md:10` — **historical superseded ADR** — 'plot(f(x))' and see a graph. The current core returns immutable mathematical
- `docs/decisions/0004-plot-values-and-host-rendering.md:11` — **historical superseded ADR** — values, text/LaTeX snapshots and errors. Before v0.4 it had no plot value.
- `docs/decisions/0004-plot-values-and-host-rendering.md:17` — **historical superseded ADR** — sampling limits. This proposal keeps the [current architecture](../docs/architecture.md)
- `docs/decisions/0004-plot-values-and-host-rendering.md:23` — **historical superseded ADR** — source -> parser binding form -> immutable captured PlotValue
- `docs/decisions/0004-plot-values-and-host-rendering.md:24` — **historical superseded ADR** — -> pure bounded sample_plot(policy)
- `docs/decisions/0004-plot-values-and-host-rendering.md:25` — **historical superseded ADR** — -> PlotData with segments, gaps and diagnostics
- `docs/decisions/0004-plot-values-and-host-rendering.md:29` — **historical superseded ADR** — These are implemented public values/data and the pure 'sample_plot' function.
- `docs/decisions/0004-plot-values-and-host-rendering.md:31` — **historical superseded ADR** — - 'PlotValue' owns a captured expression snapshot, binder, exact interval and
- `docs/decisions/0004-plot-values-and-host-rendering.md:35` — **historical superseded ADR** — - 'SamplingPolicy' specifies the algorithm version, working precision, tolerance
- `docs/decisions/0004-plot-values-and-host-rendering.md:36` — **historical superseded ADR** — and allocation/evaluation limits. Sampling does no I/O and has no global state.
- `docs/decisions/0004-plot-values-and-host-rendering.md:37` — **historical superseded ADR** — - 'PlotData' exposes only renderer-independent finite real segments, labels,
- `docs/decisions/0004-plot-values-and-host-rendering.md:40` — **historical superseded ADR** — - A host adapter owns Matplotlib/Plotly figures, resources, image bytes, export
- `docs/decisions/0004-plot-values-and-host-rendering.md:44` — **historical superseded ADR** — Use Matplotlib's explicit Figure/canvas API for headless PNG/SVG under
- `docs/decisions/0004-plot-values-and-host-rendering.md:45` — **historical superseded ADR** — [ADR 0005](../docs/decisions/0005-matplotlib-plot-host.md). Plotly remains future work. See the
- `docs/decisions/0004-plot-values-and-host-rendering.md:46` — **historical superseded ADR** — [Matplotlib API guide](https://matplotlib.org/stable/users/explain/figure/api_interfaces.html)
- `docs/decisions/0004-plot-values-and-host-rendering.md:47` — **historical superseded ADR** — and [Plotly offline HTML export](https://plotly.com/python/interactive-html-export/).
- `docs/decisions/0004-plot-values-and-host-rendering.md:52` — **historical superseded ADR** — 'PlotValue'; do not smuggle plots into 'ScalarValue' or 'MathValue'.
- `docs/decisions/0004-plot-values-and-host-rendering.md:53` — **historical superseded ADR** — 2. Keep 'evaluate' returning its existing outer result union. A successful plot
- `docs/decisions/0004-plot-values-and-host-rendering.md:54` — **historical superseded ADR** — can be a 'ValueResult' whose 'value' is a 'PlotValue' and whose existing
- `docs/decisions/0004-plot-values-and-host-rendering.md:58` — **historical superseded ADR** — 3. Keep 'eval_line' and 'run' as the existing display-oriented APIs. For plots they
- `docs/decisions/0004-plot-values-and-host-rendering.md:61` — **historical superseded ADR** — 4. Capture/validate/render a summary before committing 'p=plot(...)'. Optional
- `docs/decisions/0004-plot-values-and-host-rendering.md:67` — **historical superseded ADR** — Initially allow plots as top-level values/aliases; reject arithmetic, numeric
- `docs/decisions/0004-plot-values-and-host-rendering.md:71` — **historical superseded ADR** — The v0.4 specification separates construction and sampling. Construction succeeds without
- `docs/decisions/0004-plot-values-and-host-rendering.md:72` — **historical superseded ADR** — expensive sampling; a sampling result returns data or a typed located diagnostic.
- `docs/decisions/0004-plot-values-and-host-rendering.md:74` — **historical superseded ADR** — A later sampling failure does not undo an already committed plot binding. Source
- `docs/decisions/0004-plot-values-and-host-rendering.md:85` — **historical superseded ADR** — The name 'plot' is reserved in v0.4; earlier bindings need renaming. No
- `docs/decisions/0004-plot-values-and-host-rendering.md:86` — **historical superseded ADR** — global plotting variable or general keyword-argument grammar is introduced here.
- `docs/decisions/0004-plot-values-and-host-rendering.md:88` — **historical superseded ADR** — Preserve exact expressions until numeric sampling. Do not silently project
- `docs/decisions/0004-plot-values-and-host-rendering.md:94` — **historical superseded ADR** — isolation with deadlines/cancellation for sampling and symbolic domain analysis;
- `docs/decisions/0004-plot-values-and-host-rendering.md:97` — **historical superseded ADR** — Initial sampling should use direct numeric substitution/evaluation on owned
- `docs/decisions/0004-plot-values-and-host-rendering.md:107` — **historical superseded ADR** — changes, aliasing behavior and legacy summaries in a plotting spec.
- `docs/decisions/0004-plot-values-and-host-rendering.md:108` — **historical superseded ADR** — - Verify direct-expression/function plots, shadowing, capture and failed-definition
- `docs/decisions/0004-plot-values-and-host-rendering.md:112` — **historical superseded ADR** — - Show a headless exported plot and a local viewing workflow through a minimal
- `docs/decisions/0004-plot-values-and-host-rendering.md:114` — **historical superseded ADR** — - Measure capture, sampling, rendering and cold start separately. Keep existing
- `docs/decisions/0004-plot-values-and-host-rendering.md:115` — **historical superseded ADR** — expression budgets; establish a measured plot budget rather than claiming the
- `docs/decisions/0004-plot-values-and-host-rendering.md:116` — **historical superseded ADR** — existing 200 ms test applies to all plots.
- `docs/decisions/0004-plot-values-and-host-rendering.md:120` — **historical superseded ADR** — Direct substitution may be too slow for dense/interactively resampled plots; the
- `docs/decisions/0012-exact-calculation-only.md:7` — **current removal/non-goal reference** — Lemma is a language for exact calculation. Plotting, plot sampling and plot
- `docs/decisions/0012-exact-calculation-only.md:8` — **current removal/non-goal reference** — rendering are out of scope. The language no longer reserves 'plot'; users may
- `docs/decisions/0012-exact-calculation-only.md:13` — **current removal/non-goal reference** — This decision supersedes [ADR 0004](../docs/decisions/0004-plot-values-and-host-rendering.md) and
- `docs/decisions/0012-exact-calculation-only.md:14` — **current removal/non-goal reference** — [ADR 0005](../docs/decisions/0005-matplotlib-plot-host.md). Those decisions and historical language
- `docs/decisions/0005-matplotlib-plot-host.md:1` — **historical superseded ADR** — # 0005: Optional Matplotlib host and isolated plot export
- `docs/decisions/0005-matplotlib-plot-host.md:8` — **historical superseded ADR** — [ADR 0004](../docs/decisions/0004-plot-values-and-host-rendering.md) separates captured plot values,
- `docs/decisions/0005-matplotlib-plot-host.md:9` — **historical superseded ADR** — pure sampling and host-owned rendering. S1 needs an actual local export workflow
- `docs/decisions/0005-matplotlib-plot-host.md:14` — **historical superseded ADR** — Add 'matplotlib>=3.10,<4' only to the optional 'plotting' extra. The lock file pins
- `docs/decisions/0005-matplotlib-plot-host.md:15` — **historical superseded ADR** — the resolved dependency tree; the implementation environment uses Matplotlib
- `docs/decisions/0005-matplotlib-plot-host.md:17` — **historical superseded ADR** — 'lemma_math' never imports 'lemma_host' or Matplotlib.
- `docs/decisions/0005-matplotlib-plot-host.md:19` — **historical superseded ADR** — Use Matplotlib's explicit 'Figure', 'FigureCanvasAgg' and 'FigureCanvasSVG' APIs
- `docs/decisions/0005-matplotlib-plot-host.md:20` — **historical superseded ADR** — for headless PNG/SVG. These APIs are documented in the
- `docs/decisions/0005-matplotlib-plot-host.md:21` — **historical superseded ADR** — [CanvasAgg example](https://matplotlib.org/stable/gallery/user_interfaces/canvasagg.html)
- `docs/decisions/0005-matplotlib-plot-host.md:22` — **historical superseded ADR** — and [backend reference](https://matplotlib.org/stable/api/backend_agg_api.html).
- `docs/decisions/0005-matplotlib-plot-host.md:23` — **historical superseded ADR** — The host imports the renderer lazily. It never imports 'pyplot', changes the global
- `docs/decisions/0005-matplotlib-plot-host.md:28` — **historical superseded ADR** — 'python -m lemma_host' accepts a UTF-8 file or '--expr', a PNG/SVG '--output', and a
- `docs/decisions/0005-matplotlib-plot-host.md:29` — **historical superseded ADR** — '--timeout'. A fresh owned subprocess evaluates the whole program, samples plots
- `docs/decisions/0005-matplotlib-plot-host.md:30` — **historical superseded ADR** — and renders images under a single deadline. The parent sends JSON source/policy,
- `docs/decisions/0005-matplotlib-plot-host.md:31` — **historical superseded ADR** — receives bounded JSON/base64 image bytes, and exports only after complete success.
- `docs/decisions/0005-matplotlib-plot-host.md:34` — **historical superseded ADR** — matching is used. A worker error or timeout produces no image files. All sampling
- `docs/decisions/0005-matplotlib-plot-host.md:36` — **historical superseded ADR** — sampling is an explicit error, never a successful blank graph.
- `docs/decisions/0005-matplotlib-plot-host.md:43` — **historical superseded ADR** — The host reuses only Matplotlib's font files in a private user cache (macOS
- `docs/decisions/0005-matplotlib-plot-host.md:44` — **historical superseded ADR** — '~/Library/Caches/Lemma/matplotlib', user-local application cache on Windows,
- `docs/decisions/0005-matplotlib-plot-host.md:45` — **historical superseded ADR** — XDG cache on Linux). 'LEMMA_PLOT_CACHE' overrides the location. This is host-owned
- `docs/decisions/0005-matplotlib-plot-host.md:51` — **historical superseded ADR** — Limits are 1 MiB UTF-8 source, 16 plot results, 32768 rendered points per result,
- `docs/decisions/0005-matplotlib-plot-host.md:52` — **historical superseded ADR** — 8 MiB per image, 16 MiB total image bytes and 24 MiB worker JSON. The deadline
- `docs/decisions/0005-matplotlib-plot-host.md:53` — **historical superseded ADR** — defaults to 30 seconds and is configurable up to 3600 seconds. Multiple plots use
- `docs/decisions/0005-matplotlib-plot-host.md:54` — **historical superseded ADR** — deterministic 'name-1.svg', 'name-2.svg', etc. Each completed file is replaced
- `docs/decisions/0005-matplotlib-plot-host.md:56` — **historical superseded ADR** — during a multiple-file replacement can leave a subset of completed images; this is
- `docs/decisions/0005-matplotlib-plot-host.md:61` — **historical superseded ADR** — Matplotlib's [license documentation](https://matplotlib.org/stable/project/license.html)
- `docs/decisions/0005-matplotlib-plot-host.md:64` — **historical superseded ADR** — No Matplotlib code is modified or vendored. Official
- `docs/decisions/0005-matplotlib-plot-host.md:65` — **historical superseded ADR** — [installation guidance](https://matplotlib.org/stable/install/index.html) provides
- `docs/decisions/0005-matplotlib-plot-host.md:66` — **historical superseded ADR** — macOS, Windows and Linux wheels and documents noninteractive Agg/SVG backends.
- `docs/decisions/0005-matplotlib-plot-host.md:71` — **historical superseded ADR** — and transitive dependencies are brought in for plotting; none is a core dependency:
- `docs/decisions/0005-matplotlib-plot-host.md:75` — **historical superseded ADR** — | Matplotlib | 3.11.2 | PSF-based Matplotlib terms; bundled component/font notices |
- `docs/decisions/0005-matplotlib-plot-host.md:92` — **historical superseded ADR** — Host acceptance tests cover genuine PNG/SVG output, literal escaped labels, no TeX,
- `docs/decisions/0005-matplotlib-plot-host.md:93` — **historical superseded ADR** — no 'pyplot' import or global style changes, missing optional renderer, finite-data
- `docs/decisions/0005-matplotlib-plot-host.md:95` — **historical superseded ADR** — end-to-end direct/function plots with original diagnostic locations and warnings.
- `docs/decisions/0005-matplotlib-plot-host.md:96` — **historical superseded ADR** — Image bytes are not mathematical correctness or cross-version image goldens;
- `docs/decisions/0005-matplotlib-plot-host.md:97` — **historical superseded ADR** — independent core sampling tests establish numeric correctness and domain handling.
- `docs/decisions/0005-matplotlib-plot-host.md:99` — **historical superseded ADR** — The CLI exports static plots. A user can open the resulting file in their preferred
- `docs/decisions/0005-matplotlib-plot-host.md:100` — **historical superseded ADR** — viewer. Interactive windows, browser adapters, zoom resampling and Plotly remain
- `docs/decisions/0009-notebook-presentation.md:12` — **historical superseded ADR** — The owner wants inline plots, readable mathematics and an explicit plain-text
- `docs/decisions/0009-notebook-presentation.md:19` — **historical superseded ADR** — Host 0.2.0 emits self-contained HTML. Plots embed the computed PNG, retaining
- `docs/decisions/0009-notebook-presentation.md:20` — **historical superseded ADR** — PNG/plain-text alternatives. Equations use native MathML converted from the
- `docs/decisions/0009-notebook-presentation.md:35` — **historical superseded ADR** — Text mode offers only plain text for mathematical values; plots remain images.
- `docs/decisions/0009-notebook-presentation.md:41` — **historical superseded ADR** — plot bundles and explain that updating registration does not update a live
- `docs/decisions/0009-notebook-presentation.md:44` — **historical superseded ADR** — source, execution counts, mathematical values, PNG bytes and user metadata.
- `docs/decisions/0009-notebook-presentation.md:48` — **historical superseded ADR** — - Keeping only LaTeX/PNG leaves layout and old-kernel confusion unresolved.
- `docs/decisions/0009-notebook-presentation.md:57` — **historical superseded ADR** — test profile. It downloads no browser. Verify real rendered images, MathML
- `extensions/vscode/package-lock.json:984` — **unrelated: incidental hash substring** — "integrity": "sha512-3HSEDf4R2zhI3/eckZPWBoeFUiLpnG9O0/NBW8xCM3j+Ri0uhmOPvCDuCYsUmIsFVUJETaMu+JMY2DF8v8hNPg==",
- `extensions/vscode/package-lock.json:2498` — **unrelated: incidental hash substring** — "integrity": "sha512-yDPMNjp4WyfYBkHnjIRLfca1i6KMyGCtsVgoKe/z1+6vukgaENdgGBZt+ZmKPc4gavvEZ5OgHfHdrazhgNyG7w==",
- `reports/state-audit-2026-12.md:3` — **historical audit record** — This is a read-only audit of code and existing documentation; this report is its only intended repository change. The supplied v0.6 baseline is stale: the checkout declares package/extens...
- `reports/state-audit-2026-12.md:12` — **historical audit record** — | Plotting | Removed as intended | 'plot(x^2)' reports an undefined function; ordinary user definitions of 'plot' are tested. No maintained renderer or plotting dependency found. |
- `reports/state-audit-2026-12.md:24` — **historical audit record** — .venv/bin/python -c 'from lemma_math import Session; s=Session(); [(print(repr(x), s.evaluate(x))) for x in ["Sin(pi/2)", "sin(pi/2)", "exp(x)=x+1", "exp(2)", "Exp(2)", "Transpose(Matrix(...
- `reports/state-audit-2026-12.md:59` — **historical audit record** — - v0.4–v0.6 specifications describe plotting as supported. They are historical contracts superseded by v0.7, not current behavior; mark the relevant sections clearly at point of reading r...
- `reports/state-audit-2026-12.md:60` — **historical audit record** — - Historical 'docs/plans/s0-s1-implementation.md', 's2-conditions.md', 's2-assumptions.md', 'repository-organization.md' and 'docs/benchmarks/s2-conditions.md', 's2-assumptions.md' contai...
- `reports/state-audit-2026-12.md:61` — **historical audit record** — - Current non-goals and history mentions in 'docs/vision.md', 'docs/reference/index.md', 'docs/specs/v0.8.md', 'docs/decisions/0010-editor-first-host.md', '0012-exact-calculation-only.md'...
- `reports/state-audit-2026-12.md:63` — **historical audit record** — ## 4. Plotting removal inventory
- `reports/state-audit-2026-12.md:65` — **historical audit record** — The removal is **already implemented**, so re-removing it would damage regression coverage and waste effort. Searches of maintained 'kernel/lemma_math', 'kernel/lemma_tooling', extension ...
- `reports/state-audit-2026-12.md:67` — **historical audit record** — Plot-reference inventory in documentation: 'kernel/specs/v0.3.md', 'v0.4.md', 'v0.5.md', 'v0.6.md', 'v0.7.md', 'kernel/specs/README.md'; 'docs/decisions/0004-plot-values-and-host-renderin...
- `reports/state-audit-2026-12.md:94` — **historical audit record** — 6. **Low — historical commands look current:** obsolete plot extras and host commands in old records invite failed reproduction unless dated and contextualized.
- `reports/state-audit-2026-12.md:101` — **historical audit record** — 3. **Label historical plot records.** Historical specs/ADRs/plans/benchmark reports listed in section 4. Preserve data and 0012/0010 supersession. Done when no old command is presented as...

### Lowercase built-in and documentation drift inventory

The inventory below lists every candidate line found by a case-sensitive search for lowercase call spellings of the scalar, calculus, algebra, structured and conditional built-ins, plus lowercase statement `integrate`, `solve` and `lim`. It deliberately includes false positives (rendered output, Python/SymPy, third-party language examples and ordinary prose) and explicitly marks them; it does not assert that a valid user-defined `exp` or displayed `matrix(...)` is broken input. Bare name lists and non-syntax contradictions need the separate targeted findings immediately below. Historical guides already contain warnings: `docs/guides/assumptions.md:3` and `docs/guides/conditions.md:3`; their examples remain awkward for new users but are not silently represented as current. This search is broad, not a formal proof that every semantic documentation contradiction has been found.

Additional exact locations outside the call-pattern search: `README.md:11,30,117,125,126` (version, Explorer inspector, VSIX, automatic execution); `kernel/README.md:135,155,163,179,182,209,217` (old names/grammar and examples); `docs/AGENTS.md:20` (incomplete spec map); `CHANGELOG.md:41-42` (historical on-save default; annotate transition); `docs/specs/v0.8.md:3-9,63-68,80-81,102-113,129-134` (v0.7 status and unimplemented alias/quick-fix proposal); `docs/guides/migrating-to-v0.8.md:3-10,39-50` (v0.7 current and unshipped alias migration); `docs/plans/syntax-redesign-brief.md:23-27,40-49` and `docs/plans/syntax-redesign-proposal.md:11-13,23-25,50-52` (historical baseline/options, not current rules). `docs/guides/conditions.md:9` calls assumptions future although v0.6 delivered scoped assumptions; qualify the unsupported types rather than calling all assumptions future. `docs/roadmap.md:22-31` omits shipped v0.9 naming. Historical `kernel/specs/v0.md`, `v0.2.md`–`v0.6.md`, ADR 0001 and research retain prior spellings and should be clearly identified as historical, not rewritten as though they were current experiments.

- `README.md:36` — **STALE current instructions** — f(x) = x^2 sin(x)
- `README.md:38` — **STALE current instructions** — integrate x^2 dx
- `README.md:39` — **STALE current instructions** — solve x^2 - 4 = 0 for x
- `README.md:40` — **STALE current instructions** — lim x->0 sin(x)/x
- `README.md:41` — **STALE current instructions** — A = matrix([[3,1],[1,2]])
- `README.md:42` — **STALE current instructions** — linsolve(A, vector([9,8]))
- `README.md:52` — **STALE current instructions** — | 'integrate x^2 dx'           | 'x^3/3'         |
- `README.md:53` — **STALE current instructions** — | 'solve x^2 - 4 = 0 for x'    | 'x = -2, x = 2' |
- `README.md:54` — **STALE current instructions** — | 'lim x->0 sin(x)/x'          | '1'             |
- `README.md:55` — **STALE current instructions** — | 'linsolve(A, vector([9,8]))' | '[2, 3]'        |
- `spikes/s3-lemma-math/README.md:29` — **historical specification, experiment or other-language/backend notation** — 'integrate <expr> dx', 'solve <lhs> = <rhs> [for x]', built-ins 'sin cos tan asin acos atan exp ln log sqrt abs',
- `docs/reference/algebra.md:3` — **candidate: ordinary prose or backend notation; inspect context** — SymPy symbolic transforms and solve, with Lemma-owned form and scope checks. Invalid arity, ambiguous solve variables, invalid bindings, or unsupported values produce located errors; see ...
- `docs/reference/algebra.md:116` — **candidate: ordinary prose or backend notation; inspect context** — Choose the variable in a solve command. Only in a solve statement; target must be a bare name.
- `docs/reference/logic-domains.md:136` — **STALE lowercase Assuming in explanatory text** — Contextual real declaration inside assuming(...); this is not a global builtin function. Contextual declaration only: finite real, with one bare name.
- `docs/reference/logic-domains.md:152` — **STALE lowercase Assuming in explanatory text** — Contextual positive declaration inside assuming(...); this is not a global builtin function. Contextual declaration only: strictly positive finite real, with one bare name.
- `docs/reference/logic-domains.md:168` — **STALE lowercase Assuming in explanatory text** — Contextual negative declaration inside assuming(...); this is not a global builtin function. Contextual declaration only: strictly negative finite real, with one bare name.
- `docs/reference/logic-domains.md:184` — **STALE lowercase Assuming in explanatory text** — Contextual integer declaration inside assuming(...); this is not a global builtin function. Contextual declaration only: exact integer, with one bare name.
- `kernel/README.md:131` — **STALE current wording or historical section; review context** — v0.2 adds forms that compose in definitions and arithmetic: 'diff(expr,x)',
- `kernel/README.md:132` — **STALE current wording or historical section; review context** — 'integrate(expr,x[,a,b])', 'limit(expr,x,a)', 'sum(expr,k,a,b)', transformations,
- `kernel/README.md:133` — **STALE current wording or historical section; review context** — and 'at(expr,x=value,...)'. Substitution is simultaneous, targets are scoped
- `kernel/README.md:155` — **STALE current wording or historical section; review context** — differentials require a space: 'd/d velocity expr', 'integrate expr d velocity'.
- `kernel/README.md:163` — **STALE current wording or historical section; review context** — a space before the body: 'lim x->(a+1) expr'. One-sided suffixes are rejected.
- `kernel/README.md:209` — **STALE current wording or historical section; review context** — predicates and scalar 'piecewise(value,condition,...,fallback)'. BooleanValue is
- `kernel/README.md:217` — **STALE current wording or historical section; review context** — in v0.5. v0.6 adds 'assuming(expr,real(x),positive(y),...)' and ConditionalValue:
- `docs/reference/scalar-functions.md:19` — **candidate: ordinary prose or backend notation; inspect context** — Sine of a scalar, vector or matrix (entrywise for numeric structures). Unary; numeric vectors and matrices are mapped entrywise.
- `kernel/specs/v0.md:12` — **historical specification, experiment or other-language/backend notation** — 1. Whiteboard notation over function-call notation. 'f'(x)' beats 'diff(f(x), x)'.
- `kernel/specs/v0.md:13` — **historical specification, experiment or other-language/backend notation** — 2. Implicit multiplication where unambiguous: '2x', 'x sin(x)', '2(x+1)'.
- `kernel/specs/v0.md:39` — **historical specification, experiment or other-language/backend notation** — | '\sqrt{x}' | 'sqrt(x)' |
- `kernel/specs/v0.md:45` — **historical specification, experiment or other-language/backend notation** — Any other backslash command is an error that names the Lemma equivalent if one exists ('\int' -> "use 'integrate ... dx'"). The alias set only grows by updating this table.
- `kernel/specs/v0.md:74` — **historical specification, experiment or other-language/backend notation** — | 'd/dx x^3' | Derivative of an expression | 'diff(expr, x)' |
- `kernel/specs/v0.md:76` — **historical specification, experiment or other-language/backend notation** — | 'integrate x^2 dx' | Indefinite integral | 'integrate(expr, x)' |
- `kernel/specs/v0.md:77` — **historical specification, experiment or other-language/backend notation** — | 'integrate x^2 dx from 0 to 1' | Definite integral | 'integrate(expr, (x, 0, 1))' |
- `kernel/specs/v0.md:78` — **historical specification, experiment or other-language/backend notation** — | 'lim x->0 sin(x)/x' | Limit | 'limit' |
- `kernel/specs/v0.md:79` — **historical specification, experiment or other-language/backend notation** — | 'solve x^2 - 4 = 0 for x' | Solve equation | 'solve' |
- `docs/reference/structures.md:3` — **valid rendered output or ordinary prose, not lowercase input** — Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving. Wrong kinds, shapes, indices, or allocation limits produce located errors; see [diagnosti...
- `docs/reference/structures.md:20` — **valid rendered output or ordinary prose, not lowercase input** — Vector([1,2]) .* Vector([3,4]) # => vector([3, 8])
- `docs/reference/structures.md:31` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:36` — **valid rendered output or ordinary prose, not lowercase input** — Vector([1,2]) # => vector([1, 2])
- `docs/reference/structures.md:47` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:52` — **valid rendered output or ordinary prose, not lowercase input** — Matrix([[1,2],[3,4]]) # => matrix([[1, 2], [3, 4]])
- `docs/reference/structures.md:63` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:80` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:85` — **valid rendered output or ordinary prose, not lowercase input** — Matmul(Matrix([[1,2],[3,4]]),Vector([1,2])) # => vector([5, 11])
- `docs/reference/structures.md:96` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:101` — **valid rendered output or ordinary prose, not lowercase input** — Transpose(Matrix([[1,2],[3,4]])) # => matrix([[1, 3], [2, 4]])
- `docs/reference/structures.md:112` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:128` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:133` — **valid rendered output or ordinary prose, not lowercase input** — Asrow(Vector([1,2])) # => matrix([[1, 2]])
- `docs/reference/structures.md:144` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:149` — **valid rendered output or ordinary prose, not lowercase input** — Ascolumn(Vector([1,2])) # => matrix([[1], [2]])
- `docs/reference/structures.md:160` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:165` — **valid rendered output or ordinary prose, not lowercase input** — Row(Matrix([[1,2],[3,4]]),2) # => vector([3, 4])
- `docs/reference/structures.md:176` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:181` — **valid rendered output or ordinary prose, not lowercase input** — Column(Matrix([[1,2],[3,4]]),1) # => vector([1, 3])
- `docs/reference/structures.md:190` — **valid rendered output or ordinary prose, not lowercase input** — Exact solve for square, provably invertible A; no silent least-squares fallback. Nonempty square A must be provably invertible; vector or matrix right-hand side must match rows.
- `docs/reference/structures.md:192` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:197` — **valid rendered output or ordinary prose, not lowercase input** — Linsolve(Matrix([[2,0],[0,1]]),Vector([4,3])) # => vector([2, 3])
- `docs/reference/structures.md:208` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:224` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:240` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:256` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:272` — **valid rendered output or ordinary prose, not lowercase input** — **Backing:** Lemma value and shape rules with SymPy scalar arithmetic; linear solve uses SymPy matrix solving.
- `docs/reference/structures.md:277` — **valid rendered output or ordinary prose, not lowercase input** — Map(Sin,Vector([0,pi/2])) # => vector([0, 1])
- `kernel/specs/v0.4.md:12` — **historical specification, experiment or other-language/backend notation** — f(t)=sin(t)
- `kernel/specs/v0.4.md:15` — **historical specification, experiment or other-language/backend notation** — plot([sin(x),cos(x)],x,-pi,pi)
- `kernel/specs/v0.4.md:100` — **historical specification, experiment or other-language/backend notation** — | Primes | 'A plot cannot be differentiated with primes.' | 'Differentiate the expression first, such as plot(diff(f(x),x),x,-5,5).' |
- `kernel/specs/v0.4.md:104` — **historical specification, experiment or other-language/backend notation** — | Unresolved names | 'Unresolved plot parameters: {sorted names}.' | 'Bind every parameter to a numeric scalar, or substitute values with at(...).' |
- `kernel/specs/v0.4.md:105` — **historical specification, experiment or other-language/backend notation** — | Bad curves | 'A plot requires a scalar or a nonempty list of scalars.' | 'Use plot(x^2) or plot([sin(x),cos(x)],x,-pi,pi).' |
- `kernel/specs/v0.4.md:121` — **historical specification, experiment or other-language/backend notation** — 1/x and tan poles, sqrt/log domains, sin(1/x), sin(200x), finite data, deterministic
- `kernel/specs/v0.5.md:10` — **historical specification, experiment or other-language/backend notation** — an 'at' binding separator or the existing 'solve lhs = rhs' separator.
- `kernel/specs/v0.5.md:26` — **historical specification, experiment or other-language/backend notation** — 'at(x<0 or x>=0,x=i)' is true once the predicate has simplified to true, and
- `kernel/specs/v0.5.md:27` — **historical specification, experiment or other-language/backend notation** — 'at(piecewise(1,x<0,1),x=i)' is 1 after identical branches collapse. Calling the
- `kernel/specs/v0.5.md:55` — **historical specification, experiment or other-language/backend notation** — absval(x)=piecewise(-x,x<0,x)
- `kernel/specs/v0.5.md:56` — **historical specification, experiment or other-language/backend notation** — safe(x)=piecewise(1/x,x!=0,0)
- `kernel/specs/v0.5.md:57` — **historical specification, experiment or other-language/backend notation** — clip(x)=piecewise(-1,x < -1,1,x > 1,x)
- `kernel/specs/v0.5.md:88` — **historical specification, experiment or other-language/backend notation** — 'p=piecewise(1,x>0,2,y>0,3)', 'at(p,x=1,y=i)' errors on retained nonreal ordering,
- `docs/reference/errors.md:46` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'Operation {operation} does not accept a list.' | [Using a list in numeric arithmetic](../kernel/lemma_math/diagnostics.py#L191) | Convert scalar lists with vector(...) or rectangula...
- `docs/reference/errors.md:85` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'A mathematical form cannot be differentiated with primes.' | [Parsing a mathematical form](../kernel/lemma_math/forms.py#L92) | Use diff(expr,x) around the completed expression. |
- `docs/reference/errors.md:119` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'Invalid left side of definition.' | [Parsing a definition](../kernel/lemma_math/parser.py#L126) | Use a = expr or f(x) = expr; for equations use solve lhs = rhs for x. |
- `docs/reference/errors.md:139` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'List literals are not implicit multiplication operands.' | [Parsing an expression](../kernel/lemma_math/pratt.py#L176) | Use an explicit operator and convert scalar lists with vecto...
- `docs/reference/errors.md:144` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'Substitution cannot be differentiated with primes.' | [Parsing a name or call](../kernel/lemma_math/pratt.py#L264) | Use diff(at(expr,x=value),x) around the completed expression. |
- `docs/reference/errors.md:145` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'Index ranges are not supported in v0.3.' | [Parsing an index range](../kernel/lemma_math/pratt.py#L337) | Use individual 1-based indices, row(A,i), or column(A,j). |
- `docs/reference/errors.md:163` — **STALE lowercase repair text (also reflects diagnostic strings)** — | 'The solve variable is ambiguous.' | [Solving an equation](../kernel/lemma_math/session.py#L177) | Add for x to choose a variable: solve lhs = rhs for x. |
- `docs/reference/errors.md:199` — **STALE lowercase repair text (also reflects diagnostic strings)** — ## Shape and solve variants
- `docs/reference/errors.md:201` — **STALE lowercase repair text (also reflects diagnostic strings)** — The following messages are selected by the shape and linear-solve diagnostic helpers. Shapes and dimensions in braces are substituted at runtime.
- `docs/guides/assumptions.md:14` — **historical examples: warning at top of guide** — sqrt(x^2)                          # sqrt(x**2): x is unrestricted
- `docs/guides/assumptions.md:15` — **historical examples: warning at top of guide** — assuming(sqrt(x^2),real(x))         # Abs(x) where real(x)
- `docs/guides/assumptions.md:16` — **historical examples: warning at top of guide** — assuming(sqrt(x^2),positive(x))     # x where positive(x)
- `docs/guides/assumptions.md:17` — **historical examples: warning at top of guide** — assuming(sqrt(x^2),negative(x))     # -x where negative(x)
- `docs/guides/assumptions.md:18` — **historical examples: warning at top of guide** — assuming(sqrt(x^2),integer(x))      # Abs(x) where integer(x)
- `docs/guides/assumptions.md:34` — **historical examples: warning at top of guide** — a=assuming(x/x,positive(x))
- `docs/guides/assumptions.md:37` — **historical examples: warning at top of guide** — at(a,x=2)                         # 1
- `docs/guides/assumptions.md:38` — **historical examples: warning at top of guide** — at(a-a,x=0)                       # error: positive(0) is false
- `docs/guides/assumptions.md:39` — **historical examples: warning at top of guide** — at(a,x=y)                         # 1 where positive(y)
- `docs/guides/assumptions.md:52` — **historical examples: warning at top of guide** — root(t)=assuming(sqrt(t^2),positive(t))
- `docs/guides/assumptions.md:63` — **historical examples: warning at top of guide** — 'assuming(integrate(sqrt(x^2),x,-1,1),positive(x))' is '1 where positive(x)'.
- `docs/guides/assumptions.md:73` — **historical examples: warning at top of guide** — result = Session().evaluate("assuming(x/x,positive(x))")
- `docs/guides/migrating-to-v0.8.md:17` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'sin(pi/2)' | 'Sin(pi/2)' | Built-in scalar function |
- `docs/guides/migrating-to-v0.8.md:18` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'diff(x^3,x)' | 'Diff(x^3,x)' | Named derivative |
- `docs/guides/migrating-to-v0.8.md:19` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'lim x->0 sin(x)/x' | 'Limit x->0 Sin(x)/x' | Statement limit |
- `docs/guides/migrating-to-v0.8.md:20` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'N(1/3)' or 'approx(1/3)' | 'Approx(1/3, digits=5)' | Approximate, optionally with explicit precision |
- `docs/guides/migrating-to-v0.8.md:21` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'at(x^2,x=2)' | 'At(x^2,x=2)' | 'x=2' is substitution, not an option |
- `docs/guides/migrating-to-v0.8.md:22` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'solve x^2=4 for x' | 'Solve x^2=4 for x' | Statement solve, complex domain |
- `docs/guides/migrating-to-v0.8.md:23` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'piecewise(-1,x<0,1)' | 'Piecewise(-1,x<0,1)' | Equivalent call; a block is optional |
- `docs/guides/migrating-to-v0.8.md:24` — **historical v0.7 column or unimplemented migration proposal; status stale** — | 'assuming(sqrt(x^2),positive(x))' | 'Assuming(Sqrt(x^2),positive(x))' | Declaration stays lowercase |
- `docs/guides/migrating-to-v0.8.md:41` — **historical v0.7 column or unimplemented migration proposal; status stale** — 'sin=3' also shadows the alias, so 'sin(2)' is an error, not a built-in call.
- `docs/guides/conditions.md:15` — **historical examples: warning at top of guide** — i == sqrt(-1)             # true
- `docs/guides/conditions.md:24` — **historical examples: warning at top of guide** — 'solve x^2=4 for x'. Comparisons bind below arithmetic, then 'not', 'and', 'or'.
- `docs/guides/conditions.md:36` — **historical examples: warning at top of guide** — safe(x)=piecewise(1/x,x!=0,0)
- `docs/guides/conditions.md:39` — **historical examples: warning at top of guide** — absval(x)=piecewise(-x,x<0,x)
- `docs/guides/conditions.md:40` — **historical examples: warning at top of guide** — clip(x)=piecewise(-1,x < -1,1,x > 1,x)
- `docs/guides/conditions.md:47` — **historical examples: warning at top of guide** — must be valid; 'piecewise(1/0,x>0,0)' errors. Up to 64 branch pairs are supported.
- `docs/guides/conditions.md:83` — **historical examples: warning at top of guide** — 'p=piecewise(1,x>0,2,y>0,3)', 'at(p,x=1,y=i)' rejects the retained nonreal ordering.
- `docs/guides/conditions.md:88` — **historical examples: warning at top of guide** — 'at(x<0 or x>=0,x=i)' is true after the predicate has simplified to true;
- `docs/decisions/0001-lemma-math-on-sympy.md:18` — **historical specification, experiment or other-language/backend notation** — - **Raw SymPy syntax:** zero work, but 'diff(x**2, x)' is exactly the ergonomics we want to escape.
- `docs/decisions/0001-lemma-math-on-sympy.md:34` — **historical specification, experiment or other-language/backend notation** — | 'f(x) = x^2 sin(x)' then 'f'(x)' returns 'x^2 cos(x) + 2x sin(x)' | Pass ('x^{2} \cos{\left(x \right)} + 2 x \sin{\left(x \right)}') |
- `docs/decisions/0001-lemma-math-on-sympy.md:35` — **historical specification, experiment or other-language/backend notation** — | 'integrate x^2 dx' returns 'x^3/3' | Pass ('\frac{x^{3}}{3}') |
- `docs/decisions/0001-lemma-math-on-sympy.md:36` — **historical specification, experiment or other-language/backend notation** — | 'solve x^2 - 4 = 0 for x' returns 'x = -2, x = 2' | Pass ('x = -2, \quad x = 2') |
- `docs/decisions/0001-lemma-math-on-sympy.md:45` — **historical specification, experiment or other-language/backend notation** — | 'f(x) = x^2 sin(x)'; 'f'(x)' | 43 | 1.52 | 1.73 | 0.26 |
- `docs/decisions/0001-lemma-math-on-sympy.md:46` — **historical specification, experiment or other-language/backend notation** — | 'integrate x^2 dx' | 58 | 0.50 | 0.57 | 0.12 |
- `docs/decisions/0001-lemma-math-on-sympy.md:47` — **historical specification, experiment or other-language/backend notation** — | 'solve x^2 - 4 = 0 for x' | 39 | 1.22 | 1.31 | 0.27 |
- `docs/decisions/0001-lemma-math-on-sympy.md:58` — **historical specification, experiment or other-language/backend notation** — - **Differential vs multi-letter names.** The grammar says '"d" name', but multi-letter identifiers lex 'dx' as one name. Spike rule: a trailing identifier 'd<name>' (or 'd' 'name') is th...
- `docs/reference/syntax.md:78` — **valid user-defined name example** — exp(x)=x+1 # => exp(x) = x + 1
- `docs/reference/syntax.md:79` — **valid user-defined name example** — exp(2) # => 3
- `kernel/specs/v0.6.md:9` — **historical specification, experiment or other-language/backend notation** — assuming(sqrt(x^2),real(x))        # abs(x), conditional on real(x)
- `kernel/specs/v0.6.md:10` — **historical specification, experiment or other-language/backend notation** — assuming(sqrt(x^2),positive(x))    # x, conditional on positive(x)
- `kernel/specs/v0.6.md:11` — **historical specification, experiment or other-language/backend notation** — assuming(sqrt(x^2),negative(x))    # -x, conditional on negative(x)
- `kernel/specs/v0.6.md:12` — **historical specification, experiment or other-language/backend notation** — assuming(sqrt(x^2),integer(x))     # abs(x), conditional on integer(x)
- `kernel/specs/v0.6.md:61` — **historical specification, experiment or other-language/backend notation** — summation and scalar solve are rejected in this packet. A scope whose body returns
- `kernel/specs/v0.6.md:73` — **historical specification, experiment or other-language/backend notation** — a=assuming(x/x,positive(x))
- `kernel/specs/v0.6.md:74` — **historical specification, experiment or other-language/backend notation** — at(a,x=2)                    # 1
- `kernel/specs/v0.6.md:75` — **historical specification, experiment or other-language/backend notation** — at(a,x=0)                    # assumption violation
- `kernel/specs/v0.6.md:76` — **historical specification, experiment or other-language/backend notation** — at(a-a,x=-1)                 # still an assumption violation
- `kernel/specs/v0.6.md:77` — **historical specification, experiment or other-language/backend notation** — at(a,x=y)                    # 1 where positive(y)
- `kernel/specs/v0.6.md:78` — **historical specification, experiment or other-language/backend notation** — f(t)=assuming(sqrt(t^2),positive(t))
- `kernel/specs/v0.6.md:90` — **historical specification, experiment or other-language/backend notation** — 'plot(assuming(expr,positive(x)),x,lower,upper)' and plots of conditional scalar
- `kernel/specs/v0.2.md:33` — **historical specification, experiment or other-language/backend notation** — | 'diff(expr, x)' | First derivative/partial with respect to x |
- `kernel/specs/v0.2.md:34` — **historical specification, experiment or other-language/backend notation** — | 'integrate(expr, x)' | Indefinite integral |
- `kernel/specs/v0.2.md:35` — **historical specification, experiment or other-language/backend notation** — | 'integrate(expr, x, a, b)' | Definite integral, including symbolic/infinite bounds |
- `kernel/specs/v0.2.md:36` — **historical specification, experiment or other-language/backend notation** — | 'limit(expr, x, a)' | Two-sided finite limit or approach to an infinity |
- `kernel/specs/v0.2.md:37` — **historical specification, experiment or other-language/backend notation** — | 'sum(expr, k, a, b)' | Inclusive summation |
- `kernel/specs/v0.2.md:38` — **historical specification, experiment or other-language/backend notation** — | 'simplify(expr)', 'expand(expr)', 'factor(expr)' | Symbolic transformations |
- `kernel/specs/v0.2.md:39` — **historical specification, experiment or other-language/backend notation** — | 'approx(expr)', 'N(expr)' | Default-precision numeric approximation |
- `kernel/specs/v0.2.md:40` — **historical specification, experiment or other-language/backend notation** — | 'at(expr, x=value, y=value)' | Simultaneous, scoped substitution |
- `kernel/specs/v0.2.md:42` — **historical specification, experiment or other-language/backend notation** — Higher/mixed derivatives compose explicitly: 'diff(diff(expr, x), y)'.
- `kernel/specs/v0.2.md:57` — **historical specification, experiment or other-language/backend notation** — in a fresh session, 'at(x+y, x=y, y=1)' is 'y+1'.
- `kernel/specs/v0.2.md:63` — **historical specification, experiment or other-language/backend notation** — at(a,x=2) # 49
- `kernel/specs/v0.2.md:68` — **historical specification, experiment or other-language/backend notation** — Call a function before substitution, as in 'at(f(x), x=2)', or call 'f(2)'.
- `kernel/specs/v0.3.md:18` — **historical specification, experiment or other-language/backend notation** — | vector | 'vector([scalar, ...])' | '(n,)', including '(0,)'; no hidden orientation |
- `kernel/specs/v0.3.md:19` — **historical specification, experiment or other-language/backend notation** — | matrix | 'matrix([[scalar,...], ...])' | '(m,n)', with m,n positive and equal row lengths |
- `kernel/specs/v0.3.md:42` — **historical specification, experiment or other-language/backend notation** — '2*vector([1,2])' scales. '1.*v' tokenizes as '1', '.*', 'v'; decimal lexing must
- `kernel/specs/v0.3.md:54` — **historical specification, experiment or other-language/backend notation** — 'row(A,i)'/'column(A,j)' return vectors. 'asrow(v)'/'ascolumn(v)' return '(1,n)'/
- `kernel/specs/v0.3.md:55` — **historical specification, experiment or other-language/backend notation** — '(n,1)' matrices and require a nonempty vector. 'transpose(v)' retains rank one;
- `kernel/specs/v0.3.md:70` — **historical specification, experiment or other-language/backend notation** — '@' and 'matmul(a,b)' are aliases for explicit contraction, disallowing scalars:
- `kernel/specs/v0.3.md:79` — **historical specification, experiment or other-language/backend notation** — 'dot(u,v)' requires equal-length vectors and is bilinear: 'dot(vector([i]),vector([i]))'
- `kernel/specs/v0.3.md:80` — **historical specification, experiment or other-language/backend notation** — is -1. A Hermitian product is explicit: 'dot(conjugate(u),v)'. The empty dot is 0.
- `kernel/specs/v0.3.md:91` — **historical specification, experiment or other-language/backend notation** — vectors/matrices. 'map(f,value)' explicitly maps a one-parameter function over
- `kernel/specs/v0.3.md:123` — **historical specification, experiment or other-language/backend notation** — The existing algebraic 'solve' remains scalar. 'linsolve(A,b)' requires a nonempty
- `kernel/specs/v0.3.md:153` — **historical specification, experiment or other-language/backend notation** — | two-vector * | 'Operator * is ambiguous for two vectors.' | 'Use dot(u,v) for a scalar product or u .* v for elementwise multiplication.' |
- `kernel/specs/v0.3.md:158` — **historical specification, experiment or other-language/backend notation** — | index arity | 'Expected {rank} indices for shape {shape}; got {count}.' | Rank 2: 'Use A[row, column]; row(A,i) and column(A,j) select vectors.' Rank 1: 'Use one index, such as value[1]...
- `kernel/specs/v0.3.md:161` — **historical specification, experiment or other-language/backend notation** — | singular solve | 'Linear system has no unique solution.' | 'Use an invertible square matrix; least-squares and parametric solutions require separate operations.' |
- `kernel/specs/v0.3.md:163` — **historical specification, experiment or other-language/backend notation** — | list arithmetic | 'Operation {op} does not accept a list.' | 'Convert scalar lists with vector(...) or rectangular rows with matrix(...).' |
- `kernel/specs/v0.3.md:172` — **historical specification, experiment or other-language/backend notation** — 'Use individual 1-based indices, row(A,i), or column(A,j).'
- `docs/architecture.md:61` — **STALE lowercase spelling in current prose** — - **Errors are values.** 'errors.py' is internal control flow; 'Session' turns every failure into an 'ErrorResult' with a 1-based line and column (Python code points) and a suggestion. 'd...
- `docs/architecture.md:68` — **STALE lowercase spelling in current prose** — - Substitution with 'at(...)' is simultaneous and cannot capture internally bound variables.
- `docs/research/structured-math/05-shape-error-ux.md:35` — **historical specification, experiment or other-language/backend notation** — operands are 'A' at '[1,2)' and 'B' at '[5,6)'. A call 'matmul(A,B)' instead
- `docs/research/structured-math/05-shape-error-ux.md:55` — **historical specification, experiment or other-language/backend notation** — | 'A[1,2,3]', rank 2 | 'Expected 2 indices for shape (3, 2); got 3.' | 'Use A[row, column].' | entire bracket expression, line 1 '[2,9)' |
- `docs/research/physics-and-numerics.md:29` — **historical proposal/research or backend notation; review as current guidance** — - 'linsolve(A,b)' for nonempty square matrices whose determinant is provably
- `docs/research/physics-and-numerics.md:65` — **historical proposal/research or backend notation; review as current guidance** — Acceptance: 'sqrt(x^2)' retains its complex-domain meaning without assumptions;
- `docs/research/physics-and-numerics.md:66` — **historical proposal/research or backend notation; review as current guidance** — under a real assumption it can become 'abs(x)', under positive assumptions 'x'.
- `docs/research/physics-and-numerics.md:133` — **historical proposal/research or backend notation; review as current guidance** — Do not recommend forming matrix inverses as the ordinary way to solve systems.
- `docs/research/physics-and-numerics.md:198` — **historical proposal/research or backend notation; review as current guidance** — | Harmonic oscillator | 'q(t)=cos(t)', 'p(t)=-sin(t)' over '[0,20]'; max state error ≤ '1e-7' and max energy drift ≤ '1e-6' at pinned tighter solver tolerances |
- `docs/research/physics-and-numerics.md:200` — **historical proposal/research or backend notation; review as current guidance** — | Two-level matrix model | S4: 'H=diag(1,-1)', 'psi=(1,i)/sqrt(2)'; using explicit conjugation, exact norm 1, energy expectation 0 and eigenvalues ±1; general operator/Hilbert-space APIs ...
- `docs/research/physics-and-numerics.md:201` — **historical proposal/research or backend notation; review as current guidance** — | Diffusion on a unit interval | S6: analytic mode 'exp(-pi^2*t)*sin(pi*x)' with zero boundaries; verify observed refinement order and decreasing error on three meshes before accepting a ...
- `docs/plans/syntax-redesign-proposal.md:11` — **historical proposal/research or backend notation; review as current guidance** — Scalar built-in names already can be overridden: 'exp(x)=x+1' followed by
- `docs/plans/syntax-redesign-proposal.md:12` — **historical proposal/research or backend notation; review as current guidance** — 'exp(2)' evaluates to '3'. The evaluator checks the session environment before
- `docs/plans/syntax-redesign-proposal.md:13` — **historical proposal/research or backend notation; review as current guidance** — falling back to scalar built-ins. A scalar binding 'sin=3' makes 'sin(2)' an
- `docs/plans/syntax-redesign-proposal.md:25` — **historical proposal/research or backend notation; review as current guidance** — | Mathematical functions lowercase; commands capitalized | Familiar 'sin(x)' notation and visibly distinct 'Solve'/'Integrate' commands. | Mixed convention; not all forms are cleanly comm...
- `docs/specs/v0.8.md:61` — **proposal/old alias example or harmless prose; status stale** — 'Sin(x)' renders as '\sin(x)'; labels continue to describe the resolved operation.
- `docs/specs/v0.8.md:81` — **proposal/old alias example or harmless prose; status stale** — | Limit | 'Limit' is canonical for both call and statement forms. 'limit' and legacy statement 'lim' are deprecated aliases removed in v0.9; the latter's quick-fix changes 'lim x->0 expr'...
- `docs/specs/v0.8.md:117` — **proposal/old alias example or harmless prose; status stale** — exp(2)              # deprecated alias Exp: warning + quick-fix
- `docs/specs/v0.8.md:118` — **proposal/old alias example or harmless prose; status stale** — exp(x)=x+1          # allowed; USER-DEFINED
- `docs/specs/v0.8.md:119` — **proposal/old alias example or harmless prose; status stale** — f(x)=exp(x)         # captures this exp
- `docs/specs/v0.8.md:120` — **proposal/old alias example or harmless prose; status stale** — exp(x)=x+10         # shadows the earlier user function
- `docs/specs/v0.8.md:122` — **proposal/old alias example or harmless prose; status stale** — exp(2)              # 12; no alias warning
- `docs/specs/v0.8.md:125` — **proposal/old alias example or harmless prose; status stale** — sin(2)              # error: sin is a scalar, not a function
- `docs/specs/v0.8.md:234` — **proposal/old alias example or harmless prose; status stale** — The statement 'Solve lhs = rhs for x' preserves the v0.7 scalar-solve contract
- `docs/specs/v0.8.md:251` — **proposal/old alias example or harmless prose; status stale** — variable, root count, ordering, and no-solution state. It does not solve again,
- `docs/specs/v0.8.md:275` — **proposal/old alias example or harmless prose; status stale** — | 'Inverse(A)' | Same input constraints; determinant must be provably nonzero. Return exact matrix inverse; distinguish provably singular from symbolically undecidable invertibility, and ...
- `docs/specs/v0.8.md:353` — **proposal/old alias example or harmless prose; status stale** — exp(x) = x+1                    # user-defined, shadows deprecated alias
- `docs/specs/v0.8.md:354` — **proposal/old alias example or harmless prose; status stale** — exp(2)
- `docs/plans/s2-assumptions.md:9` — **historical specification, experiment or other-language/backend notation** — [ADR 0007](../docs/decisions/0007-scoped-assumptions.md). Add 'assuming(expr, real(x),
- `docs/plans/s2-assumptions.md:47` — **historical specification, experiment or other-language/backend notation** — - Conditional calculus/solve and integer plotting require separate semantics.
- `docs/research/statistics-and-data.md:53` — **historical proposal/research or backend notation; review as current guidance** — | Existing matrix reductions | Preserve 'mean(A)' and 'total(A)' over all entries; never silently turn them into column reductions |
- `docs/research/statistics-and-data.md:105` — **historical proposal/research or backend notation; review as current guidance** — variance(vector([1,2,3]), ddof=0)
- `docs/research/statistics-and-data.md:162` — **historical proposal/research or backend notation; review as current guidance** — 1. **Exact summaries.** For 'vector([1,2,3])': mean 2, population variance '2/3',
- `docs/research/statistics-and-data.md:165` — **historical proposal/research or backend notation; review as current guidance** — Preserve today's matrix mean '5/2' for 'matrix([[1,2],[3,4]])'.
- `docs/research/statistics-and-data.md:180` — **historical proposal/research or backend notation; review as current guidance** — 5. **Physics experiment.** For 't=i/10', 'i=0..20', set 'g=exp(-t/5)cos(2t)' and
- `docs/research/statistics-and-data.md:182` — **historical proposal/research or backend notation; review as current guidance** — compare to independent high-precision 'sum(g*y)/sum(g^2)' within '1e-10'.
- `docs/specs/v0.9.md:27` — **valid user-defined name example** — exp(x) = x + 1
- `docs/specs/v0.9.md:28` — **valid user-defined name example** — exp(2)                         # 3
- `docs/specs/v0.9.md:31` — **valid user-defined name example** — sin(2)                         # error: scalar is not a function
- `docs/research/structured-math/03-vector-matrix-notation.md:9` — **historical specification, experiment or other-language/backend notation** — | System | Product notation | Vector model | Transpose / adjoint | Linear solve |
- `docs/research/structured-math/03-vector-matrix-notation.md:11` — **historical specification, experiment or other-language/backend notation** — | Julia | 'A*B' matrix; 'A.*B' elementwise; 'dot(u,v)' conjugates the first argument | Rank-one vectors; transpose wraps a vector as a row | 'transpose(A)' / 'A'' or 'adjoint(A)' | 'A\b';...
- `docs/research/structured-math/03-vector-matrix-notation.md:12` — **historical specification, experiment or other-language/backend notation** — | NumPy | 'A@B' matrix; 'A*B' elementwise; 'dot(u,v)' bilinear; 'vdot(u,v)' Hermitian | Rank-one arrays; multiplication temporarily promotes vectors and drops the added axis | '.T' is non...
- `docs/research/structured-math/03-vector-matrix-notation.md:13` — **historical specification, experiment or other-language/backend notation** — | MATLAB | 'A*B' matrix; 'A.*B' elementwise; 'dot(u,v)' is Hermitian | Row and column vectors are two-dimensional arrays | 'A.'' nonconjugating / 'A'' conjugating | 'A\b'; rectangular inp...
- `docs/research/structured-math/03-vector-matrix-notation.md:34` — **historical specification, experiment or other-language/backend notation** — Prefer named operations initially: 'dot(u,v)', 'matmul(A,B)', 'transpose(A)',
- `docs/research/structured-math/03-vector-matrix-notation.md:35` — **historical specification, experiment or other-language/backend notation** — 'conjugate(A)', and 'linsolve(A,b)'. A matrix-product infix such as '@' can be a
- `docs/research/structured-math/03-vector-matrix-notation.md:47` — **historical specification, experiment or other-language/backend notation** — w = vector([w1,w2,w3])
- `docs/research/structured-math/03-vector-matrix-notation.md:48` — **historical specification, experiment or other-language/backend notation** — x = vector([1,2,3])
- `docs/research/structured-math/03-vector-matrix-notation.md:49` — **historical specification, experiment or other-language/backend notation** — prediction = dot(w,x)+b
- `docs/research/structured-math/03-vector-matrix-notation.md:50` — **historical specification, experiment or other-language/backend notation** — X = matrix([[1,2,3],[4,5,6]])
- `docs/research/structured-math/03-vector-matrix-notation.md:51` — **historical specification, experiment or other-language/backend notation** — predictions = matmul(X,w)+b
- `docs/research/structured-math/03-vector-matrix-notation.md:52` — **historical specification, experiment or other-language/backend notation** — A = matrix([[2,1],[1,3]])
- `docs/research/structured-math/03-vector-matrix-notation.md:53` — **historical specification, experiment or other-language/backend notation** — rhs = vector([1,2])
- `docs/research/structured-math/03-vector-matrix-notation.md:54` — **historical specification, experiment or other-language/backend notation** — solution = linsolve(A,rhs)
- `docs/research/structured-math/03-vector-matrix-notation.md:55` — **historical specification, experiment or other-language/backend notation** — residual = matmul(A,solution)-rhs
- `docs/research/structured-math/03-vector-matrix-notation.md:71` — **historical specification, experiment or other-language/backend notation** — multiplication: 'dot([i],[i])=-1'. Provide explicit 'conjugate' so a Hermitian
- `docs/research/structured-math/03-vector-matrix-notation.md:73` — **historical specification, experiment or other-language/backend notation** — the contrast and test it: 'dot(conjugate([i]),[i])=1'. A later dedicated 'inner'
- `docs/research/structured-math/03-vector-matrix-notation.md:77` — **historical specification, experiment or other-language/backend notation** — inputs, recommend unchanged shape, alongside explicit 'row(v)' / 'column(v)'
- `docs/research/structured-math/03-vector-matrix-notation.md:94` — **historical specification, experiment or other-language/backend notation** — - 'transpose([a,b])' does not produce a row matrix under a rank-one model; examples
- `docs/plans/s2-conditions.md:21` — **historical specification, experiment or other-language/backend notation** — - Syntax: AST, lexer, Pratt parser and forms. Preserve statement/solve '=' parsing.
- `docs/plans/s2-conditions.md:43` — **historical specification, experiment or other-language/backend notation** — - '==' is equality; assignment and legacy solve keep '='. Chains require 'and'.
- `docs/plans/s2-conditions.md:45` — **historical specification, experiment or other-language/backend notation** — - 'piecewise(value, condition, ..., fallback)' requires an explicit fallback.
- `docs/research/structured-math/04-sympy-structured.md:18` — **historical specification, experiment or other-language/backend notation** — | 'Array' / 'ImmutableDenseNDimArray' | Genuine rank-1 and higher-rank shapes; immutable; scalar differentiation and 'applyfunc' | No direct array multiplication; no scalar addition; gene...
- `docs/research/structured-math/04-sympy-structured.md:38` — **historical specification, experiment or other-language/backend notation** — M = ImmutableMatrix([[x + y, x * y], [sin(x) ** 2 + cos(x) ** 2, 1]])
- `docs/research/structured-math/04-sympy-structured.md:39` — **historical specification, experiment or other-language/backend notation** — diff(M, x)  # [[1,y],[0,0]], immutable
- `docs/research/structured-math/04-sympy-structured.md:41` — **historical specification, experiment or other-language/backend notation** — simplify(M)  # simplifies trig entry to 1
- `docs/research/structured-math/04-sympy-structured.md:42` — **historical specification, experiment or other-language/backend notation** — integrate(M, x)  # integrates each entry
- `docs/research/structured-math/04-sympy-structured.md:46` — **historical specification, experiment or other-language/backend notation** — substitution also retain shape. 'integrate(Array(...),x)' raises 'AttributeError';
- `docs/research/structured-math/04-sympy-structured.md:47` — **historical specification, experiment or other-language/backend notation** — 'array.applyfunc(lambda e: integrate(e,x))' works. Explicit leaf mapping keeps
- `docs/research/structured-math/04-sympy-structured.md:54` — **historical specification, experiment or other-language/backend notation** — - 'sin(x).xreplace({x:ImmutableMatrix([2,3])})' remains 'sin(Matrix(...))', not an
- `docs/research/structured-math/04-sympy-structured.md:71` — **historical specification, experiment or other-language/backend notation** — 'ImmutableMatrix([1,I]).dot(ImmutableMatrix([2,I]))' is **1**, while explicit
- `docs/research/structured-math/04-sympy-structured.md:100` — **historical specification, experiment or other-language/backend notation** — | exact solve numeric '3x3' | 176.8 |
- `docs/plans/scientific-language.md:10` — **historical proposal/research or backend notation; review as current guidance** — and units, solve or approximate it, compare data and reproduce the
- `docs/plans/scientific-language.md:141` — **historical proposal/research or backend notation; review as current guidance** — recover lost information. Do not replace today's scalar solve display with
- `docs/plans/scientific-language.md:149` — **historical proposal/research or backend notation; review as current guidance** — Exit: sqrt(x^2) under unrestricted/real/positive domains; piecewise at zero;
- `docs/plans/syntax-redesign-brief.md:24` — **historical proposal/research or backend notation; review as current guidance** — | Calculus | 'diff integrate limit lim sum' (plus 'f'' and 'd/dx') |
- `docs/plans/syntax-redesign-brief.md:25` — **historical proposal/research or backend notation; review as current guidance** — | Algebra | 'solve simplify expand factor approx N at' |
- `docs/plans/syntax-redesign-brief.md:43` — **historical proposal/research or backend notation; review as current guidance** — type 'sin(x)', not 'Sin(x)', and every existing program breaks.
- `docs/research/structured-math/01-collections-indexing.md:83` — **historical specification, experiment or other-language/backend notation** — Prefer immutable '[a,b,c]' lists with 'vector([a,b,c])' and
- `docs/research/structured-math/01-collections-indexing.md:84` — **historical specification, experiment or other-language/backend notation** — 'matrix([[a,b],[c,d]])' explicit conversions. Lists may nest or be ragged;
- `docs/research/structured-math/01-collections-indexing.md:96` — **historical specification, experiment or other-language/backend notation** — named 'row(A,i)' and 'col(A,j)' returning rank-1 vectors, rather than overloading

### Revised priorities

Keep work packets 1–3 and 5–8 in their original order. In packet 1 include the stale repair examples in `docs/reference/errors.md` and the lowercase assumption-context prose in `docs/reference/logic-domains.md`; inspect the matching source diagnostics as a separate code fix, since documentation-only editing cannot fix runtime suggestions. In packet 2 distinguish the already-labelled historical conditions/assumptions guides from the misleading v0.8 migration guide. Packet 4 now covers only package contents and alternate-layout panel placement; the clean rebuild and both test suites have passed.

## Run summary — 2026-12-01

The findings above record the audit at the time it was made; the following commits supersede the corresponding status claims:

| Commit | Change | Checks at commit |
| --- | --- | --- |
| `8a23bd2` | v0.9 front door, setup and Infoview guidance; executable README/reference/guide examples. | 1,138 Python tests; Ruff format/lint, strict mypy, Prettier, TypeScript, 17 extension unit tests and VS Code integration passed. |
| `ca12afd` | Direct v0.7→v0.9 migration table, historical banners, current reference wording and capitalized diagnostic suggestions. | 1,147 Python tests; Ruff format/lint, strict mypy, Prettier, TypeScript, 17 extension unit tests and VS Code integration passed. |
| `728c4f2` | Exact `Det`, catalog, grammar, completion/hover, reference and error coverage. | 1,155 Python tests; Ruff format/lint, strict mypy, Prettier, TypeScript, 17 extension unit tests and VS Code integration passed. |
| `833f7b6` | Exact `Trace` with the same language, reference and editor integration. | 1,163 Python tests; Ruff format/lint, strict mypy, Prettier, TypeScript, 17 extension unit tests and VS Code integration passed. |
| `57013e4` | Exact verified `Inverse`, distinguishing singular from symbolically undecidable invertibility, with editor integration and reference. | 1,173 Python tests; Ruff format/lint, strict mypy, Prettier, TypeScript, 17 extension unit tests and VS Code integration passed. |

Python checks were `.venv/bin/ruff format --check .`, `.venv/bin/ruff check .`, `.venv/bin/mypy --strict --cache-dir=/dev/null .`, and `.venv/bin/python -m pytest -q -p no:cacheprovider` from `kernel/`. Editor checks were `npm run format:check`, `npm run check`, `npm test`, and `npm run test:vscode` from `extensions/vscode/`; both test scripts rebuilt the extension payload. New operations were also exercised inside user-defined functions. Early failing diagnostic-expectation and hover-assertion runs were corrected before their commits.

Deliberately left undone: `Gcd`, options, block piecewise, composable `Solve`, and changing whether canonical built-ins can be overridden were outside the requested operation scope. The extraction test covers tagged `lemma` blocks in the README, current reference and guides, excluding historical-banner files; inline prose and untagged snippets are not automatically extracted. A visual assessment of alternate VS Code editor layouts and performance benchmarking on large symbolic matrices were not performed. The unrelated untracked `kernel/examples/lin_alg.lemma` was preserved.

## Run summary — v0.10 symbolic linear algebra

The v0.10 packet extends the v0.6/ADR 0007 requirement model. The ordered implementation commits are:

| Commit | Scope | Python tests at commit |
| --- | --- | --- |
| `58cd6db` | Conditional inverse and square solve, guarded substitution, requirement propagation, LaTeX and v0.10 spec. | 1,177 passed |
| `26ad169` | Exact certified `Rank`. | 1,184 passed |
| `95a677f` | Exact `NullSpace` bases and guarded list results. | 1,191 passed |
| `16248d9` | Exact `ColumnSpace` bases. | 1,197 passed |
| `c0c7f9d` | Exact complete `Eigenvalues` with multiplicities. | 1,204 passed |
| `e42a9fc` | Exact `Eigenvectors` with multiplicities and certified eigenspaces. | 1,211 passed |
| `fda3275` | Exact symbolic `Adjugate`. | 1,218 passed |

At each commit Ruff format/lint, strict mypy, Prettier, TypeScript, all 17 extension unit tests, and the actual VS Code integration test passed. The initial `NullSpace` extension-host run was affected by an unexpected edit in its temporary editor; its rerun passed. The final motivating example and condition-preserving indexing/solved LaTeX improvements were subsequently validated with **1,220 Python tests**, the same quality checks, 17 extension unit tests, and the VS Code integration test. The bundled KaTeX rendered a conditional inverse with `throwOnError` enabled.

The executable [symbolic linear algebra example](../docs/examples/linear-algebra-symbolic.lemma) uses built-ins throughout; a regression test runs the entire file and checks the determinant, trace, singular value, inverse identity, numeric and symbolic solutions, singular inconsistency witness, and transpose identity. The owner's `kernel/examples/lin_alg.lemma` was updated to match but remains untracked.

Limits: `Rank`, `NullSpace`, `ColumnSpace`, `Eigenvalues`, and `Eigenvectors` conservatively reject matrices with free symbols, floating-point entries, and unsupported exact forms rather than giving generic or partial answers. Visible matrix-entry denominators are retained as conditions; domains erased by simplification before the operation cannot be reconstructed. General symbolic eigenspaces, arbitrary relational assumptions, calculus changes, and canonical built-in overrides remain outside this packet. Large symbolic matrices were not performance-benchmarked. The extension build was tested but the already-installed VSIX was not reinstalled in this packet.

## Calculus packet run (v0.11) — 2026-12-01

Scope: the owner's pre-flight items and the v0.11 calculus packet, specified
phase by phase in [docs/specs/v0.11.md](../docs/specs/v0.11.md) before coding,
with [ADR 0015](../docs/decisions/0015-calculus-results.md) for the new types
and modules.

### Pre-flight

- The "uncommitted canonical-name rendering changes" were not in the working
  tree: they were already committed as `bf3167b Render canonical structured
  value text` (including `test_display_roundtrip.py`). The tree was clean, so
  there was nothing to commit. All checks were green on that HEAD (1,232
  Python tests, ruff, strict mypy, Prettier, TypeScript, 17 extension tests).
- `fb95e76` adds the rule protecting untracked user files under
  `kernel/examples/` to `docs/AGENTS.md`. New examples go under
  `docs/examples/`. No file under `kernel/examples/` was modified.

### Commits

| Commit | Item |
| --- | --- |
| `2165df8` | Phase 0: `Infinity` constant; SymPy `Piecewise` answers become predicate-conditional values, scalar case splits or located errors; unevaluated integrals print in Lemma syntax; raw-spelling corpus test. |
| `7eaee5c` | Phase 1: `Diff(f, x, 2, y)`; `Gradient`, `Hessian`, `Jacobian`. |
| `a62acf4` | Phase 2: `Solve eq1, eq2 for x, y` with certified complete exact solution sets and `real(x)`-style declarations. |
| `aff68d4` | Phase 3: `DSolve` for linear ODEs with initial conditions, function binding and prime-notation LaTeX; the erased-denominator substitution rule. |
| (this commit) | `docs/examples/calculus.lemma`, its end-to-end test, the calculus guide and this summary. |

Each phase landed as one commit rather than one per bullet. The bullets
within a phase share the same files (for example `Infinity` output and the
`Piecewise` conversion), so splitting them would have needed partial-hunk
staging without adding any independent verification.

### Results for the five problems

All five are solved by built-ins in
[docs/examples/calculus.lemma](../docs/examples/calculus.lemma), pinned by
`kernel/tests/test_calculus_example.py`, which runs every line through both
`Session` and the Infoview execution path.

1. The critical points are `(0, 0)`, `(1, 1)` and two nonreal conjugate
   points. `for real(x), real(y)` gives `(0, 0), (1, 1)`. The Hessian at
   `(0, 0)` has negative determinant (saddle), and at `(1, 1)` it has
   eigenvalues 3 and 9 (minimum).
2. `Gradient` gives `Vector([3*x^2 - 3*y, -3*x + 3*y^2])`. The Jacobian of
   `F(x, y) = Vector([x^2*y, Sin(x*y)])` is
   `Matrix([[2*x*y, x^2], [y*Cos(x*y), x*Cos(x*y)]])`.
3. `y(t) = Sin(t)/3 + Sin(2*t)/3`, verified by substitution. The Infoview
   LaTeX shows `y''(t) + 4 y(t) = sin t, y(0) = 0, y'(0) = 1 ⟹ y(t) = ...`.
4. `y(t) = C1*Exp(k*t)`, and `y(Ln(2)/k)` is `2*C1 where k != 0`.
5. `1/a where a > 0 (diverges for a <= 0)`; `At(I, a=2)` is `1/2` and
   `a=-1` reports the violated requirement with the divergence statement.

### Decisions made without owner input (documented in the spec)

- `inf` stays a compatibility input spelling and `∞` maps to `Infinity`;
  `oo` is an ordinary name. Output changed from `inf` to `Infinity`, which
  is a deliberate v0.11 output change.
- Convergence conditions are restated on the real line, using only listed
  rewrites that are each sufficient. For example `|arg(a)| < pi/2` becomes
  `a > 0`. A nonreal parameter is therefore rejected conservatively.
  Divergence is claimed only when it is certified by evaluating the
  complement.
- Unevaluated integrals and sums remain exact values, as before. They now
  print as `Integrate(...)`/`Sum(...)` with readable hygienic variables
  rather than raw `Integral(...)`, instead of becoming errors, because
  existing hygiene tests rely on them.
- `Assuming(..., positive(a))` keeps the v0.6 retained-declaration display
  (`1/a where positive(a)`).
- A system's real solutions are requested with `Solve ... for real(x),
  real(y)`, reusing the `Assuming` declaration spelling. Points are complex
  by default and real ones are listed first.
- SymPy's `solve`/`solve_poly_system` silently return no solutions for a
  quintic system. Lemma therefore certifies completeness by comparing against
  a standard-monomial count of the radical ideal (Seidenberg's lemma).
  Parametric systems are rejected rather than given generic answers.
- `DSolve` is a statement that binds `y` as a function, so problem 4 can be
  evaluated. It is restricted to linear ODEs because nonlinear general
  solutions can omit singular solutions. Special-function solutions such as
  Airy functions are located errors.
- New general rule: `At` and function calls keep a `nonzero` requirement for
  a substituted denominator that disappears from the result. No existing
  test changed. Results whose denominator stays visible get no extra
  requirement.

### Verification (final tree)

From `kernel/`: `uv run ruff format --check .`, `uv run ruff check .`,
`uv run mypy --strict .` (71 source files, no issues) and `uv run pytest -q`
(1,390 passed). The tests also run every `lemma` block in the reference
pages, the guides and `docs/specs/v0.11.md`. From `extensions/vscode/`:
`npm run format:check`, `npm run build`, `npm run check` and `npm test`
(17/17 passed, including the new grammar cases). The real VS Code
extension-host suite (`npm run test:vscode`) passed (exit 0) on the final
tree. It does not yet assert completions for the new names.
Warm single-evaluation timings were measured with SymPy's cache warm, so
they understate cold runs: the parametric improper integral took 15 ms, the
critical-point system 25 ms and the forced-oscillator `DSolve` 13 ms.

### Findings and follow-ups

- The v0.10 spec's "Symbolic rank and null-space case splits" section was
  marked implemented, but no `CaseSplitValue` existed. v0.11 implements the
  scalar subset for calculus. Matrix `Rank`/`NullSpace` case splits are
  still unimplemented, and v0.10's status line overstates them.
- Results can still contain SymPy special-function names (`zeta`, `erf`),
  for example `Sum(1/k^p, k, 1, Infinity)` gives `zeta(p) where p > 1`.
  These are not raw-syntax leaks, but they are not Lemma input names either.
- The `docs/reference/errors.md` source-line anchors were already stale
  before this packet. The new rows link to modules without line anchors.
- `docs/README.md` was already not Prettier-clean before this packet; that
  is outside `format:check`'s scope.

## v0.12 syntax coherence packet — 2026-12-01

Scope: the owner's decisions on
[docs/plans/syntax-coherence.md](../docs/plans/syntax-coherence.md#owner-decisions-2026-12-01),
specified in [docs/specs/v0.12.md](../docs/specs/v0.12.md) and recorded as
[ADR 0016](../docs/decisions/0016-v012-syntax-rules.md), which supersedes the
conflicting parts of ADRs 0014 and 0015. No file under `kernel/examples/` was
modified; the owner's programs are rewritten as new files under
`docs/examples/`.

### Commits

| Commit        | Item                                                                                                                                                     |
| ------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `1f590be`     | Step 0: owner decisions, ADR 0016, v0.12 spec.                                                                                                           |
| `181e0ab`     | Phase 1: silent traps become located errors; strict `At`.                                                                                                |
| `2a8f151`     | Phase 2: `==` accepted in `Solve`/`DSolve` sugar equations.                                                                                              |
| `c607569`     | Phase 3: composable `Solve(...)`/`DSolve(...)`, solution sets, `At(expr, solution)`, no implicit binding, fresh `C₁` constants, `[x, y]` variable lists. |
| `2ea7789`     | Phase 4: `infinity`, `LinSolve`/`AsRow`/`AsColumn`, `Matmul` removed, `@` only, `M^n`, `Log(x, b)`, `M[i]` rows.                                         |
| `b578ece`     | Phase 5: requirements print as relations, one LaTeX wording, plain results round-trip.                                                                   |
| (this commit) | Phase 6: migration guide, documentation, grammar, v0.12 example programs and tests, this summary.                                                        |

### Verification

At every phase commit these all passed: `uv run ruff format --check .`,
`uv run ruff check .`, `uv run mypy --strict .` and `uv run pytest` from
`kernel/`, plus `npm run format:check`, `npm run build`, `npm run check`,
`npm test` (17/17) and `npm run test:vscode` from `extensions/vscode/`.

One process slip occurred: the Phase 4 commit was first made while one test
was failing. The failure was a migration-table check broken by Prettier
column padding. It was fixed and the commit was amended before anything else
built on it.

The final tree has 1,577 Python tests, including:

- a 52-case round-trip corpus that re-evaluates every plain result's text;
- a test tying every error message in the migration guide to a real
  triggering input;
- end-to-end tests of both v0.12 example programs through `Session` and the
  Infoview path.

### Every user-visible behavior change

Names and constants:

1. `Infinity` and `inf` are errors suggesting `infinity`. Results print
   `infinity`, and `∞` lexes as `infinity`.
2. `Pi`, `PI`, `True`, `False` and `oo` are "did you mean" errors instead of
   silent symbols. `E` and `I` remain ordinary names.
3. `real`, `positive`, `negative`, `integer` and `where` are reserved.
   Declarations still work inside `Assuming` and variable lists.
4. `Linsolve`, `Asrow` and `Ascolumn` are renamed to `LinSolve`, `AsRow` and
   `AsColumn`. `Matmul` is removed. The old spellings are errors naming the
   replacement.
5. `Log(x)` is an error. `Log(x, b)` is the base-`b` logarithm and `Ln` is
   the only natural logarithm. `Log` is reserved.

Syntax traps:

6. A lowercase command word followed by an operand (`integrate x^2 dx`,
   `lim x->0 ...`) is an error instead of a product. An undefined lowercase
   command call suggests the capitalized call.
7. `**` is an error suggesting `^`.
8. The hybrids `Integrate(f) dx` and `Sum(f), k = 1..3` are removed.
9. `Det(A) = 0`, `f(2) = 3` and `x + 1 = 3` report "This is an equation, not
   a definition." Previously they reported a reserved name, invalid
   parameters or an invalid left side.
10. `At` rejects bindings that name no free variable. This includes values
    whose variable was erased by simplification, such as
    `At(x<0 or x>=0, x=i)`.

Relations, solving and substitution:

11. `Solve`/`DSolve` statement equations accept `==` as well as `=`.
    Inequalities are rejected as equations, and inside calls equations must
    use `==`.
12. `Solve(eq, ..., vars)` and `DSolve(ode, ics, ..., y(t))` are calls that
    can be bound. The statement sugar desugars to them.
13. A system's solutions print as `{x = 0, y = 0}, {x = 1, y = 1}` instead of
    `(x, y) = (0, 0), (1, 1)`. Named solution sets print `points: ...`.
14. `points[k]` is a solution and `At(expr, points[k])` substitutes it.
    Single-variable sets index to values.
15. Several variables must be written `for [x, y]`; `for x, y` is an error.
    `Diff(f, [x, y])` is accepted.
16. Requirements on parameters carry through solution sets. A requirement on
    a solve variable is an error. Solutions needing non-Lemma functions
    (`LambertW`) are errors.
17. `DSolve` no longer binds its unknown; `y = DSolve(...)` binds it.
    Integration constants skip bound names and display as `C₁`, `C₂`. `C₁`
    and `C1` are the same name.

Operators and indexing:

18. `*` between two vectors or matrices is an error suggesting `@`, `Dot` or
    `.*`.
19. `M^n` works for square matrices and exact integers. Negative powers
    carry the inverse's condition.
20. `M[i]` returns row `i`, so `M[i][j]` equals `M[i, j]`.

Display:

21. `positive(a)` and `negative(a)` requirements print `a > 0` and `a < 0`.
    Violation messages use the same spelling, for example
    `Assumption violated: -1 > 0.`
22. Conditional vectors and matrices use `where` in LaTeX instead of
    `valid for`.
23. Calculus answers that need functions outside Lemma (`erf`, `zeta`, `Si`,
    `polar_lift`) stay unevaluated and print in Lemma syntax.
    `Integrate(1/(x^2+a), x, 0, infinity)` is now an unevaluated value
    rather than an error. `Diff` prints as `Diff(...)`.

Python API:

24. `SolutionValue` and `SystemSolutionValue` are replaced by
    `SolutionSetValue` and `SolutionPoint`. `ODESolutionValue` is replaced by
    `FunctionValue` with a display-only `origin`. `FunctionValue` gains
    `requirements`.

Editor:

25. Completions, hover and highlighting use the new catalog names, and
    declaration words are highlighted. Labels include `SOLVE → points` and
    `DSOLVE → y` for bound calls.

### Known limits and follow-ups

- `kernel/examples/{calc,lin_alg,main,math}.lemma` are owner files and still
  use v0.11 spellings (`Infinity`, `inf`, `Linsolve`, `for x, y`, `DSolve`
  binding). They now show located v0.12 errors; the v0.12 versions are in
  `docs/examples/`.
- Historical guides (`assumptions.md`, `conditions.md`) keep their v0.5/v0.6
  examples, as their banners state.
- Requirement violation messages show the substituted relation (`-1 > 0`)
  rather than the original one.
- Case-split equation operands are rejected rather than solved per branch.
- Named eigenvalue results still read `ev = λ₁ = ...`.
