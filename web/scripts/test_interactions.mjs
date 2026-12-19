// End-to-end smoke test in installed Edge: auto-rotate, toggles, presets, drag, hover hotspot, mobile bounds.
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const out = path.join(root, '_review', 'web');
fs.mkdirSync(out, { recursive: true });
const url = process.argv[2] || 'http://127.0.0.1:4173/';

const browser = await chromium.launch({
  headless: true,
  executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  args: ['--ignore-gpu-blocklist', '--enable-webgl', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
const results = {};
let failed = 0;
function check(name, ok, detail = '') {
  results[name] = { ok: Boolean(ok), detail };
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  — ' + detail : ''}`);
  if (!ok) failed += 1;
}
const pause = (ms) => new Promise((r) => setTimeout(r, ms));

// ------------------------------------------------------------------ desktop flow
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
const page = await ctx.newPage();
page.setDefaultTimeout(120000);
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await page.goto(url, { waitUntil: 'domcontentloaded' });
await page.waitForFunction(() => document.documentElement.dataset.aquaReady === '1', null, { timeout: 90000 });
await pause(900);
const initial = await page.evaluate(() => ({ cam: window.__AQUA__.getCamera(), state: { ...window.__AQUA__.state } }));
check('model loads and WebGL scene is ready', initial.state.ready === true, `home distance ${await page.evaluate(() => window.__AQUA__.getHomeDistance().toFixed(2))}`);
const doorsInitially = await page.evaluate(() => window.__AQUA__.getDoors());
check('all eight folding ladders start folded and hidden', doorsInitially.length === 8 && doorsInitially.every((d) => d.progress === 0 && d.target === 0 && d.stepsVisible === false && d.ladderFoldDeg > 100), `${doorsInitially.length} doors, ${doorsInitially.filter((d) => d.stepsVisible).length} stairs visible, fold ${doorsInitially[0].ladderFoldDeg.toFixed(1)}°`);
check('auto-rotate is on by default', initial.state.auto === true);
const btn = await page.locator('#btn-spin').getAttribute('aria-pressed');
check('auto-rotate toggle exposes pressed state', btn === 'true');
let distMove = 0;
for (let i = 0; i < 24; i += 1) {
  await pause(300);
  const moved = await page.evaluate(() => window.__AQUA__.getCamera().position);
  distMove = Math.hypot(moved[0] - initial.cam.position[0], moved[1] - initial.cam.position[1], moved[2] - initial.cam.position[2]);
  if (distMove > 0.03) break;
}
check('auto-rotate moves the camera', distMove > 0.03, `delta ${distMove.toFixed(3)} m`);

await page.locator('#btn-spin').click();
await pause(700);
const stop1 = await page.evaluate(() => ({ cam: window.__AQUA__.getCamera().position, state: { ...window.__AQUA__.state }, label: document.querySelector('#btn-spin-label').textContent }));
await pause(650);
const stop2 = await page.evaluate(() => window.__AQUA__.getCamera().position);
const drift = Math.hypot(stop2[0] - stop1.cam[0], stop2[1] - stop1.cam[1], stop2[2] - stop1.cam[2]);
check('auto-rotate toggle stops the camera', stop1.state.auto === false && drift < 0.01, `drift ${drift.toFixed(4)} m, label "${stop1.label}"`);

await page.locator('.hotspot[data-spot="cabins"]').hover();
await page.waitForFunction(() => {
  const el = document.querySelector('.hotspot[data-spot="cabins"] .hotspot__label');
  const s = getComputedStyle(el);
  return s.opacity === '1' && s.visibility === 'visible';
}, null, { timeout: 8000 });
const hover = await page.evaluate(() => {
  const el = document.querySelector('.hotspot[data-spot="cabins"] .hotspot__label');
  const s = getComputedStyle(el);
  return { opacity: s.opacity, visibility: s.visibility, text: el.innerText };
});
check('hotspot reveals its caption on hover', hover.opacity === '1' && hover.visibility === 'visible', hover.text.replace(/\n/g, ' / '));
await page.screenshot({ path: path.join(out, 'state-hover-cabins.png') });
await page.mouse.move(720, 150);
await pause(250);

async function clickPreset(view, file) {
  await page.locator(`.segmented button[data-view="${view}"]`).click();
  await page.waitForFunction(() => window.__AQUA__.state.tween === null, null, { timeout: 12000 });
  await pause(400);
  const result = await page.evaluate(() => ({ cam: window.__AQUA__.getCamera(), state: { ...window.__AQUA__.state } }));
  if (file) await page.screenshot({ path: path.join(out, file) });
  return result;
}
const front = await clickPreset('front', 'state-front.png');
check('preset "Фасад" moves camera and sets active view', front.state.activePreset === 'front' && front.state.tween === null, `camera ${front.cam.position.map((v) => v.toFixed(2)).join(', ')}`);
const rear = await clickPreset('rear', 'state-rear.png');
check('preset "Корма" moves camera to reverse side', rear.state.activePreset === 'rear' && rear.cam.position[0] < rear.cam.target[0] - 1, `camera ${rear.cam.position.map((v) => v.toFixed(2)).join(', ')}`);
const roof = await clickPreset('roof', 'state-roof.png');
check('preset "Кровля" shows the solar array from above', roof.state.activePreset === 'roof' && roof.cam.position[1] > roof.cam.target[1] + 4, `camera ${roof.cam.position.map((v) => v.toFixed(2)).join(', ')}`);
await page.locator('.hotspot[data-spot="solar"]').hover();
await page.waitForFunction(() => {
  const el = document.querySelector('.hotspot[data-spot="solar"] .hotspot__label');
  const s = getComputedStyle(el);
  return s.opacity === '1' && s.visibility === 'visible';
}, null, { timeout: 8000 });
const solarTip = await page.locator('.hotspot[data-spot="solar"] .hotspot__label').innerText();
check('solar hotspot reveals its caption', solarTip.includes('Солнечная кровля') && solarTip.includes('4 панели'), solarTip.replace(/\n/g, ' / '));
await page.screenshot({ path: path.join(out, 'state-roof-solar-tip.png') });
await page.mouse.move(720, 150);
await pause(250);
await page.locator('#btn-reset').click();
await page.waitForFunction(() => window.__AQUA__.state.tween === null, null, { timeout: 12000 });
await pause(400);
const reset = await page.evaluate(() => ({ cam: window.__AQUA__.getCamera(), state: { ...window.__AQUA__.state }, active: Array.from(document.querySelectorAll('.segmented button.is-active')).map((b) => b.dataset.view) }));
check('reset returns to the hero view', reset.state.activePreset === 'hero' && reset.active.join(',') === 'hero' && reset.cam.position[0] > reset.cam.target[0] + 2, `camera ${reset.cam.position.map((v) => v.toFixed(2)).join(', ')}`);
await page.locator('.hotspot[data-spot="fairing"]').hover();
await page.waitForFunction(() => {
  const el = document.querySelector('.hotspot[data-spot="fairing"] .hotspot__label');
  const s = getComputedStyle(el);
  return s.opacity === '1' && s.visibility === 'visible';
}, null, { timeout: 8000 });
const fairingTip = await page.locator('.hotspot[data-spot="fairing"] .hotspot__label').innerText();
check('drawbar overlay hotspot reveals its caption', fairingTip.includes('Накладка на дышло') && fairingTip.includes('латунь'), fairingTip.replace(/\n/g, ' / '));
await page.screenshot({ path: path.join(out, 'state-fairing-tip.png') });
await page.mouse.move(720, 150);
await pause(250);

// Individual door: hover hint, raycast click, warm cabin reveal and three-tier pull-out stair.
await page.mouse.move(1060, 475);
await page.waitForFunction(() => document.querySelector('#door-tip').classList.contains('is-visible'), null, { timeout: 20000 });
const doorHover = await page.evaluate(() => ({ text: document.querySelector('#door-tip').textContent, cursorClass: document.querySelector('#model-canvas').className }));
check('door leaf shows an individual open hint on hover', doorHover.text.includes('Открыть кабину 04') && doorHover.cursorClass.includes('is-door-hover'), doorHover.text);
await page.screenshot({ path: path.join(out, 'state-door-hover.png') });
await page.mouse.click(1060, 475);
await page.waitForFunction(() => window.__AQUA__.getDoors().some((d) => d.key === 'A_04' && d.target === 1 && d.progress >= 0.999), null, { timeout: 90000 });
await page.mouse.move(700, 150);
await pause(900);
const oneDoor = await page.evaluate(() => ({ doors: window.__AQUA__.getDoors(), state: { ...window.__AQUA__.state }, label: document.querySelector('#btn-doors-label').textContent, count: document.querySelector('#doors-count').textContent, pressed: document.querySelector('#btn-doors').getAttribute('aria-pressed'), zoom: window.__AQUA__.getDoorZoom(), pins: document.querySelectorAll('.hotspot.is-visible').length }));
check('clicking a door opens exactly that cabin', oneDoor.state.doorsTarget === 1 && oneDoor.state.doorsOpen === 1 && oneDoor.doors.some((d) => d.key === 'A_04' && d.progress === 1), `doors target ${oneDoor.state.doorsTarget}, actual ${oneDoor.state.doorsOpen}`);
check('the opened cabin slides out its own steel ladder and swings it down', oneDoor.doors.find((d) => d.key === 'A_04').stepsVisible === true && oneDoor.doors.find((d) => d.key === 'A_04').ladderFoldDeg < 0.05 && oneDoor.doors.filter((d) => d.stepsVisible).length === 1 && oneDoor.zoom > 1.01, `fold ${oneDoor.doors.find((d) => d.key === 'A_04').ladderFoldDeg.toFixed(2)}°, zoom ×${oneDoor.zoom.toFixed(3)}`);
check('door CTA reflects partial open state and pins step aside', oneDoor.label === 'Открыть все двери' && oneDoor.count === '1 / 8' && oneDoor.pressed === 'false' && oneDoor.pins === 0, `${oneDoor.label}, ${oneDoor.count}, pins ${oneDoor.pins}`);
await page.screenshot({ path: path.join(out, 'state-door-open-one.png'), timeout: 120000 });
await page.locator('#btn-doors').click();
await page.waitForFunction(() => window.__AQUA__.getDoors().every((d) => d.target === 1 && d.progress >= 0.999), null, { timeout: 120000 });
await pause(1000);
const allDoors = await page.evaluate(() => ({ doors: window.__AQUA__.getDoors(), state: { ...window.__AQUA__.state }, label: document.querySelector('#btn-doors-label').textContent, count: document.querySelector('#doors-count').textContent, pressed: document.querySelector('#btn-doors').getAttribute('aria-pressed'), zoom: window.__AQUA__.getDoorZoom() }));
check('"Открыть все двери" reveals all eight cabins and eight unfolded steel ladders', allDoors.state.doorsOpen === 8 && allDoors.doors.every((d) => d.progress === 1 && d.stepsVisible && d.ladderFoldDeg < 0.05) && allDoors.pressed === 'true' && allDoors.label === 'Закрыть двери' && allDoors.count === '8 / 8', `${allDoors.count}, zoom ×${allDoors.zoom.toFixed(3)}`);
check('camera eases back to frame the opened footprint', allDoors.zoom > 1.15, `zoom ×${allDoors.zoom.toFixed(3)}`);
await page.screenshot({ path: path.join(out, 'state-doors-open-all.png'), timeout: 120000 });
await page.locator('#btn-doors').click();
await page.waitForFunction(() => window.__AQUA__.getDoors().every((d) => d.target === 0 && d.progress <= 0.0001), null, { timeout: 120000 });
await pause(700);
const closedAgain = await page.evaluate(() => ({ doors: window.__AQUA__.getDoors(), state: { ...window.__AQUA__.state }, label: document.querySelector('#btn-doors-label').textContent, count: document.querySelector('#doors-count').textContent, zoom: window.__AQUA__.getDoorZoom(), pins: document.querySelectorAll('.hotspot.is-visible').length }));
check('closing the doors folds and retracts every ladder and restores the hero framing', closedAgain.state.doorsOpen === 0 && closedAgain.doors.every((d) => !d.stepsVisible && d.ladderFoldDeg > 100) && closedAgain.label === 'Открыть двери' && closedAgain.count === '0 / 8' && closedAgain.zoom < 1.0001 && closedAgain.pins > 0, `zoom ×${closedAgain.zoom.toFixed(3)}, pins ${closedAgain.pins}`);

// toggling on from the small control makes the camera orbit again
await page.locator('#btn-spin-small').click();
const on1 = await page.evaluate(() => ({ cam: window.__AQUA__.getCamera().position, state: { ...window.__AQUA__.state } }));
let deltaOn = 0;
for (let i = 0; i < 20; i += 1) {
  await pause(300);
  const probe = await page.evaluate(() => window.__AQUA__.getCamera().position);
  deltaOn = Math.hypot(probe[0] - on1.cam[0], probe[1] - on1.cam[1], probe[2] - on1.cam[2]);
  if (deltaOn > 0.02) break;
}
check('small 360° control restarts auto-rotation', on1.state.auto === true && deltaOn > 0.02, `delta ${deltaOn.toFixed(3)} m`);

// pointer drag should orbit and stop temporary auto-rotation
await page.locator('#btn-spin-small').click(); // turn off for a clean drag check
const dragBefore = await page.evaluate(() => window.__AQUA__.getCamera());
await page.mouse.move(1000, 470);
await page.mouse.down();
await page.mouse.move(1120, 455, { steps: 12 });
await page.mouse.up();
await pause(500);
const dragAfter = await page.evaluate(() => ({ cam: window.__AQUA__.getCamera(), state: { ...window.__AQUA__.state } }));
const dragDelta = Math.hypot(dragAfter.cam.position[0] - dragBefore.position[0], dragAfter.cam.position[2] - dragBefore.position[2]);
check('pointer drag orbits the model', dragDelta > 0.35, `delta xz ${dragDelta.toFixed(3)} m`);
check('drag clears active preset', dragAfter.state.activePreset === null);
check('no JavaScript errors on desktop', errors.length === 0, errors.join(' | '));

// wheel zoom should change radius
const beforeZoom = await page.evaluate(() => {
  const c = window.__AQUA__.getCamera();
  return Math.hypot(c.position[0] - c.target[0], c.position[1] - c.target[1], c.position[2] - c.target[2]);
});
await page.mouse.move(930, 470);
await page.mouse.wheel(0, -320);
await pause(900);
const afterZoom = await page.evaluate(() => {
  const c = window.__AQUA__.getCamera();
  return Math.hypot(c.position[0] - c.target[0], c.position[1] - c.target[1], c.position[2] - c.target[2]);
});
check('mouse wheel zooms the orbit radius', afterZoom < beforeZoom - 0.15, `${beforeZoom.toFixed(2)} → ${afterZoom.toFixed(2)} m`);
await ctx.close();

// ------------------------------------------------------------------ mobile layout and touch-sized controls
const mctx = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const m = await mctx.newPage();
m.setDefaultTimeout(120000);
const mErrors = [];
m.on('pageerror', (e) => mErrors.push(e.message));
m.on('console', (msg) => { if (msg.type() === 'error') mErrors.push(msg.text()); });
await m.goto(url + '?freeze=1', { waitUntil: 'domcontentloaded' });
await m.waitForFunction(() => document.documentElement.dataset.aquaReady === '1', null, { timeout: 90000 });
await pause(1500);
const mobileInfo = await m.evaluate(() => {
  const rect = (s) => { const r = document.querySelector(s).getBoundingClientRect(); return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height }; };
  return {
    innerWidth, scrollWidth: document.documentElement.scrollWidth, scrollHeight: document.documentElement.scrollHeight,
    stage: rect('#stage'), ui: rect('.viewer-ui'), cta: rect('#btn-doors'), hint: rect('.hint'), title: rect('h1'), lead: rect('.lead'), actions: rect('.hero__actions'), stats: rect('.stats'),
    hotspotsDisplay: getComputedStyle(document.querySelector('.hotspot')).display,
    ready: document.documentElement.dataset.aquaReady,
  };
});
fs.writeFileSync(path.join(out, 'mobile-layout.json'), JSON.stringify(mobileInfo, null, 2));
check('mobile has no horizontal overflow', mobileInfo.scrollWidth === mobileInfo.innerWidth, `${mobileInfo.scrollWidth}px / ${mobileInfo.innerWidth}px`);
check('mobile controls fit inside viewport', mobileInfo.ui.left >= 0 && mobileInfo.ui.right <= 390.5 && mobileInfo.ui.bottom <= mobileInfo.stage.bottom, `UI ${mobileInfo.ui.left.toFixed(0)}–${mobileInfo.ui.right.toFixed(0)}px of 390`);
check('mobile door CTA fits inside the stage', mobileInfo.cta.left >= 0 && mobileInfo.cta.right <= 390.5 && mobileInfo.cta.top >= mobileInfo.stage.top - 0.5 && mobileInfo.cta.bottom <= mobileInfo.stage.bottom, `CTA ${mobileInfo.cta.left.toFixed(0)}–${mobileInfo.cta.right.toFixed(0)}px, top ${mobileInfo.cta.top.toFixed(0)}`);
check('mobile tooltips are suppressed', mobileInfo.hotspotsDisplay === 'none');
check('no JavaScript errors on mobile', mErrors.length === 0, mErrors.join(' | '));
await m.screenshot({ path: path.join(out, 'final-mobile-full.png'), fullPage: true });
await m.locator('#stage').scrollIntoViewIfNeeded();
await pause(500);
await m.screenshot({ path: path.join(out, 'final-mobile-stage.png') });
await m.locator('.segmented button[data-view="front"]').tap();
await m.waitForFunction(() => window.__AQUA__.state.tween === null, null, { timeout: 15000 });
await pause(400);
const mobilePreset = await m.evaluate(() => ({ active: window.__AQUA__.state.activePreset, tween: window.__AQUA__.state.tween }));
check('mobile tap changes the view', mobilePreset.active === 'front' && mobilePreset.tween === null);
await m.screenshot({ path: path.join(out, 'final-mobile-front.png') });
await m.locator('.segmented button[data-view="hero"]').tap();
await m.waitForFunction(() => window.__AQUA__.state.tween === null, null, { timeout: 20000 });
await pause(400);
await m.locator('#btn-doors').tap();
await m.waitForFunction(() => window.__AQUA__.getDoors().every((d) => d.target === 1 && d.progress >= 0.999), null, { timeout: 150000 });
await pause(900);
const mobileOpen = await m.evaluate(() => ({ state: { ...window.__AQUA__.state }, doors: window.__AQUA__.getDoors(), pressed: document.querySelector('#btn-doors').getAttribute('aria-pressed'), label: document.querySelector('#btn-doors-label').textContent, scrollWidth: document.documentElement.scrollWidth, innerWidth }));
check('mobile tap opens every cabin and unfolds every steel ladder without overflow', mobileOpen.state.doorsOpen === 8 && mobileOpen.doors.every((d) => d.progress === 1 && d.stepsVisible && d.ladderFoldDeg < 0.05) && mobileOpen.pressed === 'true' && mobileOpen.label === 'Закрыть двери' && mobileOpen.scrollWidth === mobileOpen.innerWidth, `${mobileOpen.label}, ${mobileOpen.scrollWidth}px / ${mobileOpen.innerWidth}px`);
await m.screenshot({ path: path.join(out, 'final-mobile-open.png'), timeout: 120000 });
await mctx.close();

await browser.close();
fs.writeFileSync(path.join(out, 'interaction-results.json'), JSON.stringify(results, null, 2));
console.log(`\n${failed === 0 ? 'ALL CHECKS PASSED' : failed + ' CHECK(S) FAILED'}`);
process.exit(failed ? 1 : 0);
