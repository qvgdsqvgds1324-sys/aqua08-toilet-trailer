"""Generate the four-sheet Russian technical proposal for toilet trailer TP-4208."""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import trailer_params as P
from drawing_kit import *

STEEL_DARK = HexColor('#263840')
LIGHT_WARM = HexColor('#FFE7A3')


# ====================================================================== common plan graphics

def _fixtures_plan(d: Drawing, px, py, s: float, row: int, bay: int):
    """Top view of one compact cubicle. px/py convert world millimetres to page millimetres."""
    cx = P.BAY_CENTERS[bay]
    yb = P.back_y(row)
    dr = P.dir_from_back(row)

    def X(x):
        return px(cx + x)

    def Y(t):
        return py(yb + dr * t)

    # toilet: outer pan/seat, inner bowl, low-level cistern with push button
    d.ellipse(X(0), Y(370), 180 * s, 230 * s, fill=CERAMIC, stroke=INK_SOFT, width=0.29)
    d.ellipse(X(0), Y(382), 133 * s, 172 * s, fill=TEAL_MIST, stroke=WALL_LIGHT, width=0.22)
    d.ellipse(X(0), Y(418), 90 * s, 110 * s, fill=HexColor('#D7EBE6'), stroke=None, width=0)
    # cistern and flush button
    cy0, cy1 = sorted((Y(0), Y(155)))
    d.rect(X(-180), cy0, 360 * s, cy1 - cy0, fill=CERAMIC, stroke=INK_SOFT, width=0.3, radius=1.2)
    d.circle(X(0), Y(76), 1.65, fill=TEAL, stroke=None, width=0)
    d.circle(X(0), Y(76), 0.65, fill=TEAL_PALE, stroke=None, width=0)

    # hand-rinse basin at the right-hand end of the back wall
    bx = cx + P.BASIN_U - P.CLEAR_W / 2
    bx0, bx1 = px(bx - P.BASIN_W / 2), px(bx + P.BASIN_W / 2)
    by_a, by_b = sorted((py(yb + dr * 8), py(yb + dr * (8 + P.BASIN_D))))
    d.rect(bx0, by_a, bx1 - bx0, by_b - by_a, fill=CERAMIC, stroke=INK_SOFT, width=0.3, radius=1.25)
    d.ellipse(px(bx), py(yb + dr * 112), 80 * s, 68 * s, fill=TEAL_MIST, stroke=WALL_LIGHT, width=0.21)
    # tap: small tap body + spout
    d.circle(px(bx), py(yb + dr * 42), 1.0, fill=STEEL, stroke=None, width=0)
    d.line(px(bx), py(yb + dr * 52), px(bx), py(yb + dr * 86), color=STEEL, width=0.4, cap=1)

    # floor drain
    fx, fy = px(cx - 260), py(yb + dr * 690)
    d.circle(fx, fy, 38 * s, fill=HexColor('#DCE9E5'), stroke=STEEL, width=0.22)
    for a in (0, 90, 45, 135):
        ar = math.radians(a)
        rr = 26 * s
        d.line(fx - math.cos(ar) * rr, fy - math.sin(ar) * rr, fx + math.cos(ar) * rr, fy + math.sin(ar) * rr,
               color=STEEL, width=0.18)

    # number tag, kept in the clear floor zone near the door
    n = P.cabin_number(row, bay)
    tag_x, tag_y = px(cx), py(yb + dr * 800)
    d.circle(tag_x, tag_y, 5.8, fill=TEAL_PALE, stroke=TEAL, width=0.32)
    d.text(tag_x, tag_y - 1.25, f'{n:02d}', font='gostb', size=3.55, color=TEAL_DARK, anchor='middle')


def draw_overview_plan(d: Drawing, ox: float, oy: float, s: float, *, badge_notes=False):
    """Roof-off general arrangement plan, 1:20 at s=0.05."""
    def px(x):
        return ox + x * s

    def py(y):
        return oy + y * s

    # finished-floor fields, one per cabin, subtly alternating between rows
    for row, bay, n in P.iter_cabins():
        x0 = P.BAY_STARTS[bay]
        y0 = P.INT_Y0 if row == 0 else P.CENTRAL_Y1
        d.rect(px(x0), py(y0), P.CLEAR_W * s, P.CLEAR_D * s,
               fill=FLOOR_FILL if (bay + row) % 2 == 0 else FLOOR_ALT, stroke=None, width=0)

    # partitions (cut at +1.500 m, roof removed)
    for xp in P.PART_XS:
        d.rect(px(xp), py(P.INT_Y0), P.PART_T * s, P.INT_W * s, fill=HexColor('#395560'), stroke=None, width=0)
    d.rect(px(P.INT_X0), py(P.CENTRAL_Y0), P.INT_L * s, P.PART_T * s, fill=HexColor('#395560'), stroke=None, width=0)

    # extents of door openings; wall segments between them
    for y0 in (0.0, P.BODY_W - P.EXT_WALL_T):
        cursor = 0.0
        for l, r in zip(P.DOOR_X0, P.DOOR_X1):
            if l > cursor:
                d.rect(px(cursor), py(y0), (l - cursor) * s, P.EXT_WALL_T * s, fill=WALL, stroke=None, width=0)
            cursor = r
        if cursor < P.BODY_L:
            d.rect(px(cursor), py(y0), (P.BODY_L - cursor) * s, P.EXT_WALL_T * s, fill=WALL, stroke=None, width=0)
    d.rect(px(0), py(P.EXT_WALL_T), P.EXT_WALL_T * s, (P.BODY_W - 2 * P.EXT_WALL_T) * s,
           fill=WALL, stroke=None, width=0)
    d.rect(px(P.BODY_L - P.EXT_WALL_T), py(P.EXT_WALL_T), P.EXT_WALL_T * s,
           (P.BODY_W - 2 * P.EXT_WALL_T) * s, fill=WALL, stroke=None, width=0)

    # crisp perimeter and jambs
    d.rect(px(0), py(0), P.BODY_L * s, P.BODY_W * s, fill=None, stroke=INK, width=0.55)
    d.rect(px(P.EXT_WALL_T), py(P.EXT_WALL_T), P.INT_L * s, P.INT_W * s, fill=None, stroke=INK, width=0.35)
    for l, r in zip(P.DOOR_X0, P.DOOR_X1):
        for yy in (0.0, P.BODY_W - P.EXT_WALL_T):
            for xx in (l, r):
                d.line(px(xx), py(yy), px(xx), py(yy + P.EXT_WALL_T), color=TEAL_PALE, width=0.3)

    # door leaves and swing arcs; A row opens downward on the sheet, B row upward
    for bay in range(P.BAYS):
        l = P.DOOR_X0[bay]
        # A: y = 0 exterior face
        hx, hy = px(l), py(0)
        d.arc(hx, hy, P.DOOR_W * s, 0, -90, color=TEAL, width=0.22, dash=(1.6, 1.05))
        d.rect(hx, hy - P.DOOR_W * s, P.LEAF_T * s, P.DOOR_W * s, fill=DOOR_FILL, stroke=TEAL_DARK,
               width=0.3, radius=0.55)
        # B: y = 2000 exterior face
        hy2 = py(P.BODY_W)
        d.arc(hx, hy2, P.DOOR_W * s, 0, 90, color=TEAL, width=0.22, dash=(1.6, 1.05))
        d.rect(hx, hy2, P.LEAF_T * s, P.DOOR_W * s, fill=DOOR_FILL, stroke=TEAL_DARK,
               width=0.3, radius=0.55)
        for yy in (-85, -325, -580):
            d.circle(hx + P.LEAF_T * s / 2, hy + yy * s, 0.55, fill=TEAL_DARK, stroke=None, width=0)
            d.circle(hx + P.LEAF_T * s / 2, hy2 - yy * s, 0.55, fill=TEAL_DARK, stroke=None, width=0)
        # lever handle near free edge (both rows)
        d.circle(hx + P.LEAF_T * s / 2, hy + (-605) * s, 1.0, fill=INK, stroke=None, width=0)
        d.circle(hx + P.LEAF_T * s / 2, hy2 + (605) * s, 1.0, fill=INK, stroke=None, width=0)

    # fixtures
    for row, bay, n in P.iter_cabins():
        _fixtures_plan(d, px, py, s, row, bay)

    # drawbar visible beyond the front wall
    y1, y2 = P.FRAME_YS
    def yinterp(y0, x):
        yy = y0 + (P.BODY_W / 2 - y0) * (x - P.DRAWBAR_START_X) / (P.DRAWBAR_TIP_X - P.DRAWBAR_START_X)
        return yy
    x0d = P.BODY_L
    d.line(px(x0d), py(yinterp(y1, x0d)), px(P.DRAWBAR_TIP_X + 20), py(P.BODY_W / 2), color=STEEL, width=4.4, cap=1)
    d.line(px(x0d), py(yinterp(y2, x0d)), px(P.DRAWBAR_TIP_X + 20), py(P.BODY_W / 2), color=STEEL, width=4.4, cap=1)
    d.line(px(P.DRAWBAR_TIP_X + 15), py(P.BODY_W / 2), px(P.COUPLER_X), py(P.BODY_W / 2), color=INK, width=3.6, cap=1)
    d.circle(px(P.COUPLER_X), py(P.BODY_W / 2), 3.0, fill=INK, stroke=PAPER, width=0.25)
    # jockey wheel, plan
    d.circle(px(P.JOCKEY_X), py(P.BODY_W / 2), P.JOCKEY_R * s, fill=TEAL_MIST, stroke=STEEL, width=0.32)
    d.circle(px(P.JOCKEY_X), py(P.BODY_W / 2), 1.2, fill=STEEL, stroke=None, width=0)
    d.rect(px(P.JOCKEY_X - 70), py(P.BODY_W / 2 - 90), 140 * s, 180 * s, fill=INK_SOFT, stroke=None, width=0, radius=0.8)

    # ---- dimensions (page geometry)
    # body width, left of plan
    d.dim_v(ox - 16.5, py(0), py(P.BODY_W), '2000', ext_x1=px(0), ext_x2=px(0),
            size=3.25, text_offset=-1.2)
    # length chain beneath the open doors
    y_chain = oy - 53.0
    y_total = oy - 69.0
    d.dim_h(px(0), px(P.BODY_L), y_chain, '4000', ext_y1=py(0), ext_y2=py(0), size=3.2)
    d.dim_h(px(P.BODY_L), px(P.OVERALL_X), y_chain, '1220*', ext_y1=py(0), ext_y2=None, size=3.2)
    d.line(px(P.OVERALL_X), py(P.BODY_W / 2) - 3.6, px(P.OVERALL_X), y_chain - 1.6, color=DIM, width=0.22)
    d.dim_h(px(0), px(P.OVERALL_X), y_total, '5220*', ext_y1=py(0), ext_y2=None, size=3.2)
    d.line(px(P.OVERALL_X), py(P.BODY_W / 2) - 3.6, px(P.OVERALL_X), y_total - 1.6, color=DIM, width=0.22)
    d.text(ox + 6, y_total - 6.8, '* Размер с учётом дышла; габарит кузова — 4000 × 2000 мм.', font='arial', size=2.35, color=GREY)


# ====================================================================== exterior elevations

def _ground_hatch(d: Drawing, x0: float, x1: float, y: float, *, step=2.4, length=1.45, color=GREY):
    d.line(x0, y, x1, y, color=INK, width=0.4)
    x = x0 + 0.7
    while x <= x1:
        d.line(x, y - 0.1, x - length, y - length - 0.1, color=color, width=0.17)
        x += step


