import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import './style.css';

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => Array.from(document.querySelectorAll(selector));

const stage = $('#stage');
const canvas = $('#model-canvas');
const loader = $('#loader');
const loaderText = $('#loader-text');
const progress = $('#loader-progress');
const fallback = $('#webgl-fallback');
const spinButtons = [$('#btn-spin'), $('#btn-spin-small')];
const spinLabel = $('#btn-spin-label');
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const params = new URLSearchParams(window.location.search);
const initialAuto = !reduceMotion && params.get('spin') !== '0';
const freezeSpin = params.get('freeze') === '1';
if (params.get('poster') === '1') document.documentElement.classList.add('poster-mode');

const MODEL_URL = `${import.meta.env.BASE_URL}models/aqua08.glb`;
const Z_AXIS = new THREE.Vector3(0, 0, 1);
const Y_AXIS = new THREE.Vector3(0, 1, 0);
const MARGIN_X = 0.925;
const MARGIN_Y = 0.82;
const HOME_MARGIN_X = 0.925;
// Time-based orbit speed, radians per second (~47 seconds per revolution). Using a time-based
// rotation keeps the showcase equally calm on 60 Hz, 120 Hz and low-frame-rate machines.
const AUTO_ORBIT_SPEED = 0.135;

// Camera presets share one target. Only the view vector changes.
const PRESETS = {
  hero: { dir: new THREE.Vector3(0.405, 0.405, 0.821).normalize() },
  front: { dir: new THREE.Vector3(0.77, 0.18, 0.612).normalize() },
  rear: { dir: new THREE.Vector3(-0.69, 0.265, 0.672).normalize() },
  roof: { dir: new THREE.Vector3(0.24, 0.82, 0.52).normalize() },
};
const PRESET_MARGINS = {
  hero: [0.925, 0.83],
  front: [0.91, 0.84],
  rear: [0.925, 0.82],
  roof: [0.91, 0.84],
};

// Three.js is Y-up; the Blender/GLB exporter maps Blender (x, y, z) to (x, z, -y).
const HOTSPOTS = {
  cabins: {
    position: new THREE.Vector3(1.5075, 2.192, 0.09),
    normal: new THREE.Vector3(0, 0, 1),
  },
  wheels: {
    position: new THREE.Vector3(2.335, 0.34, -0.062),
    normal: new THREE.Vector3(0, 0, 1),
  },
  badge: {
    // top-right corner of the enamel plaque, clear of the lettering
    position: new THREE.Vector3(4.043, 2.503, -1.515),
    normal: new THREE.Vector3(1, 0, 0),
  },
  solar: {
    // front-left PV module near the camera side of the roof (Blender x 2890, y 500 → three z −500)
    position: new THREE.Vector3(2.890, 3.036, -0.665),
    normal: new THREE.Vector3(0, 1, 0),
  },
  fairing: {
    // crest of the petrol-enamel aerodynamic overlay on the A-frame, camera side of the spine
    position: new THREE.Vector3(4.300, 0.762, -0.885),
    normal: new THREE.Vector3(0, 0.9, 0.42).normalize(),
  },
};

const state = {
  ready: false,
  auto: initialAuto,
  dragging: false,
  tween: null,
  activePreset: 'hero',
};

let renderer;
let scene;
let camera;
let controls;
let model;
let envRenderTarget;
let pmrem;
let fitCamera;
let center = new THREE.Vector3();
let size = new THREE.Vector3();
let corners = [];
let homeDistance = 9;
let resumeAt = 0;
let lastFrameTime = 0;
let resizeRaf = 0;
let hotspotElements = {};
const tmpVec = new THREE.Vector3();
const tmpVec2 = new THREE.Vector3();

function showFallback(message) {
  if (message) console.warn('AQUA 08: ' + message);
  document.body.classList.add('is-loaded');
  document.body.classList.add('no-webgl');
  loader.setAttribute('aria-hidden', 'true');
  fallback.hidden = false;
}

function initRenderer() {
  renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: true,
    powerPreference: 'high-performance',
  });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.toneMappingExposure = 0.96;
  // A painted ambient-occlusion pool under the model gives a clean studio look from every angle.
  // (A large directional roof shadow would read as a distracting grey slab when orbiting to the rear.)
  renderer.shadowMap.enabled = false;
  renderer.setClearColor(0x000000, 0);

  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(31.5, 1, 0.1, 80);
  fitCamera = new THREE.PerspectiveCamera(31.5, 1, 0.1, 80);

  pmrem = new THREE.PMREMGenerator(renderer);
  envRenderTarget = pmrem.fromScene(new RoomEnvironment(), 0.035);
  scene.environment = envRenderTarget.texture;
  scene.environmentIntensity = 0.46;
}

