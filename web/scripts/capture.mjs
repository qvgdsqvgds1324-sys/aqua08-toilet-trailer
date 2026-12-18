// Visual QA / poster capture with the installed Microsoft Edge (no browser download).
// Usage: node scripts/capture.mjs [url] [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..');
const url = process.argv[2] || 'http://127.0.0.1:4173/?spin=0';
const outDir = process.argv[3] || path.join(root, '..', '_review', 'web');
fs.mkdirSync(outDir, { recursive: true });

const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const browser = await chromium.launch({
  headless: true,
  executablePath: edge,
  args: [
    '--ignore-gpu-blocklist',
    '--enable-webgl',
    '--use-gl=angle',
    '--use-angle=swiftshader',
    '--enable-unsafe-swiftshader',
    '--disable-features=CalculateNativeWinOcclusion',
  ],
});

async function inspectPage(label, viewport, opts = {}) {
  const context = await browser.newContext({
    viewport,
    deviceScaleFactor: opts.dpr || 1,
    isMobile: !!opts.mobile,
    hasTouch: !!opts.mobile,
    reducedMotion: opts.reducedMotion || 'no-preference',
  });
  const page = await context.newPage();
  const logs = [];
  page.on('console', (msg) => logs.push(`[${msg.type()}] ${msg.text()}`));
  page.on('pageerror', (err) => logs.push(`[pageerror] ${err.message}`));
  page.on('requestfailed', (request) => logs.push(`[requestfailed] ${request.url()} ${request.failure()?.errorText}`));
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForFunction(() => document.documentElement.dataset.aquaReady === '1', null, { timeout: 90000 });
  await page.waitForTimeout(1400);
  const info = await page.evaluate(() => {
    const a = window.__AQUA__;
    const canvas = document.querySelector('#model-canvas');
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    const hot = Array.from(document.querySelectorAll('.hotspot')).map((el) => ({
      spot: el.dataset.spot,
      visible: el.classList.contains('is-visible'),
      transform: el.style.transform,
      rect: (() => { const r = el.querySelector('.hotspot__label').getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right), bottom: Math.round(r.bottom) }; })(),
    }));
    const q = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right), bottom: Math.round(r.bottom) }; };
    return {
      ready: document.documentElement.dataset.aquaReady,
      viewport: { w: innerWidth, h: innerHeight },
      scroll: { w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight },
      webgl: gl ? gl.getParameter(gl.VERSION) : null,
      state: a?.state,
      center: a?.center.toArray(),
      size: a?.size.toArray(),
      home: a?.getHomeDistance(),
      camera: a?.getCamera(),
      hotspots: hot,
      rects: { header: q('.site-header'), copy: q('.hero__copy'), title: q('h1'), stats: q('.stats'), stage: q('.stage'), ui: q('.viewer-ui'), hint: q('.hint'), footer: q('.site-footer'), buttons: q('.hero__actions') },
      fonts: { title: getComputedStyle(document.querySelector('h1')).fontFamily, body: getComputedStyle(document.body).fontFamily },
    };
  });
  const full = path.join(outDir, `${label}-${viewport.width}.png`);
  await page.screenshot({ path: full, fullPage: false });
  if (opts.fullPage) await page.screenshot({ path: path.join(outDir, `${label}-${viewport.width}-full.png`), fullPage: true });
  fs.writeFileSync(path.join(outDir, `${label}-${viewport.width}.json`), JSON.stringify({ info, logs }, null, 2));
  console.log(`\n=== ${label} ${viewport.width}x${viewport.height} ===`);
  console.log('logs:', logs.length ? logs : 'clean');
  console.log(JSON.stringify(info, null, 2));
  await context.close();
}

await inspectPage('desktop', { width: 1440, height: 900 }, { fullPage: false });
await inspectPage('laptop', { width: 1280, height: 800 });
await inspectPage('mobile', { width: 390, height: 844 }, { mobile: true, dpr: 2, fullPage: true });
await browser.close();