def _wheel_side(d: Drawing, cx: float, cy: float, s: float):
    """Tyre + rim + fender upper arc, page coordinates for centre."""
    # upper-half mudguard annulus, drawn as a polygon so it survives print cleanly
    outer, inner = P.FENDER_R * s, P.TYRE_R * s
    pts = []
    for i in range(0, 41):
        a = math.radians(180 * i / 40)
        pts.append((cx + outer * math.cos(a), cy + outer * math.sin(a)))
    for i in range(40, -1, -1):
        a = math.radians(180 * i / 40)
        pts.append((cx + inner * math.cos(a), cy + inner * math.sin(a)))
    d.polygon(pts, fill=STEEL, stroke=INK, width=0.28)
    # mudguard stays to underside
    d.line(cx, cy + outer, cx, cy + outer + 50 * s, color=STEEL, width=2.1)
    # tyre, sidewall, rim and hub
    d.circle(cx, cy, P.TYRE_R * s, fill=TIRE, stroke=INK, width=0.45)
    d.circle(cx, cy, 242 * s, fill=None, stroke=HexColor('#40545C'), width=0.25)
    d.circle(cx, cy, 190 * s, fill=STEEL_LIGHT, stroke=INK, width=0.4)
    d.circle(cx, cy, 165 * s, fill=HexColor('#DCE3E3'), stroke=HexColor('#778D93'), width=0.22)
    for i in range(5):
        a = math.radians(90 + i * 72)
        d.circle(cx + 112 * s * math.cos(a), cy + 112 * s * math.sin(a), 15 * s,
                 fill=STEEL_DARK, stroke=None, width=0)
    d.circle(cx, cy, 63 * s, fill=STEEL_DARK, stroke=INK, width=0.3)
    d.circle(cx, cy, 24 * s, fill=STEEL_LIGHT, stroke=None, width=0)


def draw_side_elevation(d: Drawing, ox: float, base: float, s: float, row: int, *, dims: bool = False):
    """Exterior side elevation: row 0 gives facade A (cabins 1-4), row 1 gives facade B (5-8)."""
    def X(x):
        return ox + x * s

    def Z(z):
        return base + z * s

    # ---- running gear / underframe
    # A-frame beam seen from the side
    d.line(X(P.DRAWBAR_START_X), Z(590), X(P.DRAWBAR_TIP_X), Z(590), color=STEEL, width=P.DRAWBAR_TUBE_H * s, cap=1)
    # ladder-frame side rail
    d.rect(X(P.FRAME_X0), Z(P.FRAME_Z0), (P.FRAME_X1 - P.FRAME_X0) * s, (P.FRAME_Z1 - P.FRAME_Z0) * s,
           fill=STEEL_DARK, stroke=INK, width=0.3, radius=0.4)
    # mounting pads to floor
    for xpad in (P.FRAME_X0, 1000, 2000, 3000, P.FRAME_X1 - 55):
        d.rect(X(xpad), Z(P.FRAME_Z1), 55 * s, (P.BODY_BOTTOM_Z - P.FRAME_Z1) * s,
               fill=STEEL_DARK, stroke=None, width=0)
    # coupler and safety socket
    d.line(X(P.DRAWBAR_TIP_X), Z(P.COUPLER_Z - 20), X(P.COUPLER_X - 20), Z(P.COUPLER_Z - 20), color=INK, width=3.4, cap=1)
    d.circle(X(P.COUPLER_X), Z(P.COUPLER_Z), 70 * s, fill=INK, stroke=INK, width=0.25)
    d.circle(X(P.COUPLER_X), Z(P.COUPLER_Z), 33 * s, fill=TEAL_PALE, stroke=None, width=0)
    # jockey wheel
    d.line(X(P.JOCKEY_X), Z(P.JOCKEY_R), X(P.JOCKEY_X), Z(1020), color=STEEL, width=2.0, cap=1)
    d.line(X(P.JOCKEY_X - 90), Z(1020), X(P.JOCKEY_X - 10), Z(1020), color=INK_SOFT, width=1.4, cap=1)
    d.circle(X(P.JOCKEY_X), Z(P.JOCKEY_R), P.JOCKEY_R * s, fill=TIRE, stroke=INK, width=0.4)
    d.circle(X(P.JOCKEY_X), Z(P.JOCKEY_R), 38 * s, fill=STEEL_LIGHT, stroke=INK, width=0.22)
    d.rect(X(P.JOCKEY_X - 55), Z(545), 110 * s, 100 * s, fill=INK_SOFT, stroke=None, width=0, radius=0.55)

    # wheels and mudguards
    for ax in P.AXLE_X:
        _wheel_side(d, X(ax), Z(P.TYRE_R), s)

    # ---- body, roof cap and skirt
    d.rect(X(0), Z(P.BODY_BOTTOM_Z), P.BODY_L * s, P.BODY_H * s, fill=WARM, stroke=INK, width=0.55, radius=1.1)
    d.rect(X(0), Z(P.CEILING_Z), P.BODY_L * s, P.ROOF_T * s, fill=TEAL_DARK, stroke=INK, width=0.35, radius=0.9)
    d.rect(X(0), Z(P.BODY_BOTTOM_Z), P.BODY_L * s, 45 * s, fill=STEEL, stroke=None, width=0)
    # slim belt stripe above the doors, a restrained exterior accent
    d.rect(X(0) + 1.0, Z(P.DOOR_TOP_Z + 60), P.BODY_L * s - 2.0, 42 * s, fill=HexColor('#BBD6D1'), stroke=None, width=0)
    d.line(X(0) + 1.0, Z(P.DOOR_TOP_Z + 102), X(P.BODY_L) - 1.0, Z(P.DOOR_TOP_Z + 102), color=TEAL, width=0.28)

    # ---- doors
    for bay in range(P.BAYS):
        n = P.cabin_number(row, bay)
        x0, x1 = P.DOOR_X0[bay], P.DOOR_X1[bay]
        d.rect(X(x0), Z(P.FLOOR_TOP_Z), P.DOOR_W * s, P.DOOR_H * s, fill=DOOR_FILL if row == 0 else DOOR_FILL_B,
               stroke=TEAL_DARK, width=0.42, radius=1.3)
        # door gasket / inner pressed panel
        inset_x, inset_z, inset_w, inset_h = 42, 210, P.DOOR_W - 84, P.DOOR_H - 390
        d.rect(X(x0 + inset_x), Z(P.FLOOR_TOP_Z + inset_z), inset_w * s, inset_h * s,
               fill=None, stroke=HexColor('#8AB2AC'), width=0.22, radius=1.0)
        # three exterior hinges at the left-hand stile
        for zh in (905, 1715, 2540):
            d.rect(X(x0 - 7), Z(zh), 24 * s, 125 * s, fill=STEEL_DARK, stroke=INK, width=0.18, radius=0.3)
        # lever handle and occupancy indicator at the right-hand stile
        hx, hz = x0 + P.DOOR_W - 92, P.FLOOR_TOP_Z + 790
        d.rect(X(hx - 16), Z(hz), 32 * s, 130 * s, fill=STEEL_DARK, stroke=None, width=0, radius=0.65)
        d.line(X(hx), Z(hz + 96), X(hx - 125), Z(hz + 90), color=INK, width=1.35, cap=1)
        d.circle(X(hx), Z(hz + 150), 1.35, fill=TEAL, stroke=PAPER, width=0.25)
        # small louvred make-up-air grille near the bottom of the leaf
        gz = P.FLOOR_TOP_Z + 145
        gx = x0 + 150
        for i in range(5):
            d.line(X(gx), Z(gz + i * 22), X(gx + 350), Z(gz + i * 22), color=HexColor('#7BA39D'), width=0.26, cap=1)
        d.rect(X(gx - 16), Z(gz - 16), 382 * s, 132 * s, fill=None, stroke=HexColor('#8AB2AC'), width=0.21, radius=0.5)
        # number medallion
        mx, mz = (x0 + x1) / 2, P.FLOOR_TOP_Z + 1420
        d.circle(X(mx), Z(mz), 6.1, fill=TEAL if row == 0 else HexColor('#564482'), stroke=None, width=0)
        d.text(X(mx), Z(mz) - 1.25, f'{n:02d}', font='gostb', size=3.35, color=PAPER, anchor='middle')
        # tiny cabin identification line
        d.text(X(mx), Z(mz) - 10.5, f'КАБИНА {n:02d}', font='arialb', size=1.9,
               color=TEAL_DARK if row == 0 else HexColor('#564482'), anchor='middle')

    # ground line and hatch
    _ground_hatch(d, X(-230), X(P.COUPLER_X + 180), base)

    if dims:
        # overall height, outer row on the left; height chain on the right of the drawbar
        d.dim_v(ox - 8.5, base, Z(P.ROOF_TOP_Z), '3000', ext_x1=ox, ext_x2=ox, size=3.15, text_offset=-1.2)
        xd = ox + P.BODY_L * s + 12.0
        for z1, z2, label in ((0, P.FLOOR_TOP_Z, '750'), (P.FLOOR_TOP_Z, P.DOOR_TOP_Z, '2000'),
                              (P.DOOR_TOP_Z, P.ROOF_TOP_Z, '250')):
            if label == '2000':
                ex = ox + P.BODY_L * s
                d.dim_v(xd, Z(z1), Z(z2), label, ext_x1=None, ext_x2=ex, color=DIM, size=3.0, text_offset=-1.05)
            elif label == '750':
                ex = ox + P.BODY_L * s
                d.dim_v(xd, Z(z1), Z(z2), label, ext_x1=ex, ext_x2=None, color=DIM, size=3.0, text_offset=-1.05)
            else:
                d.dim_v(xd, Z(z1), Z(z2), label, ext_x1=None, ext_x2=None, color=DIM, size=2.7, text_offset=-1.05)
        # close the chain neatly
        d.line(X(P.BODY_L) + 1.1, Z(P.FLOOR_TOP_Z), xd + 1.6, Z(P.FLOOR_TOP_Z), color=DIM, width=0.22)
        d.line(X(P.BODY_L) + 1.1, Z(P.DOOR_TOP_Z), xd + 1.6, Z(P.DOOR_TOP_Z), color=DIM, width=0.22)