function addStudioLights() {
  // Warm key from the camera side, cool fill from the left, and a champagne rim from behind.
  const key = new THREE.DirectionalLight(0xffefd8, 1.28);
  key.position.copy(center).add(new THREE.Vector3(2.9, 8.4, 4.1));
  key.target.position.copy(center);
  scene.add(key, key.target);

  const fill = new THREE.DirectionalLight(0xa8dce0, 0.3);
  fill.position.copy(center).add(new THREE.Vector3(-4.2, 2.3, 3.5));
  fill.target.position.copy(center);
  scene.add(fill, fill.target);

  const rim = new THREE.DirectionalLight(0xffd79a, 0.68);
  rim.position.copy(center).add(new THREE.Vector3(-3.0, 4.2, -4.8));
  rim.target.position.copy(center);
  scene.add(rim, rim.target);

  // Gentle sky/ground bounce keeps the underside alive without flattening the contrast.
  const bounce = new THREE.HemisphereLight(0xfff8eb, 0x4e6c67, 0.08);
  bounce.position.set(center.x, 4, center.z);
  scene.add(bounce);
}

function makeContactShadowTexture() {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 256;
  const ctx = c.getContext('2d');
  const gradient = ctx.createRadialGradient(256, 128, 4, 256, 128, 250);
  gradient.addColorStop(0, 'rgba(17, 41, 37, 0.50)');
  gradient.addColorStop(0.25, 'rgba(17, 41, 37, 0.36)');
  gradient.addColorStop(0.55, 'rgba(17, 41, 37, 0.14)');
  gradient.addColorStop(0.83, 'rgba(17, 41, 37, 0.035)');
  gradient.addColorStop(1, 'rgba(17, 41, 37, 0)');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, 512, 256);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.NoColorSpace;
  tex.minFilter = THREE.LinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;
  return tex;
}

function addGround() {
  const groundY = 0;
  const blob = new THREE.Mesh(
    new THREE.PlaneGeometry(size.x * 1.16, Math.max(size.z * 1.8, 3.6)),
    new THREE.MeshBasicMaterial({
      map: makeContactShadowTexture(),
      transparent: true,
      opacity: 0.74,
      depthWrite: false,
      toneMapped: false,
    })
  );
  blob.rotation.x = -Math.PI / 2;
  blob.position.set(center.x, groundY + 0.002, center.z + 0.1);
  blob.renderOrder = 1;
  scene.add(blob);
}

function setupControls() {
  controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.dampingFactor = 0.065;
  controls.enablePan = false;
  controls.rotateSpeed = 0.56;
  controls.zoomSpeed = 0.72;
  controls.minPolarAngle = 0.16;
  controls.maxPolarAngle = Math.PI / 2 - 0.022;
  controls.target.copy(center);
  controls.autoRotate = false;
  controls.enabled = false;

  controls.addEventListener('start', () => {
    state.dragging = true;
    clearActivePreset();
  });
  controls.addEventListener('end', () => {
    state.dragging = false;
    resumeAt = performance.now() + 1900;
  });
}

function fitDistance(dir, aspect, marginX = MARGIN_X, marginY = MARGIN_Y) {
  fitCamera.fov = camera.fov;
  fitCamera.aspect = aspect;
  fitCamera.near = camera.near;
  fitCamera.far = camera.far;
  fitCamera.updateProjectionMatrix();
  let lo = 1.4;
  let hi = 40;
  for (let i = 0; i < 34; i += 1) {
    const mid = (lo + hi) / 2;
    fitCamera.position.copy(center).addScaledVector(dir, mid);
    fitCamera.up.set(0, 1, 0);
    fitCamera.lookAt(center);
    fitCamera.updateMatrixWorld(true);
    let fits = true;
    for (const corner of corners) {
      tmpVec.copy(corner).project(fitCamera);
      if (Math.abs(tmpVec.x) > marginX || Math.abs(tmpVec.y) > marginY) {
        fits = false;
        break;
      }
    }
    if (fits) hi = mid;
    else lo = mid;
  }
  return hi;
}

function updateSpinUI() {
  for (const button of spinButtons) {
    if (button) button.setAttribute('aria-pressed', String(state.auto));
  }
  if (spinLabel) spinLabel.textContent = state.auto ? 'Автообзор включён' : 'Включить автообзор';
}

function updatePresetUI() {
  $$('.segmented button').forEach((button) => {
    button.classList.toggle('is-active', button.dataset.view === state.activePreset);
  });
}

