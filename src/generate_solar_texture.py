"""Procedural 10 × 6 half-cell photovoltaic laminate texture for the AQUA 08 website model.

Keeps the web GLB texture-light: one 1024 × 540 PNG instead of hundreds of cell meshes.
Run with the bundled runtime venv:  .venv\\Scripts\\python.exe src\\generate_solar_texture.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'solar_cells.png'
PREVIEW = ROOT / '_review' / 'solar_texture_preview.png'

W, H = 1024, 540
COLS, ROWS = 10, 6
MARGIN_X, MARGIN_Y = 7, 6
GAP_X, GAP_Y = 4, 4

# Deep blue backsheet with a slight cool gradient.
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u = xx / (W - 1)
v = yy / (H - 1)
bg = np.zeros((H, W, 3), dtype=np.float32)
bg[..., 0] = 22 + 10 * (1 - v) + 4 * u
bg[..., 1] = 40 + 14 * (1 - v) + 5 * u
bg[..., 2] = 58 + 22 * (1 - v) + 8 * u
canvas = Image.fromarray(np.uint8(np.clip(bg, 0, 255)), 'RGB').convert('RGBA')

usable_w = W - 2 * MARGIN_X - GAP_X * (COLS - 1)
usable_h = H - 2 * MARGIN_Y - GAP_Y * (ROWS - 1)
cell_w = usable_w / COLS
cell_h = usable_h / ROWS

for r in range(ROWS):
    for c in range(COLS):
        x0 = MARGIN_X + c * (cell_w + GAP_X)
        y0 = MARGIN_Y + r * (cell_h + GAP_Y)
        x1 = x0 + cell_w
        y1 = y0 + cell_h
        # supersample each cell at 3× so rounded corners and hairline fingers stay clean
        ss = 3
        cw, ch = int(round(cell_w * ss)), int(round(cell_h * ss))
        yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        nx = xx / (cw - 1)
        ny = yy / (ch - 1)
        seed = ((r * 131 + c * 71 + 17) % 23) / 22.0
        # Deep indigo-to-midnight gradient, different in every wafer for a natural look.
        top = np.array([12.5, 37.0, 65.0], dtype=np.float32) * (0.86 + 0.22 * seed)
        bottom = np.array([3.0, 10.0, 24.0], dtype=np.float32) * (0.9 + 0.15 * (1 - seed))
        curve = np.power(ny, 0.72)[..., None]
        rgb = top[None, None, :] * (1 - curve) + bottom[None, None, :] * curve
        # Soft diagonal silicon sheen (each cell catches light a little differently).
        sheen_x = 0.46 + 0.16 * (seed - 0.5)
        sheen = np.exp(-(((nx * 0.82 + ny * 0.35) - sheen_x) / 0.22) ** 2)
        rgb += sheen[..., None] * np.array([8.0, 21.0, 34.0], dtype=np.float32) * (0.7 + 0.4 * seed)
        # Very subtle darker diamond centre typical of monocrystalline Czochralski cells.
        diamond = np.exp(-((np.abs(nx - 0.5) + np.abs(ny - 0.5)) / 0.43) ** 2)
        rgb += (1 - diamond)[..., None] * np.array([1.5, 3.5, 6.0], dtype=np.float32)
        cell = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)), 'RGB').convert('RGBA')
        # Rounded pseudo-square wafer with small chamfered corners.
        mask = Image.new('L', (cw, ch), 0)
        md = ImageDraw.Draw(mask)
        corner = max(5, int(cell_w * 0.09 * ss))
        md.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=corner, fill=255)
        cell.putalpha(mask)
        # Fine metallisation: horizontal collector fingers + two vertical busbars.
        metal = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(metal)
        # fingers, faint silver-blue
        spacing = max(5, int(round(ch / 13)))
        for fy in range(spacing, ch - 2, spacing):
            d.line((1, fy, cw - 2, fy), fill=(162, 199, 226, 29), width=1)
        for bx in (0.34, 0.66):
            xb = int(cw * bx)
            d.line((xb, 2, xb, ch - 3), fill=(196, 222, 242, 118), width=max(1, ss // 2))
            d.line((xb + 1, 2, xb + 1, ch - 3), fill=(36, 68, 96, 100), width=max(1, ss // 2))
        metal.putalpha(Image.composite(metal.getchannel('A'), Image.new('L', (cw, ch), 0), mask))
        cell = Image.alpha_composite(cell, metal)
        cell = cell.resize((int(round(cell_w)), int(round(cell_h))), Image.Resampling.LANCZOS)
        canvas.alpha_composite(cell, (int(round(x0)), int(round(y0))))

# Thin bright wafer-edge lines (tiny white diamonds at intersections).
arr = np.asarray(canvas.convert('RGB')).astype(np.float32)
# diagonal glass reflection — a restrained cool sheen, baked very lightly
s = u * 0.72 + (1 - v) * 0.52
band = np.exp(-((s - 0.76) / 0.115) ** 2) * 0.15 + np.exp(-((s - 0.50) / 0.055) ** 2) * 0.045
arr = arr * (1 - band[..., None]) + np.array([140, 182, 216], dtype=np.float32) * band[..., None]
# slight vignette at borders so the plane reads as a real laminate inside its aluminium frame
vx = np.minimum(u, 1 - u) * W
vy = np.minimum(v, 1 - v) * H
edge = np.clip(np.minimum(vx, vy) / 11.0, 0, 1)
arr *= (0.80 + 0.20 * edge)[..., None]
out = Image.fromarray(np.uint8(np.clip(arr, 0, 255)), 'RGB')

# Fine dark perimeter bead line and a hairline highlight along two edges.
draw = ImageDraw.Draw(out, 'RGBA')
draw.rounded_rectangle((1, 1, W - 2, H - 2), radius=5, outline=(135, 164, 187, 115), width=1)
draw.line((6, 2, W - 7, 2), fill=(190, 217, 235, 95), width=1)
draw.line((2, 6, 2, H - 7), fill=(190, 217, 235, 55), width=1)

OUT.parent.mkdir(parents=True, exist_ok=True)
out.save(OUT, format='PNG', optimize=True)
if PREVIEW.parent.exists():
    out.save(PREVIEW)
print('wrote', OUT, OUT.stat().st_size, 'bytes', out.size)