def draw_end_view(d: Drawing, ox: float, base: float, s: float):
    """Rear end view (1:25 at s=0.04), horizontal coordinate = world Y."""
    def X(y):
        return ox + y * s

    def Z(z):
        return base + z * s

    # tyres protrude below the raised body
    for wy in P.WHEEL_YC:
        d.rect(X(wy - P.TYRE_W / 2), Z(0), P.TYRE_W * s, P.TYRE_R * 2 * s, fill=TIRE, stroke=INK,
               width=0.35, radius=1.25)
        d.rect(X(wy - P.TYRE_W / 2) + 1.0, Z(30), P.TYRE_W * s - 2.0, P.TYRE_R * 2 * s - 50 * s,
               fill=None, stroke=HexColor('#3D5058'), width=0.19, radius=0.7)
    # rear bumper / frame closure
    d.rect(X(45), Z(505), (P.BODY_W - 90) * s, 95 * s, fill=STEEL_DARK, stroke=INK, width=0.3, radius=0.8)
    # main rear wall
    d.rect(X(0), Z(P.BODY_BOTTOM_Z), P.BODY_W * s, P.BODY_H * s, fill=WARM, stroke=INK, width=0.55, radius=0.9)
    d.rect(X(0), Z(P.CEILING_Z), P.BODY_W * s, P.ROOF_T * s, fill=TEAL_DARK, stroke=INK, width=0.35, radius=0.75)
    d.rect(X(0), Z(P.BODY_BOTTOM_Z), P.BODY_W * s, 45 * s, fill=STEEL, stroke=None, width=0)
    d.rect(X(0) + 0.8, Z(P.DOOR_TOP_Z + 60), P.BODY_W * s - 1.6, 42 * s, fill=HexColor('#BBD6D1'), stroke=None, width=0)
    d.line(X(0) + 0.8, Z(P.DOOR_TOP_Z + 102), X(P.BODY_W) - 0.8, Z(P.DOOR_TOP_Z + 102), color=TEAL, width=0.25)

    # service cabinet, centred on the rear wall
    x0, x1 = X(685), X(1315)
    z0, z1 = Z(870), Z(2420)
    d.rect(x0, z0, x1 - x0, z1 - z0, fill=HexColor('#ECF2F0'), stroke=TEAL_DARK, width=0.4, radius=1.3)
    d.rect(x0 + 1.0, z0 + 1.0, x1 - x0 - 2.0, z1 - z0 - 2.0, fill=None, stroke=HexColor('#90B0AE'), width=0.2, radius=0.85)
    d.text((x0 + x1) / 2, z1 - 4.7, 'СЕРВИС', font='arialb', size=2.35, color=TEAL_DARK, anchor='middle')
    # small status display and indicator lights
    d.rect((x0 + x1) / 2 - 6.5, z1 - 17.0, 13.0, 8.4, fill=INK, stroke=INK, width=0.2, radius=1.0)
    d.text((x0 + x1) / 2, z1 - 14.4, '12.6 V', font='narrowb', size=2.5, color=HexColor('#8ADBCB'), anchor='middle')
    for i, col in enumerate((TEAL, AMBER, RED)):
        d.circle((x0 + x1) / 2 - 6.0 + i * 6.0, z1 - 21.3, 1.15, fill=col, stroke=None, width=0)
        d.text((x0 + x1) / 2 - 6.0 + i * 6.0, z1 - 25.1, ('ВОДА', 'СТОК', '12В')[i], font='arial', size=1.35,
               color=GREY, anchor='middle')
    d.line(x0 + 2.0, z1 - 28.0, x1 - 2.0, z1 - 28.0, color=HexColor('#A9C2BF'), width=0.22)
    # water fill cap and waste drain connection
    d.circle((x0 + x1) / 2 - 6.0, z0 + 25.0, 3.9, fill=BLUE_LIGHT, stroke=BLUE, width=0.4)
    d.text((x0 + x1) / 2 - 6.0, z0 + 23.9, 'H2O', font='arialb', size=1.85, color=BLUE, anchor='middle')
    d.circle((x0 + x1) / 2 + 6.0, z0 + 25.0, 3.9, fill=BROWN_LIGHT, stroke=BROWN, width=0.4)
    d.text((x0 + x1) / 2 + 6.0, z0 + 23.95, 'СЛИВ', font='arialb', size=1.55, color=BROWN, anchor='middle')
    d.text((x0 + x1) / 2, z0 + 15.4, 'ввод воды / слив стоков', font='arial', size=1.65, color=GREY, anchor='middle')
    # handle on hatch right side
    d.rect(x1 - 3.0, (z0 + z1) / 2 - 4.0, 1.3, 8.0, fill=STEEL_DARK, stroke=None, width=0, radius=0.5)

    # rear lamp clusters
    for side_y in (165.0, 1835.0):
        lx = X(side_y)
        d.rect(lx, Z(900), 150 * s, 230 * s, fill=HexColor('#B94738'), stroke=INK, width=0.28, radius=0.8)
        d.rect(lx + 0.7, Z(1020), 150 * s - 1.4, 38 * s, fill=HexColor('#E8A13A'), stroke=None, width=0, radius=0.35)
        d.rect(lx + 0.7, Z(920), 150 * s - 1.4, 32 * s, fill=HexColor('#F4EDE0'), stroke=None, width=0, radius=0.35)
    # licence plate holder
    d.rect((x0 + x1) / 2 - 12.0, z0 - 12.5, 24.0, 6.7, fill=PAPER, stroke=INK_SOFT, width=0.3, radius=0.55)
    d.text((x0 + x1) / 2, z0 - 11.1, 'ТП-4208', font='narrowb', size=2.65, color=INK_SOFT, anchor='middle')
    # reflectors at lower corners
    for side_y in (65.0, 1935.0):
        d.rect(X(side_y) - 0.9, Z(790), 1.8, 3.6, fill=RED, stroke=None, width=0, radius=0.35)

    _ground_hatch(d, X(-125), X(P.BODY_W + 125), base, step=1.9, length=1.15)
    d.dim_h(X(0), X(P.BODY_W), base - 8.8, '2000', ext_y1=base, ext_y2=base, size=3.0)


def draw_section_1_1(d: Drawing, ox: float, base: float, s: float):
    """Transverse construction section through bay 2, cut at x=1110, viewed toward +X."""
    def X(y):
        return ox + y * s

    def Z(z):
        return base + z * s

    width = P.BODY_W * s

    # tyres seen edge-on
    for wy in P.WHEEL_YC:
        d.rect(X(wy - P.TYRE_W / 2), Z(0), P.TYRE_W * s, 2 * P.TYRE_R * s, fill=TIRE, stroke=INK,
               width=0.42, radius=1.8)
        for k in range(1, 7):
            yy = Z(k * 2 * P.TYRE_R / 7)
            d.line(X(wy - P.TYRE_W / 2) + 0.45, yy, X(wy + P.TYRE_W / 2) - 0.45, yy,
                   color=HexColor('#445761'), width=0.15)

    # ladder frame cuts
    for fy in P.FRAME_YS:
        fx0, fz0 = X(fy - P.FRAME_W / 2), Z(P.FRAME_Z0)
        fw, fh = P.FRAME_W * s, (P.FRAME_Z1 - P.FRAME_Z0) * s
        d.rect(fx0, fz0, fw, fh, fill=STEEL_LIGHT, stroke=INK, width=0.35)
        d.hatch_polygon([(fx0, fz0), (fx0 + fw, fz0), (fx0 + fw, fz0 + fh), (fx0, fz0 + fh)],
                        spacing=0.9, angle=45, color=INK_SOFT, width=0.15)

    # waste tank cross-section (present at x=1110)
    wt = P.WASTE_TANK
    tx, ty = X(wt['y0']), Z(wt['z0'])
    tw, th = (wt['y1'] - wt['y0']) * s, (wt['z1'] - wt['z0']) * s
    d.rect(tx, ty, tw, th, fill=HexColor('#E3F2EF'), stroke=TEAL_DARK, width=0.5, radius=2.2)
    d.rect(tx + 1.3, ty + 1.3, tw - 2.6, th - 2.6, fill=None, stroke=TEAL, width=0.2, radius=1.6)
    d.text(tx + tw / 2, ty + th / 2 + 1.0, 'БАК СТОКОВ', font='arialb', size=2.65, color=TEAL_DARK, anchor='middle')
    d.text(tx + tw / 2, ty + th / 2 - 4.2, 'ном. 400 л', font='arial', size=2.55, color=TEAL_DARK, anchor='middle')
    # tank level sensor stub
    d.line(tx + tw - 8.0, ty + th - 1.4, tx + tw - 8.0, ty + th - 5.4, color=TEAL_DARK, width=0.45)
    d.circle(tx + tw - 8.0, ty + th - 6.0, 0.75, fill=TEAL, stroke=None, width=0)

    # shell cuts: floor, roof, outside walls, central service partition
    cut_fill = HexColor('#C7D8D8')
    wall_rects = [
        (0.0, 700.0, 2000.0, 50.0),           # floor sandwich
        (0.0, 2900.0, 2000.0, 100.0),         # roof sandwich
        (0.0, 750.0, 50.0, 2150.0),           # wall A
        (1950.0, 750.0, 50.0, 2150.0),        # wall B
        (980.0, 750.0, 40.0, 2150.0),         # central partition
    ]
    for y0, z0, wy, wz in wall_rects:
        x0, yy0 = X(y0), Z(z0)
        ww, wh = wy * s, wz * s
        d.rect(x0, yy0, ww, wh, fill=cut_fill, stroke=INK, width=0.42)
        d.hatch_polygon([(x0, yy0), (x0 + ww, yy0), (x0 + ww, yy0 + wh), (x0, yy0 + wh)],
                        spacing=1.05, angle=45, color=INK_SOFT, width=0.16, alpha=0.65)

    # outer body contour heavy, preserving corner junctions
    d.rect(X(0), Z(P.BODY_BOTTOM_Z), width, P.BODY_H * s, fill=None, stroke=INK, width=0.6)
    # inner room contour slightly lighter to separate lining
    d.rect(X(50), Z(750), 1900 * s, 2150 * s, fill=None, stroke=INK_SOFT, width=0.32)

    floor_z = P.FLOOR_TOP_Z
    light_fill = HexColor('#FFE7A3')

    # visible toilets behind the cut plane (each centred in the transverse projection)
    def toilet(row: int):
        yb = P.back_y(row)
        dr = P.dir_from_back(row)

        def TX(t):
            return ox + (yb + dr * t) * s

        def TH(h):
            return base + (floor_z + h) * s

        # ceramic body: pedestal foot, bowl nose, rim
        ops = [
            ('M', TX(165), TH(420)),
            ('C', TX(300), TH(438), TX(505), TH(443), TX(575), TH(424)),
            ('C', TX(615), TH(412), TX(620), TH(375), TX(592), TH(350)),
            ('C', TX(555), TH(320), TX(518), TH(290), TX(500), TH(240)),
            ('C', TX(484), TH(180), TX(498), TH(95), TX(512), TH(45)),
            ('C', TX(518), TH(20), TX(510), TH(4), TX(488), TH(0)),
            ('L', TX(330), TH(0)),
            ('C', TX(300), TH(70), TX(278), TH(155), TX(246), TH(225)),
            ('C', TX(210), TH(300), TX(183), TH(360), TX(165), TH(420)),
            ('Z',),
        ]
        d.path(ops, fill=CERAMIC, stroke=INK_SOFT, width=0.4)
        # closed seat line
        seat = [('M', TX(184), TH(430)),
                ('C', TX(315), TH(450), TX(503), TH(453), TX(573), TH(434))]
        d.path(seat, fill=None, stroke=WALL_LIGHT, width=0.25)
        # cistern, flush plate
        cxs = sorted((TX(0), TX(176)))
        d.rect(cxs[0], TH(380), cxs[1] - cxs[0], (800 - 380) * s, fill=CERAMIC,
               stroke=INK_SOFT, width=0.4, radius=1.35)
        fxs = sorted((TX(42), TX(136)))
        d.rect(fxs[0], TH(750), fxs[1] - fxs[0], 25 * s, fill=TEAL_PALE, stroke=TEAL, width=0.22, radius=0.55)

    for row in (0, 1):
        toilet(row)
        # ceiling luminaire behind the cut plane
        yc = P.CLEAR_D / 2 + (P.INT_Y0 if row == 0 else P.CENTRAL_Y1)
        d.circle(ox + yc * s, Z(P.CEILING_Z - 14), 1.1, fill=light_fill, stroke=AMBER, width=0.25)
        for ang in (0, 45, 90, 135, 180, 225, 270, 315):
            a = math.radians(ang)
            d.line(ox + yc * s + 1.35 * math.cos(a), Z(P.CEILING_Z - 14) + 1.35 * math.sin(a),
                   ox + yc * s + 1.85 * math.cos(a), Z(P.CEILING_Z - 14) + 1.85 * math.sin(a),
                   color=AMBER, width=0.18)

    # ground
    _ground_hatch(d, X(-210), X(P.BODY_W + 210), base, step=2.3, length=1.35)

    # dimensions: overall width, overall height, floor and clear height
    d.dim_h(X(0), X(P.BODY_W), base - 9.5, '2000', ext_y1=base, ext_y2=base, size=3.15)
    xd = X(P.BODY_W) + 17.5
    d.dim_v(xd, base, Z(P.ROOF_TOP_Z), '3000', ext_x1=X(P.BODY_W), ext_x2=X(P.BODY_W),
            size=3.05, text_offset=-1.12)
    xd2 = X(P.BODY_W) + 8.0
    d.dim_v(xd2, base, Z(P.FLOOR_TOP_Z), '750', ext_x1=X(P.BODY_W), ext_x2=None,
            size=2.75, text_offset=-1.05)
    d.dim_v(xd2, Z(P.FLOOR_TOP_Z), Z(P.CEILING_Z), '2150', ext_x1=None, ext_x2=X(P.BODY_W),
            size=2.85, text_offset=-1.05)
    d.line(X(P.BODY_W) + 1.1, Z(P.FLOOR_TOP_Z), xd2 + 1.6, Z(P.FLOOR_TOP_Z), color=DIM, width=0.2)
    d.line(X(P.BODY_W) + 1.1, Z(P.CEILING_Z), xd2 + 1.6, Z(P.CEILING_Z), color=DIM, width=0.2)


