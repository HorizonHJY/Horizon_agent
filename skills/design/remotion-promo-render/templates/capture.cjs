// capture.cjs — real page captures for a promo video.
// Run it from a directory where require('playwright') resolves (e.g. the
// product's frontend/ folder), as CommonJS.
//   PW='<password>' node capture.cjs
const { chromium } = require('playwright');
const fs = require('fs');

const BASE = 'https://example.com';           // product origin
const OUT = '/Users/<you>/video/<product>/public/textures/live';
const USER = 'me';
const layout = {};

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();

  // Authenticated pages: log in through the form first, then navigate.
  await page.goto(BASE + '/login', { waitUntil: 'networkidle' });
  await page.locator('input').first().fill(USER);
  await page.locator('input[type=password]').fill(process.env.PW);
  await page.getByRole('button', { name: /Sign In/i }).click();
  await page.waitForTimeout(2500);

  async function shoot(name, path, opts = {}) {
    await page.goto(BASE + path, { waitUntil: 'networkidle' });
    if (opts.tab) { await page.getByText(opts.tab, { exact: true }).click(); await page.waitForTimeout(1000); }
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(900);
    layout[name] = { pageH: await page.evaluate(() => document.documentElement.scrollHeight) };
    await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true });
    if (!opts.cutouts) return;
    layout[name].boxes = {};
    for (const c of opts.cutouts) {
      const els = await page.locator(c.sel).all();
      const n = c.all ? Math.min(els.length, c.max || 12) : Math.min(els.length, 1);
      const arr = [];
      for (let i = 0; i < n; i++) {
        const box = await els[i].boundingBox();
        if (!box) continue;
        arr.push({ x: Math.round(box.x), y: Math.round(box.y), w: Math.round(box.width), h: Math.round(box.height) });
        try { await els[i].screenshot({ path: `${OUT}/${c.name}${c.all ? i : ''}.png`, omitBackground: !!c.transparent }); } catch {}
      }
      layout[name].boxes[c.key || c.name] = c.all ? arr : arr[0];
    }
  }

  await shoot('market', '/market', { cutouts: [{ name: 'card', sel: '.market-card', all: true, max: 6 }] });
  await shoot('post', '/market', { tab: 'Post Item' });

  fs.writeFileSync('/Users/<you>/video/<product>/src/layout.json', JSON.stringify(layout, null, 2));
  await browser.close();
})();
