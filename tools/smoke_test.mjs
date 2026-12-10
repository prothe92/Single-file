// Loads singlefile.html in headless Chromium and reports whether the Unity
// engine booted without reaching for the network.
//   node tools/smoke_test.mjs            # via file://
//   node tools/smoke_test.mjs http://... # via a server
import { chromium } from 'playwright';

const arg = process.argv[2];
const target = arg && arg.startsWith('http')
  ? arg
  : 'file://' + process.cwd() + '/singlefile.html';

const browser = await chromium.launch({
  args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const page = await browser.newPage({ viewport: { width: 900, height: 600 } });
const errors = [];
const failedRequests = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('requestfailed', (r) => failedRequests.push(r.url().slice(0, 100)));

await page.goto(target, { timeout: 120000 });

let booted = false;
for (let i = 0; i < 90; i++) {
  booted = await page.evaluate(
    () => getComputedStyle(document.getElementById('loading-wrapper')).display === 'none'
  );
  if (booted) break;
  await page.waitForTimeout(1000);
}

const canvas = await page.evaluate(() => {
  const c = document.getElementById('unity-canvas');
  return c ? `${c.width}x${c.height}` : 'none';
});

console.log(JSON.stringify({
  booted,
  canvas,
  failedRequests: failedRequests.filter((u) => !u.includes('gmsoft')),
  errors: [...new Set(errors)],
}, null, 2));

await browser.close();
process.exit(booted ? 0 : 1);
