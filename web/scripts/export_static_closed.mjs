// Derives a static, closed-state GLB for generic viewers / <model-viewer>.
// The live site uses the rigged public/models/aqua08.glb: its frontend hides RIG_steps_* and
// animates the RIG_door_* / RIG_steps_* pivots. Generic glTF viewers ignore our JS, so this
// companion file removes the pull-out stairs (which are parked inside the deck on load) and
// lets gltf-transform bake the closed door hierarchy flat.
//
// Usage (from web/): node scripts/export_static_closed.mjs [inputRaw] [outputRaw]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, '..', '..');
const input = process.argv[2] || path.join(root, 'assets', 'aqua08_raw.glb');
const output = process.argv[3] || path.join(root, '_review', 'aqua08_static_raw.glb');
fs.mkdirSync(path.dirname(output), { recursive: true });

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const document = await io.read(input);
const gltfRoot = document.getRoot();
const stairs = gltfRoot.listNodes().filter((node) => node.getName().startsWith('RIG_steps_'));
const disposed = new Set();
function disposeTree(node) {
  if (disposed.has(node)) return;
  disposed.add(node);
  for (const child of [...node.listChildren()]) disposeTree(child);
  node.dispose();
}
stairs.forEach(disposeTree);
await io.write(output, document);
const meshes = gltfRoot.listMeshes().length;
const nodes = gltfRoot.listNodes().length;
console.log(`static closed master: removed ${stairs.length} stair rigs, ${meshes} meshes, ${nodes} nodes → ${output}`);
