import { chromium } from 'playwright';
const [, , outDir, ...specs] = process.argv;
const browser = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1400, height: 1000 } });
page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') console.log('console:', m.text()); });
page.on('pageerror', e => console.log('pageerror:', e.message));
for (const s of specs) {
  const [name, view, mode] = s.split(':');
  const t0 = Date.now();
  await page.goto(`http://127.0.0.1:8765/index.html?shot&w=1400&h=1000&view=${view}&mode=${mode}`);
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 120000 });
  await page.locator('#c').screenshot({ path: `${outDir}/${name}.png` });
  console.log(name, Date.now() - t0, 'ms');
}
await browser.close();
