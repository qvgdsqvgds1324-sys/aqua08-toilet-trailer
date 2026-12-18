import { defineConfig } from 'vite';

// Relative base so the built folder can live at any URL (or inside an iframe).
export default defineConfig({
  base: './',
  build: {
    target: 'es2020',
    outDir: 'dist',
    assetsDir: 'assets',
    sourcemap: false,
    // Three.js + OrbitControls + GLTF/Meshopt loaders are intentionally one cacheable app chunk.
    chunkSizeWarningLimit: 800,
  },
});
