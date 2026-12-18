// Clean studio poster (no UI) from the actual WebGL model, used as loading/fallback poster.
import { chromium } from 'playwright-core';
import path from 'node:path';
import fs from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const out = path.join(root, '_review', 'web', 'aqua08-poster.png');
const browser = await chromium.launch({
  headless: true,
  executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  args: ['--ignore-gpu-blocklist', '--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const context = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
const page = await context.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto('http://127.0.0.1:4173/?poster=1&freeze=1', { waitUntil: 'domcontentloaded', timeout: 60000 });
await page.waitForFunction(() => document.documentElement.dataset.aquaReady === '1', null, { timeout: 90000 });
await page.waitForTimeout(1800);
const info = await page.evaluate(() => ({ w: innerWidth, h: innerHeight, stage: document.querySelector('.stage').getBoundingClientRect().toJSON(), camera: window.__AQUA__.getCamera(), home: window.__AQUA__.getHomeDistance() }));
await page.screenshot({ path: out, type: 'png' });
fs.writeFileSync(path.join(root, '_review', 'web', 'poster-info.json'), JSON.stringify({ info, errors }, null, 2));
console.log('poster', out, info, 'errors', errors);
await browser.close();