def sheet_02(d: Drawing):
    frame(d)
    header(d, 'ТУАЛЕТНЫЙ ПРИЦЕП ТП-4208  ·  ФАСАДЫ И ПОПЕРЕЧНЫЙ РАЗРЕЗ', 'ТЕХНИЧЕСКОЕ ПРЕДЛОЖЕНИЕ   ·   ЛИСТ 02 / 04')
    s = 1 / 20.0

    # --- Facade A (main exterior elevation)
    oxA, baseA = 42.0, 235.0
    caption(d, oxA, 390.4, 'ФАСАД А', 'сторона кабин 01–04 · вид снаружи', num='2')
    draw_side_elevation(d, oxA, baseA, s, 0, dims=True)

    # --- Facade B, below, mirrored from outside: doors numbered 05-08
    oxB, baseB = 42.0, 82.0
    caption(d, oxB, 73.0, 'ФАСАД Б', 'сторона кабин 05–08 · вид снаружи', num='3')
    draw_side_elevation(d, oxB, baseB, s, 1, dims=False)
    # a few key marks on facade B: floor, door head, roof
    d.dim_v(oxB - 8.5, baseB, baseB + P.ROOF_TOP_Z * s, '3000', ext_x1=oxB, ext_x2=oxB,
            size=3.05, text_offset=-1.2)

    # --- Rear end view, 1:25
    oxE, baseE, sE = 326.0, 107.0, 1 / 25.0
    caption(d, oxE, 229.5, 'ВИД СЗАДИ', '1 : 25 · задняя стенка', num='4')
    draw_end_view(d, oxE, baseE, sE)

    # --- Transverse section 1-1, 1:15
    oxS, baseS, sS = 410.0, 151.0, 1 / 15.0
    caption(d, oxS, 373.5, 'РАЗРЕЗ 1-1', '', num='1')
    d.text(oxS + 41.0, 373.8, 'по кабине № 2 · масштаб 1 : 15 · вид в сторону фронта', font='arial', size=2.35, color=GREY)
    draw_section_1_1(d, oxS, baseS, sS)
    # compact notes under the section
    yn = 128.0
    small_heading(d, 409.0, yn, 'КОНСТРУКЦИЯ И ОБОЗНАЧЕНИЯ', size=2.95)
    notes = [
        '1  Каркас кузова — сэндвич-панель: наружные стены 50, кровля 100, пол 50 мм; центральная водонепроницаемая перегородка 40 мм.',
        '2  Пол в свету +750 мм; высота кабины 2150 мм. Кровля +3000 мм. Откидные ступени (3 ступени на дверь) на фасадах условно не показаны.',
        '3  Рама — продольные балки 120 × 80 мм (2 шт.), поперечины и A-образное дышло; сцепная головка под шар Ø 50 мм.',
        '4  Колёса — 4 шт. 185/65 R14C на двух торсионных осях; крылья — стальные. Марка осей и тормозов определяется расчётом.',
        '5  Бак стоков расположен под полом; на разрезе показано его сечение. Бак пресной воды и трубопроводы — см. лист 4.',
        '6  Унитаз и умывальник показаны условно. Для данного сечения принята кабина № 2; иные кабины — зеркально/повторно.',
    ]
    yy = yn - 5.0
    for note in notes:
        yy = d.paragraph(409.0, yy, note, font='arial', size=2.59, leading=3.45, max_width=168.0) - 0.85

    title_block(d, sheet_no=2, total=4, scale='1:20; 1:15', sheet_name='Фасады. Поперечный разрез 1–1')


# ====================================================================== sheet 3 — typical cubicle

def draw_cabin_plan_detail(d: Drawing, ix: float, iy: float, s: float):
    """Enlarged plan of bay 2, row A, with the door opening outward. s=0.2 for 1:5."""
    W = P.CLEAR_W * s
    D = P.CLEAR_D * s
    front_wall_bottom = iy - P.EXT_WALL_T * s

    def X(u):
        return ix + u * s

    def Y(v):
        return iy + v * s

    # finished floor
    d.rect(ix, iy, W, D, fill=HexColor('#F5F8F4'), stroke=None, width=0)
    # subtle tile joints of large-format non-slip sheet (three strips), intentionally faint
    for k in range(1, 4):
        d.line(ix, iy + D * k / 4, ix + W, iy + D * k / 4, color=HexColor('#DDE8E2'), width=0.18)
    # coved skirting line around interior
    d.rect(ix + 0.7, iy + 0.7, W - 1.4, D - 1.4, fill=None, stroke=HexColor('#B7CBC7'), width=0.22, radius=1.0)

    # dark structural walls, cut at +1.500 m
    partition_fill = HexColor('#395560')
    for u0 in (-P.PART_T, P.CLEAR_W):
        d.rect(X(u0), iy, P.PART_T * s, D, fill=partition_fill, stroke=INK, width=0.45)
    # central back wall
    d.rect(X(-P.PART_T), Y(P.CLEAR_D), (P.CLEAR_W + 2 * P.PART_T) * s, P.PART_T * s,
           fill=partition_fill, stroke=INK, width=0.45)
    # front exterior wall, with a 650 clear opening centred on the bay
    a = P.DOOR_X0[1] - P.BAY_STARTS[1]
    b = P.DOOR_X1[1] - P.BAY_STARTS[1]
    left_w = a + P.PART_T
    right_w = (P.CLEAR_W + P.PART_T) - b
    d.rect(X(-P.PART_T), front_wall_bottom, left_w * s, P.EXT_WALL_T * s, fill=WALL, stroke=INK, width=0.45)
    d.rect(X(b), front_wall_bottom, right_w * s, P.EXT_WALL_T * s, fill=WALL, stroke=INK, width=0.45)
    # outlines of the opening, pale accent threshold
    d.rect(X(a), front_wall_bottom, P.DOOR_W * s, P.EXT_WALL_T * s, fill=DOOR_FILL, stroke=None, width=0)
    d.line(X(a), front_wall_bottom, X(a), iy, color=TEAL_DARK, width=0.4)
    d.line(X(b), front_wall_bottom, X(b), iy, color=TEAL_DARK, width=0.4)
    # threshold edge strip
    d.rect(X(a), iy - 0.8, P.DOOR_W * s, 1.1, fill=TEAL, stroke=None, width=0, alpha=0.78)
    # perimeter/inner outline heavier
    d.rect(ix, iy, W, D, fill=None, stroke=INK, width=0.5)
    # diagonal hatching on walls (light strokes)
    for poly in [
        [(X(-P.PART_T), iy), (X(0), iy), (X(0), iy + D), (X(-P.PART_T), iy + D)],
        [(X(P.CLEAR_W), iy), (X(P.CLEAR_W + P.PART_T), iy), (X(P.CLEAR_W + P.PART_T), iy + D), (X(P.CLEAR_W), iy + D)],
        [(X(-P.PART_T), Y(P.CLEAR_D)), (X(P.CLEAR_W + P.PART_T), Y(P.CLEAR_D)),
         (X(P.CLEAR_W + P.PART_T), Y(P.CLEAR_D + P.PART_T)), (X(-P.PART_T), Y(P.CLEAR_D + P.PART_T))],
    ]:
        d.hatch_polygon(poly, spacing=2.25, angle=45, color=HexColor('#718A90'), width=0.16, alpha=0.55)

    # ---- door leaf open 90 degrees outward and swing arc
    hinge_x, hinge_y = X(a), front_wall_bottom
    d.arc(hinge_x, hinge_y, P.DOOR_W * s, 0, -90, color=TEAL, width=0.3, dash=(2.3, 1.35))
    d.rect(hinge_x, hinge_y - P.DOOR_W * s, P.LEAF_T * s, P.DOOR_W * s, fill=DOOR_FILL,
           stroke=TEAL_DARK, width=0.45, radius=1.2)
    # inner pressed panel of leaf
    d.rect(hinge_x + 1.6, hinge_y - P.DOOR_W * s + 4.0, P.LEAF_T * s - 3.2, P.DOOR_W * s - 8.0,
           fill=None, stroke=HexColor('#8AB2AC'), width=0.23, radius=0.8)
    for yy in (hinge_y - 13.0, hinge_y - 65.0, hinge_y - 119.0):
        d.circle(hinge_x + P.LEAF_T * s / 2, yy, 0.85, fill=STEEL_DARK, stroke=None, width=0)
    # handle on the free end
    hx, hy = hinge_x + P.LEAF_T * s / 2, hinge_y - P.DOOR_W * s + 11.0
    d.circle(hx, hy, 1.8, fill=STEEL_DARK, stroke=PAPER, width=0.3)
    d.line(hx, hy, hx + 4.6, hy + 2.6, color=INK, width=1.15, cap=1)
    # door-opening width dimension inside the threshold zone
    d.dim_h(X(a), X(b), front_wall_bottom + 5.1, '650', ext_y1=iy, ext_y2=iy, color=DIM,
            text_color=INK, size=2.95, text_offset=1.05, bg=None)

    # ---- toilet, plan (cistern at the back, elongated seat toward the entrance)
    cx = X(P.CLEAR_W / 2)
    # outer bowl / seat, drawn as an ellipse in page coordinates
    d.ellipse(cx, Y(P.CLEAR_D - 370), 180 * s, 230 * s, fill=CERAMIC, stroke=INK, width=0.42)
    d.ellipse(cx, Y(P.CLEAR_D - 382), 133 * s, 172 * s, fill=TEAL_MIST, stroke=WALL_LIGHT, width=0.3)
    d.ellipse(cx, Y(P.CLEAR_D - 418), 90 * s, 110 * s, fill=HexColor('#D7EBE6'), stroke=None, width=0)
    # gentle lid hinge marks
    for dx in (-29.0, 29.0):
        d.circle(cx + dx, Y(P.CLEAR_D - 158), 1.5, fill=STEEL_LIGHT, stroke=WALL_LIGHT, width=0.22)
    # cistern block
    c_bottom, c_top = Y(P.CLEAR_D - 155), Y(P.CLEAR_D)
    d.rect(cx - 180 * s, c_bottom, 360 * s, c_top - c_bottom, fill=CERAMIC, stroke=INK, width=0.42, radius=2.1)
    d.rect(cx - 154 * s, c_bottom + 2.0, 308 * s, c_top - c_bottom - 4.0, fill=None,
           stroke=HexColor('#9CB9B5'), width=0.24, radius=1.3)
    # dual flush rocker: two soft touch zones on the lid
    d.ellipse(cx, (c_bottom + c_top) / 2 + 0.5, 8.3, 4.0, fill=TEAL_PALE, stroke=TEAL_DARK, width=0.35)
    d.ellipse(cx - 3.7, (c_bottom + c_top) / 2 + 0.5, 2.4, 2.25, fill=TEAL, stroke=None, width=0)
    d.ellipse(cx + 3.7, (c_bottom + c_top) / 2 + 0.5, 2.4, 2.25, fill=HexColor('#73BEB7'), stroke=None, width=0)

    # ---- hand-rinse basin, right of toilet on the back wall
    bcx = X(P.BASIN_U)
    b_w, b_d = P.BASIN_W * s, P.BASIN_D * s
    b_bottom = Y(P.CLEAR_D - 8 - P.BASIN_D)
    b_top = Y(P.CLEAR_D - 8)
    d.rect(bcx - b_w / 2, b_bottom, b_w, b_top - b_bottom, fill=CERAMIC, stroke=INK, width=0.42, radius=4.2)
    d.ellipse(bcx, Y(P.CLEAR_D - 112), 78 * s, 64 * s, fill=TEAL_MIST, stroke=WALL_LIGHT, width=0.3)
    # drain pop-up
    d.circle(bcx, Y(P.CLEAR_D - 112), 1.15, fill=STEEL_LIGHT, stroke=STEEL, width=0.23)
    # mixer tap with lever, seen from above
    tap_y = Y(P.CLEAR_D - 42)
    d.circle(bcx, tap_y, 2.55, fill=STEEL_LIGHT, stroke=INK, width=0.32)
    d.line(bcx, tap_y, bcx, tap_y - 7.5, color=INK, width=1.45, cap=1)
    d.line(bcx + 1.5, tap_y + 0.6, bcx + 7.2, tap_y + 3.0, color=STEEL, width=0.9, cap=1)
    d.circle(bcx, tap_y, 0.85, fill=TEAL_PALE, stroke=None, width=0)

    # ---- accessories: paper holder on the left partition, coat hook on back wall
    # paper roll seen from above = short rounded block on the inner face of the left wall
    px0, py0 = X(0) + 0.3, Y(510)
    d.rect(px0, py0, 4.6, 10.6, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.3, radius=1.2)
    d.rect(px0 + 1.1, py0 + 1.3, 2.3, 8.0, fill=CERAMIC, stroke=WALL_LIGHT, width=0.22, radius=0.9)
    # small coat hook on the back wall to the left of the toilet
    d.circle(X(135), Y(P.CLEAR_D) - 2.2, 1.35, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.28)
    d.circle(X(135), Y(P.CLEAR_D) - 2.2, 0.55, fill=INK_SOFT, stroke=None, width=0)

    # ---- floor drain with strainer cup
    fx, fy = X(P.CLEAR_W / 2 - 260), Y(P.CLEAR_D - 690)
    d.circle(fx, fy, 38 * s, fill=HexColor('#DDEBE7'), stroke=STEEL, width=0.35)
    d.circle(fx, fy, 28 * s, fill=HexColor('#EEF5F2'), stroke=STEEL, width=0.24)
    for k in range(8):
        aa = math.radians(k * 45)
        d.circle(fx + 17.5 * s * math.cos(aa), fy + 17.5 * s * math.sin(aa), 3.3 * s,
                 fill=STEEL, stroke=None, width=0)
    d.circle(fx, fy, 4.4 * s, fill=STEEL, stroke=None, width=0)

    # ---- minimal plan callout tags (solid floor field is clear enough for labels)
    # small labels in muted colour keep the detail readable at A2 size
    d.text(cx, Y(P.CLEAR_D - 188), 'смыв', font='arial', size=1.9, color=TEAL_DARK, anchor='middle')
    d.text(bcx, b_bottom - 4.3, 'умывальник', font='arial', size=2.0, color=GREY, anchor='middle')
    d.text(cx, Y(115), 'УНИТАЗ', font='arialb', size=2.1, color=GREY, anchor='middle')
    d.text(bcx, b_bottom - 7.2, '230 × 200', font='arial', size=1.8, color=GREY, anchor='middle')
    d.text(cx, Y(100), 'компактный, напольный', font='arial', size=1.9, color=GREY, anchor='middle')

    # ---- clear dimensions, leader callouts
    # width above the interior (extension lines from the inner corners of the central wall)
    yclear = iy + D + P.PART_T * s + 11.0
    d.dim_h(ix, ix + W, yclear, '945', ext_y1=iy + D, ext_y2=iy + D, size=3.3)
    # clear depth on the left
    d.dim_v(ix - 27.0, iy, iy + D, '930', ext_x1=ix, ext_x2=ix, size=3.3, text_offset=-1.2)
    # an aligned secondary note for overall centre pitch is intentionally omitted: see 4 x 945 + 3 x 40.

    # leaders to the walls (kept outside the floor area)
    leader(d, [(X(P.BASIN_U + 165), b_top - 4.0), (ix + W + 13.0, iy + D + 6.5)], ['перегородка 40 мм'],
           font='arial', size=2.35, color=GREY, line_color=GREY, width=0.22, text_offset=1.0)
    leader(d, [(ix + 3.0, front_wall_bottom + 3.3), (ix - 23.0, front_wall_bottom - 20.0)],
           ['наружная стена 50 мм'], font='arial', size=2.35, color=GREY, line_color=GREY,
           width=0.22, text_offset=3.2, align='end')
    # door leaf note inside the swing area right of the open leaf
    d.text(hinge_x + P.DOOR_W * s + 3.0, hinge_y - 26.0, 'Дверь Д1: 650 × 2000', font='arialb',
           size=2.35, color=TEAL_DARK)
    d.text(hinge_x + P.DOOR_W * s + 3.0, hinge_y - 31.0, 'наружного открывания, 90°', font='arial',
           size=2.25, color=GREY)
    d.text(hinge_x + P.DOOR_W * s + 3.0, hinge_y - 36.0, 'петли — слева (по виду изнутри)', font='arial',
           size=2.25, color=GREY)
    # small explanatory line bottom-left inside sheet margin
    d.text(hinge_x, 21.5, 'Положение двери при эксплуатации — открытое; при движении дверь фиксируется замком.',
           font='arial', size=2.3, color=GREY)


