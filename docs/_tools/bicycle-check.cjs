// Check the built lesson with the same Playwright installation as family docs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require('playwright');

const root = path.resolve(process.argv[2]);
const http = require('node:http');
const types = { '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html',
  '.png': 'image/png', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const server = http.createServer((request, response) => {
  const url = new URL(request.url, 'http://localhost');
  const file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
  if (!file.startsWith(root + path.sep) || !fs.existsSync(file) ||
      !fs.statSync(file).isFile()) return response.writeHead(404).end();
  response.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
  fs.createReadStream(file).pipe(response);
});

function home() {
  return `http://127.0.0.1:${server.address().port}/index.html`;
}

const evidence = path.join(root, '..', 'bicycle');
fs.mkdirSync(evidence, { recursive: true });

async function capture(page, name) {
  await page.waitForLoadState('load');
  await page.evaluate(() => document.fonts.ready);
  if (page.viewportSize().width === 1280) {
    // The theme scrolls the navigation to the active page on load.
    const logo = page.locator('.navbar-brand img:visible');
    assert.equal(await logo.count(), 1);
    await logo.scrollIntoViewIfNeeded();
  }
  assert.ok(await page.evaluate(() =>
    document.documentElement.scrollWidth <= window.innerWidth), name);
  await page.screenshot({ path: path.join(evidence, name + '.png'), fullPage: true });
}

async function check(browser, width, colorScheme) {
  const page = await browser.newPage({ viewport: { width, height: 900 }, colorScheme });
  const prefix = width + '-' + colorScheme;
  await page.goto(home());
  assert.equal(await page.locator('html').getAttribute('data-theme'), colorScheme);
  const buttons = page.locator('.bicycle-choice button');
  const state = page.locator('.bicycle-state:visible');
  for (const [index, expected, sources] of [
    [0, ['1,600', '80', '0'], 'Tue, Sat · Weights 5, 2'],
    [1, ['1,580', '120', '1'], 'Mon, Wed, Sat · Weights 4, 1, 2'],
  ]) {
    if (index) {
      await buttons.first().focus();
      await page.keyboard.press('Tab');
      assert.ok(
        await buttons.last().evaluate(el => el.matches(':focus-visible')));
      await page.keyboard.press('Space');
    }
    assert.equal(await buttons.nth(index).getAttribute('aria-pressed'), 'true');
    assert.equal(await state.count(), 1);
    assert.deepEqual(await state.locator('tbody td:last-child').allInnerTexts(), expected);
    assert.ok((await state.innerText()).includes(sources));
    assert.ok((await state.locator('svg title').textContent()).includes(expected[1] + ' reconstructed'));
    await capture(page, prefix + '-' + (index + 2));
  }
  await page.emulateMedia({ media: 'print' });
  assert.equal(await state.count(), 2);
  await page.emulateMedia({ media: 'screen' });
  await buttons.first().click();
  assert.equal(await buttons.first().getAttribute('aria-pressed'), 'true');
  await page.getByText('Run the example', { exact: true }).click();
  await capture(page, prefix + '-walkthrough');
  const [file] = await Promise.all([
    page.waitForEvent('download'),
    page.locator('article a[download]').click(),
  ]);
  assert.equal(file.suggestedFilename(), 'bicycle_week.py');
  await file.saveAs(path.join(evidence, file.suggestedFilename()));
  assert.deepEqual(fs.readFileSync(path.join(evidence, file.suggestedFilename())),
    fs.readFileSync(path.join(__dirname, '../../examples/bicycle_week.py')));
  await page.goto(home());
  await page.getByText('How were the days chosen?', { exact: true }).click();
  await page.waitForURL('**/clustering.html#chosen-days');
  await page.locator('#chosen-days').waitFor({ state: 'attached' });
  if (width === 1280) {
    await page.goto(new URL('search.html?q=bicycle', home()).href);
    await page.locator('#search-results a[href*="clustering.html"]').first().waitFor();
  }
  await page.close();
}

(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  server.unref();
  const browser = await chromium.launch();
  try {
    for (const width of [1280, 390, 768, 320]) {
      for (const theme of ['light', 'dark']) await check(browser, width, theme);
    }
    const plain = await browser.newPage({ javaScriptEnabled: false });
    await plain.goto(home());
    assert.equal(await plain.locator('.bicycle-state:visible h2:visible').count(), 2);
    console.log('Passed both fits, keyboard, downloads, links, print and no-script checks.');
  } finally {
    await browser.close();
    server.close();
  }
})();