function clearActivePreset() {
  state.activePreset = null;
  updatePresetUI();
}

function applyPresetImmediately(name) {
  const preset = PRESETS[name];
  const [mx, my] = PRESET_MARGINS[name];
  const dir = preset.dir.clone();
  homeDistance = fitDistance(dir, camera.aspect, mx, my);
  camera.position.copy(center).addScaledVector(dir, homeDistance);
  controls.target.copy(center);
  camera.up.set(0, 1, 0);
  camera.lookAt(center);
  controls.minDistance = homeDistance * 0.48;
  controls.maxDistance = homeDistance * 1.38;
  controls.update();
  state.activePreset = name;
  updatePresetUI();
}

function setAutoSpin(enabled) {
  if (!state.ready) return;
  if (enabled && state.tween) {
    state.tween = null;
    controls.enabled = true;
  }
  state.auto = Boolean(enabled);
  state.dragging = false;
  resumeAt = performance.now() + 250;
  controls.autoRotate = false;
  if (state.auto) {
    clearActivePreset();
  }
  updateSpinUI();
}

function setPreset(name) {
  if (!state.ready || !PRESETS[name]) return;
  if (state.auto) {
    state.auto = false;
    updateSpinUI();
  }
  controls.autoRotate = false;
  state.activePreset = name;
  updatePresetUI();

  const preset = PRESETS[name];
  const [mx, my] = PRESET_MARGINS[name];
  const endDir = preset.dir.clone().normalize();
  const endDistance = fitDistance(endDir, camera.aspect, mx, my);
  const startVec = camera.position.clone().sub(center);
  const startSpherical = new THREE.Spherical().setFromVector3(startVec);
  const endSpherical = new THREE.Spherical().setFromVector3(endDir.clone().multiplyScalar(endDistance));
  let dTheta = endSpherical.theta - startSpherical.theta;
  dTheta = Math.atan2(Math.sin(dTheta), Math.cos(dTheta));
  const dPhi = endSpherical.phi - startSpherical.phi;
  const dRadius = endSpherical.radius - startSpherical.radius;

  controls.enabled = false;
  state.tween = {
    started: performance.now(),
    duration: reduceMotion ? 1 : 1250,
    startSpherical,
    dTheta,
    dPhi,
    dRadius,
    endDistance,
  };
}

function updateTween(now) {
  if (!state.tween) return false;
  const t = Math.min(1, Math.max(0, (now - state.tween.started) / state.tween.duration));
  const eased = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  const s = state.tween.startSpherical.clone();
  s.theta += state.tween.dTheta * eased;
  s.phi += state.tween.dPhi * eased;
  s.radius += state.tween.dRadius * eased;
  s.makeSafe();
  tmpVec.setFromSpherical(s);
  camera.position.copy(center).add(tmpVec);
  camera.lookAt(center);
  if (t >= 1) {
    homeDistance = state.tween.endDistance;
    state.tween = null;
    controls.enabled = true;
    controls.target.copy(center);
    controls.minDistance = homeDistance * 0.48;
    controls.maxDistance = homeDistance * 1.38;
    controls.update();
  }
  return true;
}

