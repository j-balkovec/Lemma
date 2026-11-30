# Per-line cache benchmark

Run from `extensions/vscode/` after `npm run build`:

```sh
node scripts/benchmark-snapshots.cjs
```

The benchmark keeps one Python worker alive, runs an expensive exact integral on
line 1 followed by 20 cheap definitions, and changes the last definition. It
compares 20 paired streamed requests for new document identities (fresh) with a
reused identity (cached), checking that complete results match. Timings include
Node-to-Python transport, worker execution, serialization and line-event
handling; they exclude VS Code webview rendering and worker startup. The first
cached run is warm. This is one workload, not a general performance guarantee.

On this machine, the 20-sample median was 14.44 ms fresh and 0.38 ms cached,
about 37.7× faster. The raw samples are in
[snapshot-cache-local.json](data/snapshot-cache-local.json).

A separate controlled cancellation simulation starts eight runs at each interval,
reuses a worker after completion, and terminates the worker whenever the next
run begins first. At 10 ms and 50 ms between starts, 7 of 8 runs were cancelled;
at 400 ms, 0 of 8 were cancelled. These are deliberately controlled starts,
not measurements of actual user behavior or VS Code's typing debounce. No user
telemetry was collected. A cancelled worker loses its snapshots, so a subsequent
run must recompute its prefix. Results vary with startup cost and workload.