def draw_cabin_interior(d: Drawing, x0: float, y0: float, s: float):
    """Interior elevation looking at the central wall of the same cubicle, 1:10 at s=0.1."""
    W = P.CLEAR_W * s
    H = P.INT_H * s
    dx = P.CLEAR_W / 2 * s

    # wall finish panel
    d.rect(x0, y0, W, H, fill=HexColor('#F5F8F3'), stroke=INK, width=0.55)
    # ceiling shadow line and recessed luminaire
    d.rect(x0, y0 + H - 2.6, W, 2.6, fill=HexColor('#D9E6E3'), stroke=None, width=0)
    d.line(x0, y0 + H - 2.6, x0 + W, y0 + H - 2.6, color=INK_SOFT, width=0.28)
    lx = x0 + W / 2
    d.rect(lx - 14.0, y0 + H - 4.0, 28.0, 1.75, fill=LIGHT_WARM, stroke=AMBER,
           width=0.25, radius=0.8)
    for k in range(-3, 4):
        d.line(lx + k * 4.0, y0 + H - 5.0, lx + k * 4.0 - 0.9, y0 + H - 8.2, color=AMBER, width=0.18, alpha=0.75)
    # exhaust grille high on the wall, offset to the left of the toilet
    gx, gy = x0 + 20.0, y0 + H - 17.0
    d.rect(gx, gy, 13.0, 8.2, fill=GREY_LIGHT, stroke=INK_SOFT, width=0.32, radius=1.1)
    for k in range(1, 5):
        d.line(gx + 1.5, gy + k * 1.35, gx + 11.5, gy + k * 1.35, color=INK_SOFT, width=0.28, cap=1)

    # toilet, front elevation
    cx = x0 + dx
    fz = y0
    # cistern
    cis_h = 800 * s
    cis_w = 360 * s
    d.rect(cx - cis_w / 2, fz + 395 * s, cis_w, (800 - 395) * s, fill=CERAMIC, stroke=INK_SOFT,
           width=0.4, radius=2.4)
    d.rect(cx - 7.0, fz + 752 * s, 14.0, 3.0, fill=TEAL_PALE, stroke=TEAL, width=0.28, radius=0.9)
    d.rect(cx - 1.1, fz + 762 * s, 2.2, 0.95, fill=TEAL, stroke=None, width=0)
    # pedestal
    def pt(dx_mm, h_mm):
        return (cx + dx_mm * s, fz + h_mm * s)
    ops = [('M', *pt(-170, 419)), ('C', *pt(-183, 424), *pt(-183, 386), *pt(-167, 340)),
           ('C', *pt(-142, 292), *pt(-105, 250), *pt(-96, 175)),
           ('C', *pt(-92, 110), *pt(-84, 56), *pt(-83, 15)),
           ('C', *pt(-83, 4), *pt(-74, 0), *pt(-60, 0)),
           ('L', *pt(60, 0)),
           ('C', *pt(74, 0), *pt(83, 4), *pt(83, 15)),
           ('C', *pt(84, 56), *pt(92, 110), *pt(96, 175)),
           ('C', *pt(105, 250), *pt(142, 292), *pt(167, 340)),
           ('C', *pt(183, 386), *pt(183, 424), *pt(170, 419)),
           ('Z',)]
    d.path(ops, fill=CERAMIC, stroke=INK_SOFT, width=0.42)
    # closed lid, front rim ellipse
    d.ellipse(cx, fz + 419 * s, 170 * s, 19 * s, fill=HexColor('#EEF7F4'), stroke=INK_SOFT, width=0.35)
    d.ellipse(cx, fz + 420 * s, 129 * s, 12 * s, fill=None, stroke=WALL_LIGHT, width=0.24)
    # soft ceramic shading arcs
    d.path([('M', *pt(-139, 310)), ('C', *pt(-116, 285), *pt(-96, 236), *pt(-87, 190))],
           fill=None, stroke=HexColor('#B7D0CC'), width=0.25)
    d.path([('M', *pt(139, 310)), ('C', *pt(116, 285), *pt(96, 236), *pt(87, 190))],
           fill=None, stroke=HexColor('#B7D0CC'), width=0.25)

    # basin and mirror on the right
    bcx = x0 + P.BASIN_U * s
    bw = P.BASIN_W * s
    by = y0 + P.BASIN_TOP_ABOVE_FLOOR * s
    # small semicircular wall basin
    d.path([('M', bcx - bw / 2, by), ('L', bcx - bw / 2, by - 1.2),
            ('C', bcx - bw / 2, by - 9.8, bcx - bw * 0.30, by - 12.0, bcx, by - 12.0),
            ('C', bcx + bw * 0.30, by - 12.0, bcx + bw / 2, by - 9.8, bcx + bw / 2, by - 1.2),
            ('L', bcx + bw / 2, by), ('Z',)], fill=CERAMIC, stroke=INK_SOFT, width=0.4)
    d.ellipse(bcx, by - 1.6, bw * 0.40, 2.2, fill=TEAL_MIST, stroke=WALL_LIGHT, width=0.3)
    # mixer tap on wall above the basin
    d.rect(bcx - 1.25, by + 1.0, 2.5, 10.5, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.26, radius=0.7)
    d.line(bcx, by + 11.0, bcx, by + 15.2, color=STEEL, width=1.4, cap=1)
    d.line(bcx, by + 15.2, bcx + 1.0, by + 12.6, color=INK, width=1.4, cap=1)
    d.rect(bcx + 3.8, by + 7.0, 2.1, 9.0, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.22, radius=0.6)
    d.line(bcx + 4.8, by + 14.7, bcx + 8.0, by + 15.8, color=STEEL, width=1.0, cap=1)
    # mirror
    mw, mh = 280 * s, 700 * s
    mb = y0 + 1120 * s
    d.rect(bcx - mw / 2, mb, mw, mh, fill=HexColor('#D9EAF0'), stroke=HexColor('#537580'), width=0.42, radius=1.7)
    d.rect(bcx - mw / 2 + 0.9, mb + 0.9, mw - 1.8, mh - 1.8, fill=None, stroke=PAPER, width=0.28, radius=1.2)
    # two diagonal reflection strokes
    d.line(bcx - 8.6, mb + 9.0, bcx - 1.8, mb + 36.0, color=PAPER, width=0.9, alpha=0.8, cap=1)
    d.line(bcx - 4.0, mb + 7.5, bcx + 3.2, mb + 33.0, color=PAPER, width=0.42, alpha=0.8, cap=1)
    # small soap dish with dispenser on the wall between basin and mirror
    d.circle(bcx + 25.0, by + 17.5, 1.35, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.22)
    d.rect(bcx + 25.0 - 1.0, by + 17.5, 2.0, 4.2, fill=HexColor('#DCE9E5'), stroke=INK_SOFT, width=0.22, radius=0.55)
    # paper holder on the left of the toilet, at seated-hand height
    hx, hy = x0 + 15.0, y0 + 690 * s
    d.rect(hx - 5.5, hy - 3.0, 11.0, 6.0, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.3, radius=1.1)
    d.rect(hx - 4.3, hy - 4.2, 8.6, 8.4, fill=CERAMIC, stroke=WALL_LIGHT, width=0.25, radius=1.5)
    d.circle(hx - 2.5, hy, 0.8, fill=WALL_LIGHT, stroke=None, width=0)
    # coat hook
    hx2, hy2 = x0 + 15.0, y0 + 1370 * s
    d.circle(hx2, hy2, 1.9, fill=STEEL_LIGHT, stroke=INK_SOFT, width=0.3)
    d.line(hx2, hy2, hx2 + 3.0, hy2 + 2.8, color=INK_SOFT, width=1.0, cap=1)
    # base line / floor junction
    d.line(x0, y0, x0 + W, y0, color=INK, width=0.6)
    # left and right lining returns, suggesting wall thickness/cove
    d.line(x0 - 0.6, y0, x0 - 0.6, y0 + H, color=TEAL_DARK, width=0.6)
    d.line(x0 + W + 0.6, y0, x0 + W + 0.6, y0 + H, color=TEAL_DARK, width=0.6)

    # a few direct labels in the free wall field
    d.text(x0 + W / 2, y0 + H - 22.5, 'зеркало 280 × 700', font='arial', size=1.85, color=GREY, anchor='middle')
    d.text(gx + 6.5, gy - 2.8, 'вытяжная решётка', font='arial', size=1.85, color=GREY, anchor='middle')
    d.text(hx + 6.5, hy + 1.0, 'держатель бумаги', font='arial', size=1.8, color=GREY)
    d.text(hx2 + 4.8, hy2 + 2.0, 'крючок', font='arial', size=1.8, color=GREY)
    d.text(bcx, y0 + 19.0, 'СМЕСИТЕЛЬ', font='arialb', size=1.85, color=GREY, anchor='middle')
    d.text(bcx, y0 + 15.6, 'и умывальник', font='arial', size=1.8, color=GREY, anchor='middle')