function resizeViewer(initial = false) {
  if (!renderer) return;
  const w = Math.max(1, stage.clientWidth);
  const h = Math.max(1, stage.clientHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();

  if (!state.ready) return;
  if (initial) {
    applyPresetImmediately('hero');
    return;
  }
  const dir = camera.position.clone().sub(center).normalize();
  const oldHome = homeDistance;
  const fresh = fitDistance(dir, camera.aspect, HOME_MARGIN_X, MARGIN_Y);
  const currentRadius = camera.position.distanceTo(center);
  camera.position.copy(center).addScaledVector(dir, currentRadius * (fresh / oldHome));
  homeDistance = fresh;
  controls.minDistance = homeDistance * 0.48;
  controls.maxDistance = homeDistance * 1.38;
  controls.update();
}

function updateHotspots() {
  if (!state.ready) {
    for (const el of Object.values(hotspotElements)) el.classList.remove('is-visible');
    return;
  }
  const w = stage.clientWidth;
  const h = stage.clientHeight;
  for (const [key, el] of Object.entries(hotspotElements)) {
    const def = HOTSPOTS[key];
    tmpVec.copy(def.position);
    tmpVec2.copy(camera.position).sub(tmpVec);
    const facing = tmpVec2.dot(def.normal) > 0.12;
    tmpVec.project(camera);
    const onScreen =
      facing &&
      tmpVec.z > -1 &&
      tmpVec.z < 1 &&
      Math.abs(tmpVec.x) < 0.93 &&
      Math.abs(tmpVec.y) < 0.86 &&
      !state.tween;
    el.classList.toggle('is-visible', onScreen);
    if (onScreen) {
      const x = (tmpVec.x * 0.5 + 0.5) * w;
      const y = (-tmpVec.y * 0.5 + 0.5) * h;
      el.style.transform = `translate3d(${(x - 13).toFixed(1)}px, ${(y - 13).toFixed(1)}px, 0)`;
    }
  }
}

function onModelLoaded(gltf) {
  model = gltf.scene;
  model.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model);
  box.getCenter(center);
  box.getSize(size);
  corners = [];
  for (const x of [box.min.x, box.max.x]) {
    for (const y of [box.min.y, box.max.y]) {
      for (const z of [box.min.z, box.max.z]) corners.push(new THREE.Vector3(x, y, z));
    }
  }

  model.traverse((object) => {
    if (!object.isMesh) return;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    for (const material of materials) {
      if (!material) continue;
      if ('envMapIntensity' in material) material.envMapIntensity = 1.04;
    }
  });

  scene.add(model);
  addStudioLights();
  addGround();
  setupControls();
  state.ready = true;
  updateSpinUI();
  resizeViewer(true);
  controls.enabled = true;
  controls.autoRotate = false;

  for (const button of $$('.hotspot')) {
    const key = button.dataset.spot;
    if (HOTSPOTS[key]) hotspotElements[key] = button;
    button.addEventListener('click', () => {
      if (button.dataset.view) setPreset(button.dataset.view);
    });
  }

  $$('.segmented button').forEach((button) => {
    button.addEventListener('click', () => setPreset(button.dataset.view));
  });
  for (const button of spinButtons) {
    if (button) button.addEventListener('click', () => setAutoSpin(!state.auto));
  }
  $('#btn-reset')?.addEventListener('click', () => {
    setPreset('hero');
  });

  progress.style.width = '100%';
  loaderText.textContent = 'Готово';
  // Wait one rendered frame with the environment and shadows before lifting the veil.
  requestAnimationFrame(() => {
    updateHotspots();
    renderer.render(scene, camera);
    requestAnimationFrame(() => {
      document.body.classList.add('is-loaded');
      document.documentElement.dataset.aquaReady = '1';
      loader.setAttribute('aria-hidden', 'true');
    });
  });

  window.__AQUA__ = {
    state,
    center: center.clone(),
    size: size.clone(),
    box,
    setPreset,
    setAutoSpin,
    getCamera: () => ({ position: camera.position.toArray(), target: controls.target.toArray(), fov: camera.fov }),
    getHomeDistance: () => homeDistance,
  };
}

function start() {
  try {
    initRenderer();
  } catch (error) {
    showFallback(error.message);
    return;
  }
  resizeViewer(false);
  updateSpinUI();

  const gltfLoader = new GLTFLoader();
  gltfLoader.setMeshoptDecoder(MeshoptDecoder);
  gltfLoader.load(
    MODEL_URL,
    onModelLoaded,
    (event) => {
      if (!event.total) return;
      const pct = Math.max(8, Math.min(95, Math.round((event.loaded / event.total) * 100)));
      progress.style.width = `${pct}%`;
      if (pct > 45) loaderText.textContent = 'Настраиваем свет';
    },
    (error) => {
      console.error(' Не удалось загрузить GLB-модель AQUA 08:', error);
      showFallback('model-load-error');
    }
  );

  const ro = new ResizeObserver(() => {
    window.cancelAnimationFrame(resizeRaf);
    resizeRaf = window.requestAnimationFrame(() => resizeViewer(false));
  });
  ro.observe(stage);
  window.addEventListener('resize', () => resizeViewer(false), { passive: true });

  renderer.setAnimationLoop((now) => {
    const dt = lastFrameTime ? Math.min(0.25, Math.max(0, (now - lastFrameTime) / 1000)) : 0;
    lastFrameTime = now;
    if (state.ready && state.auto && !freezeSpin && !state.dragging && !state.tween && controls.enabled && now >= resumeAt) {
      // Rotate the camera about world Y around the model centre. This is independent of frame rate.
      tmpVec.copy(camera.position).sub(controls.target).applyAxisAngle(Y_AXIS, AUTO_ORBIT_SPEED * dt);
      camera.position.copy(controls.target).add(tmpVec);
      camera.lookAt(controls.target);
    }
    if (state.tween) {
      updateTween(now);
    } else if (controls) {
      controls.update();
    }
    renderer.render(scene, camera);
    updateHotspots();
  });
}

start();
