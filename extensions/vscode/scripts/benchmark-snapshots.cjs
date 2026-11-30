const { performance } = require('node:perf_hooks');
const path = require('node:path');
const { LanguageWorkerClient } = require('../dist/workerClient');
const python =
  process.env.LEMMA_TEST_PYTHON ||
  path.resolve(__dirname, '../../../kernel/.venv/bin/python');
const launcher = path.resolve(__dirname, '../python/lemma_tooling/launch.py');
const make = () => new LanguageWorkerClient(python, launcher, 15000);
const source = (n) =>
  [
    's=integrate(exp(-x^2),x,0,1)',
    ...Array.from({ length: 20 }, (_, i) => `t${i}=${i === 19 ? n : i}`),
  ].join('\n');
const median = (values) =>
  [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function main() {
  const client = make();
  const fresh = [],
    cached = [];
  try {
    await client.runStreaming(source(0), 'cached', () => {});
    for (let i = 1; i <= 20; i++) {
      const text = source(i);
      let start = performance.now();
      const baseline = await client.runStreaming(text, `fresh-${i}`, () => {});
      fresh.push(performance.now() - start);
      start = performance.now();
      const improved = await client.runStreaming(text, 'cached', () => {});
      cached.push(performance.now() - start);
      if (JSON.stringify(baseline) !== JSON.stringify(improved))
        throw new Error('Cached and fresh results differ.');
    }
  } finally {
    client.dispose();
  }
  const simulations = [];
  for (const interval of [10, 50, 400]) {
    let active,
      cancellations = 0,
      completed = 0;
    let simulationClient = make();
    const jobs = [];
    for (let i = 0; i < 8; i++) {
      if (active && !active.done) {
        simulationClient.dispose();
        simulationClient = make();
        cancellations++;
      }
      const job = { client: simulationClient, done: false };
      active = job;
      jobs.push(
        job.client
          .runStreaming(source(i), 'document', () => {})
          .then(() => {
            completed++;
          })
          .catch(() => {})
          .finally(() => {
            job.done = true;
          }),
      );
      await wait(interval);
    }
    await Promise.all(jobs);
    simulationClient.dispose();
    simulations.push({
      interval_ms: interval,
      starts: 8,
      cancellations,
      completed,
    });
  }
  process.stdout.write(
    JSON.stringify(
      {
        samples: 20,
        fresh_ms: fresh,
        cached_ms: cached,
        fresh_median_ms: median(fresh),
        cached_median_ms: median(cached),
        speedup: median(fresh) / median(cached),
        simulations,
      },
      null,
      2,
    ) + '\n',
  );
}
main().catch((error) => {
  process.stderr.write(String(error) + '\n');
  process.exitCode = 1;
});