def sheet_03(d: Drawing):
    frame(d)
    header(d, 'ТУАЛЕТНЫЙ ПРИЦЕП ТП-4208  ·  ТИПОВАЯ КАБИНА № 2', 'ТЕХНИЧЕСКОЕ ПРЕДЛОЖЕНИЕ   ·   ЛИСТ 03 / 04')
    ix, iy, s = 92.0, 171.0, 0.2
    caption(d, ix, 384.0, 'ПЛАН ТИПОВОЙ КАБИНЫ', 'масштаб 1 : 5 · разрез на отм. +1,500 · дверь открыта наружу на 90°',
            num='5')
    draw_cabin_plan_detail(d, ix, iy, s)

    # interior view in the middle-right
    x0, y0, si = 348.0, 105.0, 0.1
    caption(d, x0, 342.0, 'ИНТЕРЬЕР КАБИНЫ', 'вид изнутри на центральную перегородку · масштаб 1 : 10', num='6')
    draw_cabin_interior(d, x0, y0, si)
    # height dimension to the right of the interior view
    d.dim_v(x0 + P.CLEAR_W * si + 8.5, y0, y0 + P.INT_H * si, '2150', ext_x1=x0 + P.CLEAR_W * si,
            ext_x2=x0 + P.CLEAR_W * si, size=3.05, text_offset=-1.15)
    d.text(x0, 88.0, 'Внутренняя высота от чистого пола +750 мм', font='arial', size=2.35, color=GREY)
    d.text(x0, 83.8, 'до подшивки потолка +2900 мм. Дверь условно не показана.', font='arial', size=2.35, color=GREY)

    # right-hand schedule
    xp, right = 462.0, 580.0
    y = 376.0
    small_heading(d, xp, y, 'КОМПЛЕКТАЦИЯ ОДНОЙ КАБИНЫ', size=2.95)
    rows = [
        ['№', 'НАИМЕНОВАНИЕ', 'В каб.', 'Всего'],
        ['1', 'Унитаз компактный напольный, 360 × 600 × 800', '1', '8'],
        ['2', 'Умывальник 230 × 200, верх +800 от пола', '1', '8'],
        ['3', 'Смеситель однорычажный, хром', '1', '8'],
        ['4', 'Дверь наружная 650 × 2000, Д1', '1', '8'],
        ['5', 'Трап сливной Ø 80 с сухим затвором', '1', '8'],
        ['6', 'Светильник светодиодный 12 В, IP44', '1', '8'],
        ['7', 'Решётка вытяжной вентиляции', '1', '8'],
        ['8', 'Держатель бумаги, крючок', '1 к-т', '8'],
        ['9', 'Зеркало влагостойкое 280 × 700', '1', '8'],
        ['10', 'Дозатор жидкого мыла', '1', '8'],
    ]
    bottom = table(d, xp, y - 3.1, [7.0, 80.0, 15.0, 16.0], rows, row_h=6.65, size=2.3,
                   header_size=2.05, aligns=['middle', 'start', 'middle', 'middle'])
    # note: long names will shrink automatically in the table helper
    y2 = bottom - 9.0
    small_heading(d, xp, y2, 'ОТДЕЛКА И ТРЕБОВАНИЯ', size=2.95)
    reqs = [
        'Стены — влагостойкие моющиеся панели; стыки герметизировать санитарным силиконом.',
        'Пол — нескользящее покрытие ПВХ с подъёмом на стены не менее 100 мм; уклон к трапу 1–2 %.',
        'Все приборы и арматура — для мобильных санитарных модулей; крепление к несущим элементам каркаса.',
        'Вентиляция — механическая вытяжка из каждой кабины; приток через жалюзийную решётку двери.',
        'Электробезопасность — разделительный трансформатор 230/12 В, УЗО 30 мА, IP ≥ 44 во влажных зонах.',
        'Габариты приборов — по паспортам выбранных моделей; привязка уточняется при рабочем проектировании.',
    ]
    yy = y2 - 5.0
    for i, r in enumerate(reqs, 1):
        d.text(xp, yy, f'{i:02d}', font='arialb', size=2.35, color=TEAL_DARK)
        yy = d.paragraph(xp + 6.0, yy, r, font='arial', size=2.55, leading=3.42, max_width=112.0) - 1.0

    # compact caution card in the clear area to the right of the door swing
    cx0, cy0, cw, ch = 258.5, 68.0, 84.0, 22.0
    d.rect(cx0, cy0, cw, ch, fill=HexColor('#FFF6E5'), stroke=AMBER, width=0.32, radius=1.7)
    d.text(cx0 + 2.6, cy0 + ch - 3.9, 'ЭРГОНОМИЧЕСКОЕ ОГРАНИЧЕНИЕ', font='arialb', size=2.25,
           color=HexColor('#7B5310'))
    d.paragraph(cx0 + 2.6, cy0 + ch - 8.3,
                'Кабина 945 × 930 мм предельно компактна. До изготовления обязательна проверка на полноразмерном макете; для комфорта или доступности МГН габарит увеличить.',
                font='arial', size=2.2, leading=2.95, max_width=cw - 5.2, color=INK_SOFT)

    title_block(d, sheet_no=3, total=4, scale='1:5; 1:10', sheet_name='Типовая кабина. План и оборудование')


# ====================================================================== sheet 4 — water & waste schematic

def _pipe(d: Drawing, pts, *, color, width=0.82, dash=None, cap=1):
    d.polyline(list(pts), color=color, width=width, dash=dash, close=False, join=1)
    # round line caps make elbows soft: draw small discs at vertices
    for (x, y) in pts[1:-1]:
        d.circle(x, y, width / 2, fill=color, stroke=None, width=0)
    if cap == 1:
        for (x, y) in (pts[0], pts[-1]):
            d.circle(x, y, width / 2, fill=color, stroke=None, width=0)


def _flow_arrow(d: Drawing, x, y, direction, color, *, l=2.35, w=1.35):
    # direction: 'R', 'L', 'U', 'D'
    if direction == 'R':
        pts = [(x + l / 2, y), (x - l / 2, y + w / 2), (x - l / 2, y - w / 2)]
    elif direction == 'L':
        pts = [(x - l / 2, y), (x + l / 2, y + w / 2), (x + l / 2, y - w / 2)]
    elif direction == 'U':
        pts = [(x, y + l / 2), (x + w / 2, y - l / 2), (x - w / 2, y - l / 2)]
    else:
        pts = [(x, y - l / 2), (x + w / 2, y + l / 2), (x - w / 2, y + l / 2)]
    d.polygon(pts, fill=color, stroke=None, width=0)


def _valve_h(d: Drawing, x, y, color, s=2.6, *, label=None, label_y=None, label_size=2.1):
    # opposing triangles, open centre line remains visible through a white underlay
    d.rect(x - s - 0.4, y - 1.7, 2 * s + 0.8, 3.4, fill=PAPER, stroke=None, width=0)
    d.polygon([(x - s, y - 1.45), (x - s, y + 1.45), (x, y)], fill=PAPER, stroke=color, width=0.38)
    d.polygon([(x + s, y - 1.45), (x + s, y + 1.45), (x, y)], fill=PAPER, stroke=color, width=0.38)
    d.line(x + 0.4, y, x + 3.2, y + 2.0, color=color, width=0.55, cap=1)
    if label:
        d.text(x, label_y if label_y is not None else y + 4.1, label, font='arialb', size=label_size, color=color, anchor='middle')


def _valve_v(d: Drawing, x, y, color, s=2.5, *, label=None):
    d.rect(x - 1.7, y - s - 0.4, 3.4, 2 * s + 0.8, fill=PAPER, stroke=None, width=0)
    d.polygon([(x - 1.45, y - s), (x + 1.45, y - s), (x, y)], fill=PAPER, stroke=color, width=0.38)
    d.polygon([(x - 1.45, y + s), (x + 1.45, y + s), (x, y)], fill=PAPER, stroke=color, width=0.38)
    if label:
        d.text(x + 4.0, y + 0.3, label, font='arialb', size=2.05, color=color)


def _tank_block(d: Drawing, x, y, w, h, title, lines, *, stroke, fill, title_size=2.6, line_size=2.25):
    d.rect(x, y, w, h, fill=fill, stroke=stroke, width=0.55, radius=3.2)
    d.rect(x + 1.25, y + 1.25, w - 2.5, h - 2.5, fill=None, stroke=PAPER, width=0.33, radius=2.2)
    d.text(x + w / 2, y + h - 8.2, title, font='gostb', size=title_size, color=stroke, anchor='middle', max_width=w - 4)
    yy = y + h - 14.0
    for ln in lines:
        d.text(x + w / 2, yy, ln, font='arial', size=line_size, color=INK_SOFT, anchor='middle', max_width=w - 4)
        yy -= 3.8


