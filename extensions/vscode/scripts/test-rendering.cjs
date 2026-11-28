const fs = require('node:fs');
const path = require('node:path');
const net = require('node:net');
const { execFileSync } = require('node:child_process');
const assert = require('node:assert/strict');
const { runTests } = require('@vscode/test-electron');
const { chromium } = require('playwright-core');
const root = path.resolve(__dirname, '..');
const scratch = path.join(root, '.vscode-test');
const fixture = path.join(scratch, 'rendering-fixture.ipynb');
const ready = path.join(scratch, 'rendering-ready');
const done = path.join(scratch, 'rendering-done');
const screenshot = path.join(scratch, 'rendering.png');
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function main() {
  fs.mkdirSync(scratch, { recursive: true });
  for (const marker of [ready, done]) fs.rmSync(marker, { force: true });
  const python =
    process.env.LEMMA_TEST_PYTHON ??
    path.resolve(root, '../../kernel/.venv/bin/python');
  execFileSync(
    python,
    [
      '-I',
      path.resolve(root, '../../kernel/tests/render_notebook_fixture.py'),
      fixture,
    ],
    { timeout: 30000 },
  );
  const server = net.createServer();
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  const port = server.address().port;
  await new Promise((resolve) => server.close(resolve));
  const installed = [
    '/Applications/Visual Studio Code.app/Contents/MacOS/Code',
    '/Applications/Visual Studio Code.app/Contents/MacOS/Electron',
  ].find(fs.existsSync);
  const options = {
    extensionDevelopmentPath: root,
    extensionTestsPath: path.join(root, 'dist/test/integration/index.js'),
    extensionTestsEnv: {
      LEMMA_RENDER_FIXTURE: fixture,
      LEMMA_RENDER_READY: ready,
      LEMMA_RENDER_DONE: done,
    },
    launchArgs: [
      path.resolve(root, '../..'),
      '--disable-extensions',
      '--skip-welcome',
      '--skip-release-notes',
      '--disable-workspace-trust',
      '--remote-debugging-address=127.0.0.1',
      `--remote-debugging-port=${port}`,
      '--user-data-dir',
      path.join(scratch, 'rendering-user'),
      '--extensions-dir',
      path.join(scratch, 'extensions'),
    ],
  };
  if (process.env.VSCODE_EXECUTABLE_PATH ?? installed)
    options.vscodeExecutablePath =
      process.env.VSCODE_EXECUTABLE_PATH ?? installed;
  let failure;
  const running = runTests(options).catch((error) => {
    failure = error;
  });
  let browser;
  try {
    const deadline = Date.now() + 45000;
    while (!fs.existsSync(ready)) {
      if (failure) throw failure;
      if (Date.now() > deadline)
        throw new Error('Renderer fixture did not open.');
      await sleep(100);
    }
    browser = await chromium.connectOverCDP(`http://127.0.0.1:${port}`);
    const pages = browser.contexts().flatMap((context) => context.pages());
    const page = pages.find((item) => item.url().includes('workbench'));
    assert.ok(page, 'No VS Code workbench page was exposed.');
    await page.setViewportSize({ width: 1400, height: 1100 });
    let outputFrame;
    while (!outputFrame && Date.now() < deadline) {
      for (const frame of page.frames()) {
        if (
          await frame
            .locator('.lemma-output')
            .count()
            .catch(() => 0)
        ) {
          outputFrame = frame;
          break;
        }
      }
      if (!outputFrame) await sleep(100);
    }
    assert.ok(outputFrame, 'Notebook HTML output did not render.');
    const image = outputFrame.locator('img.lemma-plot');
    await image.waitFor({ state: 'visible' });
    await outputFrame.waitForFunction(() =>
      [...document.querySelectorAll('img.lemma-plot')].every(
        (item) => item.complete && item.naturalWidth > 100,
      ),
    );
    assert.equal(await outputFrame.locator('math').count(), 2);
    const geometry = await outputFrame.locator('math').first().boundingBox();
    assert.ok(
      geometry && geometry.width > 10 && geometry.height > 20,
      'MathML has no visible layout.',
    );
    assert.equal(await outputFrame.locator('.lemma-function').count(), 1);
    assert.equal(
      await outputFrame.locator('.lemma-function').textContent(),
      'f(x)=x^2+3*x',
    );
    await outputFrame.locator('.lemma-text summary').first().click();
    assert.ok(
      (await outputFrame
        .locator('.lemma-text')
        .first()
        .getAttribute('open')) !== null,
    );
    await outputFrame.locator('.lemma-text summary').first().click();
    await image.scrollIntoViewIfNeeded();
    const imageGeometry = await image.boundingBox();
    assert.ok(
      imageGeometry && imageGeometry.width > 200 && imageGeometry.height > 100,
    );
    await page.mouse.move(800, 850);
    await page.mouse.wheel(0, 320);
    await sleep(250);
    await page.screenshot({ path: screenshot });
    console.log(
      JSON.stringify({
        status: 'passed',
        visiblePlots: await image.count(),
        visibleMath: 2,
        textDisclosure: 'opens',
        screenshot,
      }),
    );
  } finally {
    fs.writeFileSync(done, 'done');
    if (browser) await browser.close();
    await running;
  }
  if (failure) throw failure;
}
main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
