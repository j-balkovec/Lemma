# Benchmark and compatibility evidence

Reports explain scope and methodology; [data/](data/) holds the original JSON
snapshots. Moving those files does not regenerate measurements or update their
embedded paths, source hashes or environment metadata.

| Report | Raw evidence |
| --- | --- |
| [S1 integration performance](s1-integration.md): construction, sampling, rendering and complete CLI | [Final integration measurements](data/s1-integration.json); [pre-cache baseline](data/s1-integration-before-cache.json) |
| [S1 construction and sampling](s1-sampling.md): independent local measurement set | [Sampling measurements](data/s1-sampling.json) |
| [S1 legacy compatibility](s1-integration.md#legacy-compatibility): 40 cases / 145 result lines, zero differences from fixed S0 | [Detailed corpus and results](data/s1-legacy-compatibility.json); [final comparison](data/s1-final-compatibility.json) |
| [First S2 conditions performance and compatibility](s2-conditions.md): 30 warm samples/scenario and legacy comparison against v0.4 | [Timings](data/s2-conditions.json); [compatibility](data/s2-legacy-compatibility.json) |
| [S2 scoped assumptions performance and verification](s2-assumptions.md): 30 warm samples/scenario and expanded legacy comparison against v0.5 | [Timings](data/s2-assumptions.json); [case corpus](data/s2-assumptions-cases.json); [compatibility](data/s2-assumptions-compatibility.json) |

The [benchmark harnesses](../../kernel/benchmarks/) accept explicit output paths.
Follow the report's reproduction commands from `kernel/`; use a new filename for
new measurements to preserve dated evidence. Absolute paths inside older JSON
are historical provenance; the configurable compatibility helper replaces those
paths for a fresh run.

Local timings do not establish platform-wide latency guarantees, and sampled
compatibility cases do not prove equivalence for every possible program.