def sheet_04(d: Drawing):
    frame(d)
    header(d, 'ТУАЛЕТНЫЙ ПРИЦЕП ТП-4208  ·  ВОДОСНАБЖЕНИЕ И ВОДООТВЕДЕНИЕ',
           'ТЕХНИЧЕСКОЕ ПРЕДЛОЖЕНИЕ   ·   ЛИСТ 04 / 04')
    caption(d, 33.0, 384.0, 'ПРИНЦИПИАЛЬНАЯ СХЕМА ВК-01',
            'без масштаба · вариант с вакуумным сбором стоков · расходные характеристики уточняются при подборе', num='7')

    BLUE_PIPE = HexColor('#1975A8')
    BROWN_PIPE = HexColor('#995D2D')
    VAC = HexColor('#0B7C76')
    WIRE = HexColor('#C58A21')

    # ---------------------------------------------------------------- fresh-water train
    _tank_block(d, 38, 326, 64, 46, 'БАК ПРЕСНОЙ ВОДЫ', ['V = 250 л (номинал)', 'полиэтилен пищевой'], stroke=BLUE_PIPE, fill=BLUE_LIGHT, title_size=2.55, line_size=2.2)
    # water-level wavy symbol inside the tank
    d.path([('M', 44, 337.5), ('C', 50, 340.4, 56, 334.2, 63, 337.2), ('C', 70, 340.2, 76, 334.5, 82, 337.1),
            ('C', 87, 339.2, 92, 336.0, 97, 337.4)], fill=None, stroke=BLUE_PIPE, width=0.36)
    d.text(70, 331.3, 'заливная горловина Ø 50', font='arial', size=1.95, color=BLUE, anchor='middle')
    # tank vent & drain at filling neck (shown small)
    _pipe(d, [(100, 350), (106, 350)], color=BLUE_PIPE, width=1.05)
    _valve_h(d, 111.0, 350.0, BLUE_PIPE, s=2.2, label='V1', label_y=354.3, label_size=2.05)
    _pipe(d, [(114, 350), (153, 350)], color=BLUE_PIPE, width=1.05)
    # prefilter
    d.rect(122, 338, 26, 24, fill=BLUE_LIGHT, stroke=BLUE_PIPE, width=0.45, radius=2.1)
    d.text(135, 350.2, 'ФИЛЬТР', font='arialb', size=2.15, color=BLUE, anchor='middle')
    d.text(135, 345.7, '50 мкм', font='arial', size=2.05, color=INK_SOFT, anchor='middle')
    d.line(125, 340.0, 145, 360.0, color=BLUE, width=0.2, alpha=0.45)
    d.line(131, 340.0, 148, 357.0, color=BLUE, width=0.2, alpha=0.45)
    # pump
    pcx, pcy, pr = 169.0, 350.0, 10.5
    d.circle(pcx, pcy, pr, fill=PAPER, stroke=BLUE_PIPE, width=0.55)
    d.polygon([(pcx - 3.6, pcy - 4.8), (pcx - 3.6, pcy + 4.8), (pcx + 4.9, pcy)], fill=BLUE, stroke=None, width=0)
    d.text(pcx, pcy - 14.6, 'НАСОС', font='arialb', size=2.05, color=BLUE, anchor='middle')
    d.text(pcx, pcy - 18.1, 'мембранный 12 В', font='arial', size=2.0, color=GREY, anchor='middle')
    # pipe
    _pipe(d, [(179.5, 350), (191, 350)], color=BLUE_PIPE, width=1.05)
    # accumulator
    ax, ay, aw, ah = 191.0, 333.0, 28.0, 34.0
    d.rect(ax, ay, aw, ah, fill=BLUE_LIGHT, stroke=BLUE_PIPE, width=0.5, radius=4.0)
    d.line(ax + 1.6, ay + 15.5, ax + aw - 1.6, ay + 15.5, color=BLUE, width=0.3)
    BLUE_DARK = HexColor('#0D5477')
    d.text(ax + aw / 2, ay + 23.5, 'ГА', font='gostb', size=3.2, color=BLUE_DARK, anchor='middle')
    d.text(ax + aw / 2, ay + 7.1, '2 л', font='arialb', size=2.35, color=BLUE, anchor='middle')
    # pressure switch / gauge symbol on accumulator top
    d.circle(ax + aw - 5.0, ay + ah + 3.2, 2.6, fill=PAPER, stroke=BLUE_PIPE, width=0.38)
    d.text(ax + aw - 5.0, ay + ah + 2.35, 'P', font='arialb', size=2.1, color=BLUE)
    d.line(ax + aw - 5.0, ay + ah, ax + aw - 5.0, ay + ah + 0.7, color=BLUE_PIPE, width=0.42)
    d.text(ax + aw - 5.0, ay + ah + 7.7, 'реле давления', font='arial', size=1.9, color=GREY, anchor='middle')
    # pump outlet manifold down to distribution rail
    _pipe(d, [(219, 350), (238, 350), (238, 318)], color=BLUE_PIPE, width=1.05)
    # rail and column taps
    col_c = [185.0, 250.0, 315.0, 380.0]
    rowB_y, rowA_y = 278.0, 210.0
    box_w, box_h = 48.0, 32.0
    rail_y = 318.0
    blue_riser_x = [c - 30.0 for c in col_c]
    _pipe(d, [(blue_riser_x[0], rail_y), (blue_riser_x[-1], rail_y)], color=BLUE_PIPE, width=1.1)
    d.text(303.0, 307.4, 'КОЛЛЕКТОР ХОЛОДНОЙ ВОДЫ', font='arialb', size=2.02, color=BLUE, anchor='middle')
    for i, c in enumerate(col_c):
        xr = blue_riser_x[i]
        _pipe(d, [(xr, rail_y), (xr, rowA_y), (c - box_w / 2, rowA_y)], color=BLUE_PIPE, width=0.72)
        _pipe(d, [(xr, rowB_y), (c - box_w / 2, rowB_y)], color=BLUE_PIPE, width=0.72)
        d.circle(xr, rail_y, 1.05, fill=BLUE, stroke=PAPER, width=0.22)
        _flow_arrow(d, c - box_w / 2 - 2.0, rowA_y, 'R', BLUE, l=1.9, w=1.15)
        _flow_arrow(d, c - box_w / 2 - 2.0, rowB_y, 'R', BLUE, l=1.9, w=1.15)
    # direction arrows on supply rail / outlet
    _flow_arrow(d, 270, rail_y, 'R', BLUE)
    _flow_arrow(d, 335, rail_y, 'L', BLUE)
    _flow_arrow(d, 238, 331, 'D', BLUE)

    # ---------------------------------------------------------------- cubicle loads in 2 x 4 ladder
    fixtures = []
    for bay, c in enumerate(col_c):
        for row, yy in ((1, rowB_y), (0, rowA_y)):
            n = P.cabin_number(row, bay)
            fixtures.append((n, c, yy))
            stroke = TEAL if row == 0 else HexColor('#564482')
            fill = TEAL_MIST if row == 0 else HexColor('#F0EFF8')
            box_x, box_y = c - box_w / 2, yy - box_h / 2
            d.rect(box_x, box_y, box_w, box_h, fill=fill, stroke=stroke, width=0.45, radius=2.7)
            # small port dots
            d.circle(box_x, yy, 1.05, fill=BLUE, stroke=PAPER, width=0.2)
            d.circle(box_x + box_w, yy, 1.05, fill=BROWN_PIPE, stroke=PAPER, width=0.2)
            d.text(c, yy + 5.5, f'КАБИНА {n:02d}', font='gostb', size=2.85, color=stroke, anchor='middle')
            d.text(c, yy - 0.2, 'WC + умывальник', font='arialb', size=2.3, color=INK, anchor='middle')
            d.text(c, yy - 5.5, 'кран смыва · смеситель', font='arial', size=1.95, color=GREY, anchor='middle')
            d.text(c, yy - 10.0, 'трап пола  Ø 80', font='arial', size=1.85, color=GREY, anchor='middle')
    # ---------------------------------------------------------------- waste / vacuum collector
    waste_rail_y = 149.0
    for bay, c in enumerate(col_c):
        xw = c + 30.0
        stroke = BROWN_PIPE
        _pipe(d, [(c + box_w / 2, rowB_y), (xw, rowB_y), (xw, waste_rail_y)], color=BROWN_PIPE, width=0.85)
        _pipe(d, [(c + box_w / 2, rowA_y), (xw, rowA_y)], color=BROWN_PIPE, width=0.85)
        d.circle(xw, rowA_y, 0.92, fill=BROWN_PIPE, stroke=None, width=0)
        _flow_arrow(d, xw, rowA_y - 15.0, 'D', BROWN, l=1.9, w=1.15)
    # collector rail from the last (rightmost) riser to the waste tank; arrow shows flow toward tank
    _pipe(d, [(col_c[-1] + 30.0, waste_rail_y), (118.0, waste_rail_y)], color=BROWN_PIPE, width=1.15)
    _flow_arrow(d, 295, waste_rail_y, 'L', BROWN)
    _flow_arrow(d, 180, waste_rail_y, 'L', BROWN)
    d.text(303.0, 152.5, 'ВАКУУМНЫЙ КОЛЛЕКТОР СТОКОВ', font='arialb', size=2.02, color=BROWN, anchor='middle')

    # ---------------------------------------------------------------- waste tank, vacuum station, drain
    _tank_block(d, 38, 112, 80, 46, 'БАК СТОКОВ', ['V = 400 л (номинал)', 'герметичный, с датчиком'], stroke=BROWN_PIPE, fill=BROWN_LIGHT, title_size=2.65, line_size=2.2)
    # rubber-like inner outline already added; level gauge strip on tank right lower
    d.rect(105.5, 119.0, 3.2, 18.0, fill=PAPER, stroke=BROWN, width=0.26, radius=0.9)
    for k in range(4):
        d.line(106.3, 122.0 + k * 3.6, 108.0, 122.0 + k * 3.6, color=BROWN, width=0.22)
    d.text(103.0, 116.3, 'LI', font='arialb', size=1.85, color=BROWN, anchor='middle')
    # vacuum station below right of tank (teal), linked to vapour space on tank top
    vs_x, vs_y, vs_w, vs_h = 126.0, 113.5, 78.0, 33.0
    _trim = HexColor('#D8F0EB')
    d.rect(vs_x, vs_y, vs_w, vs_h, fill=_trim, stroke=VAC, width=0.48, radius=2.8)
    d.text(vs_x + vs_w / 2, vs_y + 21.3, 'ВАКУУМНАЯ СТАНЦИЯ', font='arialb', size=2.35, color=TEAL_DARK, anchor='middle')
    d.text(vs_x + vs_w / 2, vs_y + 16.4, 'насос · реле · влагоотделитель', font='arial', size=1.95, color=INK_SOFT, anchor='middle')
    d.text(vs_x + vs_w / 2, vs_y + 11.5, 'производительность — по подбору', font='arial', size=1.9, color=GREY, anchor='middle')
    # teal vacuum line from tank vapour space to station
    _pipe(d, [(94, 158), (94, 167), (160, 167), (160, 146.5)], color=VAC, width=0.82)
    d.circle(94, 158, 1.0, fill=VAC, stroke=PAPER, width=0.2)
    _flow_arrow(d, 129, 167, 'L', VAC, l=2.0, w=1.2)
    # pump/exhaust symbol inside the station: small fan disc
    d.circle(vs_x + vs_w - 9.0, vs_y + 10.0, 3.7, fill=PAPER, stroke=VAC, width=0.35)
    d.line(vs_x + vs_w - 11.5, vs_y + 7.5, vs_x + vs_w - 6.5, vs_y + 12.5, color=VAC, width=0.3)
    d.line(vs_x + vs_w - 11.5, vs_y + 12.5, vs_x + vs_w - 6.5, vs_y + 7.5, color=VAC, width=0.3)
    # exhaust arrow to atmosphere (simply upward from station right)
    _pipe(d, [(vs_x + vs_w, vs_y + vs_h - 4.0), (212.0, vs_y + vs_h - 4.0), (212.0, 180.0)], color=VAC, width=0.62)
    _flow_arrow(d, 212.0, 183.0, 'U', VAC, l=2.2, w=1.3)
    d.text(209.5, 174.0, 'вытяжка', font='arial', size=1.9, color=VAC, anchor='end')
    d.text(209.5, 170.2, 'в фильтр', font='arial', size=1.9, color=VAC, anchor='end')
    # tank discharge: bottom outlet, ball valve, arrow down to pump-out
    _pipe(d, [(68.0, 112.0), (68.0, 100.0)], color=BROWN_PIPE, width=1.0)
    _valve_v(d, 68.0, 105.4, BROWN_PIPE, s=2.3)
    _flow_arrow(d, 68.0, 93.5, 'D', BROWN, l=2.3, w=1.3)
    d.text(73.0, 101.3, 'V2 · слив DN 80', font='arialb', size=2.05, color=BROWN)
    d.text(73.0, 96.0, 'к ассенизаторской машине', font='arial', size=2.0, color=GREY)
    # fresh tank drain is deliberately not shown as a public drain: small capped service outlet
    d.text(38.0, 318.6, 'Заправка — только питьевая вода. Слив — в сертифицированный приёмный пункт.', font='arial', size=2.05, color=GREY)

    # ---------------------------------------------------------------- right column: legend + notes
    xp, rw = 438.0, 141.0
    ytop = 378.0
    small_heading(d, xp, ytop, 'УСЛОВНЫЕ ОБОЗНАЧЕНИЯ', size=3.0)
    legend = [
        ('blue', 'вода под давлением (питьевая)'),
        ('brown', 'стоки / вакуумный сбор'),
        ('teal', 'вакуум, воздух, вытяжка'),
        ('valve', 'шаровый кран / запорный орган'),
        ('pump', 'насос / вакуумная станция'),
    ]
    yy = ytop - 7.0
    for kind, label in legend:
        if kind == 'blue':
            d.line(xp, yy + 1.0, xp + 14, yy + 1.0, color=BLUE_PIPE, width=1.05, cap=1)
            _flow_arrow(d, xp + 8, yy + 1.0, 'R', BLUE, l=1.8, w=1.05)
        elif kind == 'brown':
            d.line(xp, yy + 1.0, xp + 14, yy + 1.0, color=BROWN_PIPE, width=1.05, cap=1)
            _flow_arrow(d, xp + 8, yy + 1.0, 'R', BROWN, l=1.8, w=1.05)
        elif kind == 'teal':
            d.line(xp, yy + 1.0, xp + 14, yy + 1.0, color=VAC, width=0.8, cap=1)
            d.line(xp + 5.0, yy + 1.0, xp + 9.0, yy + 1.0, color=PAPER, width=0.35, cap=0)
        elif kind == 'valve':
            _valve_h(d, xp + 7.0, yy + 1.2, BLUE_PIPE, s=2.05)
        elif kind == 'pump':
            d.circle(xp + 7.0, yy + 1.0, 3.4, fill=PAPER, stroke=BLUE_PIPE, width=0.36)
            d.polygon([(xp + 5.2, yy - 0.4), (xp + 5.2, yy + 2.4), (xp + 9.0, yy + 1.0)], fill=BLUE, stroke=None, width=0)
        d.text(xp + 19.0, yy - 0.2, label, font='arial', size=2.5, color=INK)
        yy -= 6.4

    y = yy - 3.6
    small_heading(d, xp, y, 'ПАРАМЕТРЫ СИСТЕМЫ', size=3.0)
    y -= 3.2
    rows = [
        ['КОНТУР', 'РЕШЕНИЕ'],
        ['Пресная вода', 'бак 250 л → фильтр → насос 12 В → ГА 2 л → 16 точек'],
        ['Потребители', '8 унитазов + 8 смесителей умывальников'],
        ['Стоки', '8 кабин → вакуумный коллектор → бак 400 л'],
        ['Слив', 'кран DN 80 на задней сервисной панели'],
        ['Питание', '12 В пост. ток; ввод 230 В через УЗО 30 мА'],
        ['Вентиляция', '8 решёток → 2 канальных вентилятора → выхлоп'],
    ]
    yb = table(d, xp, y, [29.0, 112.0], rows, row_h=7.7, size=2.22, header_size=2.05)

    yn = yb - 10.0
    small_heading(d, xp, yn, 'ПРИМЕЧАНИЯ К СХЕМЕ', size=3.0)
    notes = [
        'Схема принципиальная, без масштаба и без трассировки труб. Диаметры, уклоны, потери давления и подбор оборудования — на стадии рабочей документации.',
        'Принята концепция с вакуумным сбором стоков. Тип станции, клапанов и приборов уточняется по каталогам изготовителя; возможна замена на насосную схему.',
        'Пресная вода: бак пищевого назначения 250 л, заправка через горловину с сеткой, защита насоса от сухого хода. Горячее водоснабжение в базовый объём не входит.',
        'Стоки: единый герметичный бак 400 л. Датчики уровня с сигнализацией 80 % и 95 %; при высоком уровне — блокировка смыва. Слив — только в ассенизаторскую машину или приёмный пункт.',
        'Вентиляция кабин — механическая вытяжная, раздельная по рядам; приток через жалюзийные решётки дверей. Обратные клапаны исключают переток запахов.',
        'Материалы: для питьевой воды — пищевые полимеры; для стоков — коррозионностойкие материалы. Для зимней эксплуатации — утепление, обогрев баков и трубопроводов, консервация по инструкции.',
    ]
    yy = yn - 5.0
    for i, note in enumerate(notes, 1):
        d.text(xp, yy, f'{i:02d}', font='arialb', size=2.25, color=TEAL_DARK)
        yy = d.paragraph(xp + 6.0, yy, note, font='arial', size=2.5, leading=3.38, max_width=rw - 6.0) - 1.0
    # diagram caption strip bottom-left
    d.rect(34.0, 72.0, 335.0, 10.2, fill=TEAL_MIST, stroke=TEAL, width=0.3, radius=1.6)
    d.text(37.0, 77.4, 'СОСТАВ:', font='arialb', size=2.35, color=TEAL_DARK)
    d.text(55.0, 77.4, '8 WC · 8 умывальников · бак воды 250 л · бак стоков 400 л · вакуумная станция · насос 12 В · подогрев (опция).',
           font='arial', size=2.35, color=INK_SOFT, max_width=308.0)

    title_block(d, sheet_no=4, total=4, scale='без масштаба', sheet_name='Водоснабжение и водоотведение. Схема')


