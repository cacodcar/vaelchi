// Run with node docs/_tools/check-chart.cjs <built HTML directory>.
const assert = require('node:assert/strict');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

async function check(browser, width, colorScheme) {
  const page = await browser.newPage({
    viewport: { width, height: 900 }, colorScheme, hasTouch: width < 600,
  });
  await page.route('https://**/*', route => route.abort());
  await page.goto(pathToFileURL(path.resolve(process.argv[2], 'index.html')).href);
  await page.evaluate(() => document.fonts.ready);

  const plot = page.getByRole('slider', { name: 'Inspect bicycle crossings' });
  const example = page.locator('.quick-example pre');
  for (const [days, total, peak] of [[2, 1600, 80], [3, 1580, 120], [2, 1600, 80]]) {
    await page.getByRole('button', { name: days + ' days' }).click();
    assert.ok((await example.innerText()).includes('kmeans(' + days + ')'));
    assert.ok((await example.innerText()).includes('# ' + total + '.0 ' + peak + '.0'));
    await plot.focus();
    for (const [key, value] of [
      ['End', 56], ['ArrowLeft', 55], ['Home', 1], ['PageUp', 9], ['Escape', 22],
    ]) {
      await page.keyboard.press(key);
      assert.equal(await plot.getAttribute('aria-valuenow'), String(value));
    }
    assert.equal(await plot.getAttribute('aria-valuetext'),
      'Wed 15:00–18:00 · 120 original / ' + peak + ' fitted');
    const chart = plot.locator('svg.bicycle-chart');
    const position = { x: 2, y: 50 };
    if (width < 600) await chart.tap({ position });
    else await chart.hover({ position });
    assert.equal(await plot.getAttribute('aria-valuenow'), '1');
    assert.ok(await plot.locator('text').evaluateAll(labels => labels.every(label => {
      const box = label.getBoundingClientRect();
      return box.left >= 0 && box.right <= window.innerWidth;
    })));
  }
  await page.close();
}

(async () => {
  const browser = await chromium.launch();
  try {
    await check(browser, 320, 'dark');
    await check(browser, 1280, 'light');
    console.log('Passed chart inspection, labels and quick-start synchronization.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