# ====================================================================== sheet 1

def sheet_01(d: Drawing, hero_image: Path | None = None):
    frame(d)
    header(d, 'ТУАЛЕТНЫЙ ПРИЦЕП ТП-4208  ·  ОБЩИЙ ВИД И КОМПОНОВКА', 'ТЕХНИЧЕСКОЕ ПРЕДЛОЖЕНИЕ   ·   ЛИСТ 01 / 04')
    ox, oy, s = 64.0, 224.0, 0.05
    caption(d, ox, 362.3, 'ПЛАН РАЗМЕЩЕНИЯ КАБИН', 'кровля снята условно · двери показаны открытыми на 90° · разрез на отм. +1,500',
            num='1')
    draw_overview_plan(d, ox, oy, s)

    # ---------------- right-hand information panel
    xp = 342.0
    right = 580.0
    yy = 378.0
    small_heading(d, xp, yy, 'ОСНОВНЫЕ ПАРАМЕТРЫ', size=3.15)
    yy -= 3.3
    rows = [
        ('ПАРАМЕТР', 'ЗНАЧЕНИЕ'),
        ('Габарит кузова Д × Ш × В', '4000 × 2000 × 3000 мм'),
        ('Полная длина с дышлом', '5220 мм'),
        ('Кабины', '8 шт. · 2 ряда × 4'),
        ('Размер кабины в свету', '945 × 930 × 2150 мм'),
        ('Двери / приборы', '8 наружных дверей · 8 WC + 8 умывальников'),
        ('Накопительные баки', 'вода 250 л · стоки 400 л'),
        ('Ходовая часть', 'тандем · 185/65 R14C'),
        ('Масса*', 'снаряжённая ≈ 1600 кг · полная ≈ 2900 кг'),
    ]
    bottom_table = table(d, xp, yy, [73.0, 165.0], rows, row_h=6.55, size=2.55, header_size=2.15)
    # fix an accidental label in the mass table: handled in source constants, not at runtime

    # key composition callout strip
    yk = bottom_table - 12.0
    small_heading(d, xp, yk, 'КОМПОНОВОЧНАЯ СХЕМА', size=3.05)
    yk -= 4.5
    # two row ribbons: A (1-4) and B (5-8), drawn as small vector diagram
    strip_x = xp + 17.5
    bw = 50.0
    for row in range(2):
        ry = yk - 11.0 - row * 14.5
        d.text(xp + 1.0, ry + 4.8, 'Ряд А' if row == 0 else 'Ряд Б', font='arialb',
               size=2.2, color=TEAL_DARK if row == 0 else HexColor('#514078'))
        for bay in range(4):
            n = P.cabin_number(row, bay)
            xx = strip_x + bay * (bw + 1.5)
            d.rect(xx, ry, bw, 11.2, fill=TEAL_MIST if row == 0 else HexColor('#F1EFF8'),
                   stroke=TEAL if row == 0 else HexColor('#6D5D98'), width=0.32, radius=1.2)
            d.text(xx + 2.1, ry + 6.9, f'{n:02d}', font='gostb', size=3.0,
                   color=TEAL_DARK if row == 0 else HexColor('#514078'))
            d.text(xx + 2.1, ry + 3.0, f'кабина {n} · дверь Д{n}', font='arial', size=1.9,
                   color=INK_SOFT, max_width=bw - 3.0)
    # (the corridor-less double-row concept is also explicit in note 3)

    # preliminary status card
    ycard = yk - 46.0
    d.rect(xp, ycard - 26.0, 238.0, 25.0, fill=HexColor('#FFF6E5'), stroke=AMBER, width=0.35, radius=2.2)
    d.text(xp + 3.2, ycard - 4.1, 'ПРЕДВАРИТЕЛЬНО · ТЕХНИЧЕСКОЕ ПРЕДЛОЖЕНИЕ', font='arialb', size=2.55, color=HexColor('#7B5310'))
    txt = ('Компоновка форсированно плотная: каждая кабина имеет только наружный вход. '
           'Перед изготовлением обязательны проверка эргономики, расчёт несущих систем и экспертиза требований ТР ТС.')
    d.paragraph(xp + 3.2, ycard - 9.1, txt, font='arial', size=2.55, leading=3.5, max_width=231.0, color=INK_SOFT)

    # CAD-derived exterior illustration, supplementary to the dimensioned views above
    if hero_image is not None and Path(hero_image).exists():
        iw = 169.0
        ih = iw * 1400.0 / 2400.0
        ix = xp + (238.0 - iw) / 2.0
        iy = (ycard - 26.0) - 15.0 - ih
        d.image(hero_image, ix, iy, iw, ih)
        d.text(xp + 119.0, iy - 6.3, 'ОБЪЁМНАЯ МОДЕЛЬ · НАРУЖНЫЙ ВИД (СПРАВОЧНО)', font='arialb', size=2.6,
               color=TEAL_DARK, anchor='middle')
        d.text(xp + 119.0, iy - 11.1, 'Показан фасад А; цвет, обшивка и оборудование — концептуальное решение.',
               font='arial', size=2.35, color=GREY, anchor='middle')

    # ---------------- notes above lower frame / left of title block
    yn = 143.0
    small_heading(d, 31.0, yn, 'ПРИМЕЧАНИЯ', size=3.05)
    notes = [
        'Чертёж — техническое предложение (эскизная компоновка), а не рабочая документация. Перед изготовлением выполнить расчёты прочности, устойчивости, тормозов и осей, а также подтвердить соответствие ТР ТС 018/2011.',
        'Габарит кузова 4000 × 2000 × 3000 мм; полная длина с дышлом 5220 мм. Колёсная база — тандем; шины 185/65 R14C. Параметры шасси уточнить по фактическим нагрузкам.',
        'Восемь изолированных кабин 2 × 4, вход только снаружи; общий тамбур или коридор не предусмотрен. Размер кабины в свету 945 × 930 × 2150 мм; дверь 650 × 2000 мм, наружного открывания.',
        'В каждой кабине: компактный унитаз, умывальник, смеситель, светильник, вытяжная решётка и сливной трап. Приборы и трубопроводы показаны условно; привязку вести по паспортам выбранных изделий.',
        'Глубина кабины 930 мм предельно мала. Обязательна эргономическая проверка на макете; для комфортной кабины или доступности МГН габарит необходимо увеличить.',
        'Масса ориентировочная: снаряжённая ≈ 1600 кг, полная ≈ 2900 кг (8 чел. × 80 кг + вода 250 л + стоки 400 л). Оси, тормоза, сцепное устройство и рама — по расчёту изготовителя.',
        'Наружная обшивка — сэндвич-панель; внутренние поверхности влагостойкие, моющиеся; пол нескользящий, с уклоном к трапу. Системы водоснабжения и водоотведения — см. лист 4. Окончательные материалы и комплектующие — по спецификации.',
    ]
    yy = yn - 5.1
    for i, note in enumerate(notes, 1):
        d.text(31.7, yy, f'{i}.', font='arialb', size=2.66, color=TEAL_DARK)
        yy = d.paragraph(36.0, yy, note, font='arial', size=2.66, leading=3.48, max_width=352.0) - 0.72
    d.text(31.0, 66.5, '* Масса и расходы воды — расчётно-ориентировочные; подлежат уточнению по спецификации и результатам испытаний.',
           font='arial', size=2.35, color=GREY)

    title_block(d, sheet_no=1, total=4, scale='1 : 20', sheet_name='Общий вид. План размещения кабин')


def build(output: Path, only: str | None = None):
    d = Drawing(output, title='ТП-4208 — туалетный прицеп на 8 кабин (техническое предложение)')
    hero = Path(__file__).resolve().parent.parent / 'assets' / 'preview_exterior_card.png'
    sheet_01(d, hero_image=hero)
    d.new_page()
    sheet_02(d)
    d.new_page()
    sheet_03(d)
    d.new_page()
    sheet_04(d)
    d.save()
    print(f'written {output}')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(Path(__file__).resolve().parent.parent / 'output' / 'TP-4208_draft.pdf'))
    ap.add_argument('--only', default=None)
    args = ap.parse_args()
    build(Path(args.out), args.only)
