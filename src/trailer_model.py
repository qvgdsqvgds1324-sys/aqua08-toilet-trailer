"""Reference 3D assembly TP-4208 (concept visualisation, not a fabrication solid).

Coordinates and all principal dimensions are imported from trailer_params.py (millimetres).
Run:  cad run src/trailer_model.py
"""
from __future__ import annotations

import math

import build123d as bd
from cad import model

import trailer_params as P


# Palette of the exterior / interior
COL_BODY = "#F2EEE2"
COL_ROOF = "#0B5F61"
COL_BELT = "#8FC3BB"
COL_DOOR = "#CDE5DE"
COL_DOOR_B = "#D6E7E2"
COL_HANDLE = "#273B43"
COL_CHASSIS = "#30454E"
COL_TYRE = "#1F292E"
COL_RIM = "#C4D0D2"
COL_HUB = "#425B65"
COL_FENDER = "#40545D"
COL_PARTITION = "#395660"
COL_FLOOR = "#DDE8E3"
COL_TOILET = "#FCFEFC"
COL_BASIN = "#F4FAF8"
COL_FRESH = "#78B9D4"
COL_WASTE = "#B48B63"
COL_TAP = "#8FA6AD"


@model
def toilet_trailer_tp4208():
    parts = []

    def add(shape, label: str, color: str):
        shape.label = label
        shape.color = color
        parts.append(shape)
        return shape

    def box(x0, x1, y0, y1, z0, z1, label, color):
        s = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)
        return add(s, label, color)

    def cyl_y(x, y, z, radius, height, label, color):
        s = bd.Pos(x, y, z) * bd.Rot(90, 0, 0) * bd.Cylinder(radius, height)
        return add(s, label, color)

    def cyl_z(x, y, z, radius, height, label, color):
        s = bd.Pos(x, y, z) * bd.Cylinder(radius, height)
        return add(s, label, color)

    def cyl_x(x, y, z, radius, height, label, color):
        s = bd.Pos(x, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(radius, height)
        return add(s, label, color)

    def beam(p1, p2, width, height, z_center, label, color):
        dx, dy = p2[0] - p1[0], p2[1] - p1[1]
        length = math.hypot(dx, dy)
        ang = math.degrees(math.atan2(dy, dx))
        s = (bd.Pos((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, z_center)
             * bd.Rot(0, 0, ang) * bd.Box(length, width, height))
        return add(s, label, color)

    # ------------------------------------------------------------------ floor, roof, envelope shell
    box(0, P.BODY_L, 0, P.BODY_W, P.BODY_BOTTOM_Z, P.FLOOR_TOP_Z, 'floor_sandwich', COL_FLOOR)
    box(0, P.BODY_L, 0, P.BODY_W, P.CEILING_Z, P.ROOF_TOP_Z, 'roof_panel', COL_ROOF)
    # roof edge shadow / gutter line: a slightly proud band at the top of the walls
    for side_y, lab in ((0, 'A'), (P.BODY_W, 'B')):
        y_a, y_b = sorted((side_y - 12, side_y + 12))
        box(-8, P.BODY_L + 8, y_a, y_b, P.CEILING_Z - 20, P.CEILING_Z + 8, f'roof_trim_{lab}', COL_ROOF)

    # side walls A and B: piers between doors + continuous head band above the doors
    for row, y0, y1 in ((0, 0, P.EXT_WALL_T), (1, P.BODY_W - P.EXT_WALL_T, P.BODY_W)):
        lab = 'A' if row == 0 else 'B'
        cursor = 0.0
        idx = 0
        for l, r in zip(P.DOOR_X0, P.DOOR_X1):
            if l > cursor:
                idx += 1
                box(cursor, l, y0, y1, P.FLOOR_TOP_Z, P.DOOR_TOP_Z, f'sidewall_{lab}_pier_{idx}', COL_BODY)
            cursor = r
        if cursor < P.BODY_L:
            idx += 1
            box(cursor, P.BODY_L, y0, y1, P.FLOOR_TOP_Z, P.DOOR_TOP_Z, f'sidewall_{lab}_pier_{idx}', COL_BODY)
        box(0, P.BODY_L, y0, y1, P.DOOR_TOP_Z, P.CEILING_Z, f'sidewall_{lab}_head', COL_BODY)
        # exterior belt stripe
        if row == 0:
            box(0, P.BODY_L, -2.5, 1.0, P.DOOR_TOP_Z + 75, P.DOOR_TOP_Z + 110, f'belt_{lab}', COL_BELT)
        else:
            box(0, P.BODY_L, P.BODY_W - 1.0, P.BODY_W + 2.5, P.DOOR_TOP_Z + 75, P.DOOR_TOP_Z + 110, f'belt_{lab}', COL_BELT)

    box(0, P.EXT_WALL_T, P.EXT_WALL_T, P.BODY_W - P.EXT_WALL_T, P.FLOOR_TOP_Z, P.CEILING_Z, 'end_wall_rear', COL_BODY)
    box(P.BODY_L - P.EXT_WALL_T, P.BODY_L, P.EXT_WALL_T, P.BODY_W - P.EXT_WALL_T, P.FLOOR_TOP_Z, P.CEILING_Z,
        'end_wall_front', COL_BODY)

    # ------------------------------------------------------------------ doors, trim, handles, indicators
    for row in (0, 1):
        lab = 'A' if row == 0 else 'B'
        for bay in range(P.BAYS):
            n = P.cabin_number(row, bay)
            x0, x1 = P.DOOR_X0[bay], P.DOOR_X1[bay]
            if row == 0:
                y0d, y1d = 2.0, 45.0
            else:
                y0d, y1d = P.BODY_W - 45.0, P.BODY_W - 2.0
            box(x0, x1, y0d, y1d, P.FLOOR_TOP_Z, P.DOOR_TOP_Z, f'door_{lab}_{n:02d}',
                COL_DOOR if row == 0 else COL_DOOR_B)
            # raised pressed panel, on the outside face
            if row == 0:
                py0, py1 = -2.0, 4.0
            else:
                py0, py1 = P.BODY_W - 4.0, P.BODY_W + 2.0
            box(x0 + 42, x1 - 42, py0, py1, P.FLOOR_TOP_Z + 210, P.DOOR_TOP_Z - 180,
                f'door_panel_{lab}_{n:02d}', COL_DOOR if row == 0 else COL_DOOR_B)
            # hinges as small dark blocks
            for k, zh in enumerate((905, 1715, 2540)):
                box(x0 - 7, x0 + 18, py0 - 2.0 if row == 0 else py0 - 2.0,
                    py1 + 0 if row == 0 else py1 + 2.0, zh, zh + 125,
                    f'hinge_{lab}_{n:02d}_{k+1}', COL_HANDLE)
            # lever handle + rosette
            hx, hz = x0 + P.DOOR_W - 92, P.FLOOR_TOP_Z + 790
            if row == 0:
                hy, depth = -8.0, 20.0
            else:
                hy, depth = P.BODY_W + 8.0, 20.0
            box(hx - 16, hx + 16, hy - depth / 2, hy + depth / 2, hz, hz + 130,
                f'handle_backplate_{lab}_{n:02d}', COL_HANDLE)
            box(hx - 130, hx + 8, hy - 14, hy + 14, hz + 86, hz + 104,
                f'handle_lever_{lab}_{n:02d}', COL_HANDLE)
            # small occupancy indicator dot (pale mint jewel)
            if row == 0:
                iy = -4.0
            else:
                iy = P.BODY_W + 4.0
            cyl_y(hx, iy, hz + 182, 20, 12, f'status_dot_{lab}_{n:02d}', '#1C8F83')
            # louvre strips at the bottom of the leaf, simplified as three thin slits
            for k in range(3):
                box(x0 + 170, x0 + 470, py0 - 1.0, py1 + 1.0, P.FLOOR_TOP_Z + 180 + k * 28,
                    P.FLOOR_TOP_Z + 190 + k * 28, f'louvre_{lab}_{n:02d}_{k+1}', '#73A29A')

    # ------------------------------------------------------------------ interior partitions
    for i, xp in enumerate(P.PART_XS, 1):
        box(xp, xp + P.PART_T, P.INT_Y0, P.INT_Y1, P.FLOOR_TOP_Z, P.CEILING_Z,
            f'transverse_partition_{i}', COL_PARTITION)
    box(P.INT_X0, P.INT_X1, P.CENTRAL_Y0, P.CENTRAL_Y1, P.FLOOR_TOP_Z, P.CEILING_Z,
        'central_partition', COL_PARTITION)

    # ------------------------------------------------------------------ simplified sanitary fittings
    for row, bay, n in P.iter_cabins():
        cx = P.BAY_CENTERS[bay]
        yb = P.back_y(row)
        dr = P.dir_from_back(row)
        # cistern against the service wall
        cy = yb + dr * 80.0
        box(cx - 180, cx + 180, cy - 78, cy + 78, P.FLOOR_TOP_Z + 405, P.FLOOR_TOP_Z + P.TOILET_H,
            f'wc_{n:02d}_cistern', COL_TOILET)
        # pedestal + bowl (round simplified representation for the viewing model)
        cbowl = yb + dr * 360.0
        cyl_z(cx, cbowl, P.FLOOR_TOP_Z + 165, 132, 330, f'wc_{n:02d}_pedestal', COL_TOILET)
        cyl_z(cx, cbowl, P.FLOOR_TOP_Z + 360, 176, 120, f'wc_{n:02d}_bowl', COL_TOILET)
        cyl_z(cx, cbowl, P.FLOOR_TOP_Z + 425, 120, 12, f'wc_{n:02d}_seat', '#D5EBE7')
        # wall-hung hand-rinse basin, right of WC
        bx = cx + P.BASIN_U - P.CLEAR_W / 2
        by = yb + dr * (8 + P.BASIN_D / 2)
        box(bx - P.BASIN_W / 2, bx + P.BASIN_W / 2, by - P.BASIN_D / 2, by + P.BASIN_D / 2,
            P.FLOOR_TOP_Z + 740, P.FLOOR_TOP_Z + 800, f'basin_{n:02d}', COL_BASIN)
        # tap as two small polished-looking cylinders
        fby = yb + dr * 42.0
        cyl_z(bx, fby, P.FLOOR_TOP_Z + 836, 14, 72, f'tap_{n:02d}_body', COL_TAP)
        box(bx - 10, bx + 10, min(fby, fby + dr * 65), max(fby, fby + dr * 65),
            P.FLOOR_TOP_Z + 859, P.FLOOR_TOP_Z + 880, f'tap_{n:02d}_spout', COL_TAP)

    # ------------------------------------------------------------------ underframe, drawbar, wheels
    for i, fy in enumerate(P.FRAME_YS, 1):
        box(P.FRAME_X0, P.FRAME_X1, fy - P.FRAME_W / 2, fy + P.FRAME_W / 2, P.FRAME_Z0, P.FRAME_Z1,
            f'chassis_longeron_{i}', COL_CHASSIS)
    for i, xc in enumerate((100, 520, 1000, 1480, 1960, 2440, 2920, 3400, 3840), 1):
        box(xc - 30, xc + 30, 620, 1380, P.FRAME_Z0 + 20, P.FRAME_Z1 - 10, f'chassis_crossmember_{i}', COL_CHASSIS)
    y1, y2 = P.FRAME_YS
    beam((P.DRAWBAR_START_X, y1), (P.DRAWBAR_TIP_X, P.BODY_W / 2), 95, P.DRAWBAR_TUBE_H, 605, 'drawbar_beam_left', COL_CHASSIS)
    beam((P.DRAWBAR_START_X, y2), (P.DRAWBAR_TIP_X, P.BODY_W / 2), 95, P.DRAWBAR_TUBE_H, 605, 'drawbar_beam_right', COL_CHASSIS)
    box(P.DRAWBAR_TIP_X - 80, P.COUPLER_X - 15, P.BODY_W / 2 - 42, P.BODY_W / 2 + 42, 570, 650, 'coupler_neck', COL_CHASSIS)
    add(bd.Pos(P.COUPLER_X, P.BODY_W / 2, P.COUPLER_Z) * bd.Sphere(60), 'coupler_ball_head', COL_HANDLE)
    # front crossmember under the body
    box(3650, 3710, 520, 1480, 550, 655, 'front_crossmember', COL_CHASSIS)
    # jockey wheel and stem
    cyl_z(P.JOCKEY_X, P.BODY_W / 2, 555, 22, 920, 'jockey_stem', COL_CHASSIS)
    cyl_y(P.JOCKEY_X, P.BODY_W / 2, P.JOCKEY_R, P.JOCKEY_R, 46, 'jockey_wheel', COL_TYRE)
    cyl_y(P.JOCKEY_X, P.BODY_W / 2, P.JOCKEY_R, 38, 52, 'jockey_hub', COL_RIM)
    box(P.JOCKEY_X - 140, P.JOCKEY_X - 10, P.BODY_W / 2 - 12, P.BODY_W / 2 + 12, 1010, 1034, 'jockey_crank', COL_HANDLE)

    for ai, ax in enumerate(P.AXLE_X, 1):
        cyl_y(ax, P.BODY_W / 2, P.TYRE_R, 34, P.TRACK, f'axle_{ai}_tube', COL_CHASSIS)
        for wi, wy in enumerate(P.WHEEL_YC, 1):
            side = 'left' if wi == 1 else 'right'
            cyl_y(ax, wy, P.TYRE_R, P.TYRE_R, P.TYRE_W, f'tyre_{ai}_{side}', COL_TYRE)
            cyl_y(ax, wy, P.TYRE_R, 190, P.TYRE_W + 6, f'rim_{ai}_{side}', COL_RIM)
            cyl_y(ax, wy, P.TYRE_R, 66, P.TYRE_W + 14, f'hub_{ai}_{side}', COL_HUB)
            # mudguard slab above each wheel (simplified)
            ylo, yhi = sorted((wy - P.TYRE_W / 2 - 22, wy + P.TYRE_W / 2 + 22))
            box(ax - 338, ax + 338, ylo, yhi, 620, 642, f'mudguard_{ai}_{side}', COL_FENDER)

    # ------------------------------------------------------------------ underfloor tanks
    for tag, spec, color in (('waste', P.WASTE_TANK, COL_WASTE), ('fresh', P.FRESH_TANK, COL_FRESH)):
        box(spec['x0'], spec['x1'], spec['y0'], spec['y1'], spec['z0'], spec['z1'], f'{tag}_tank', color)

    # ------------------------------------------------------------------ rear service panel & lamps
    box(-3, 1, 685, 1315, 870, 2420, 'rear_service_panel', '#E3EEEB')
    box(-6, -2, 795, 1205, 2090, 2200, 'rear_display_cover', COL_HANDLE)
    for k, col in enumerate(('#0B6B69', '#D8A236', '#BD4C3B')):
        cyl_x(-5.0, 840 + k * 160, 1820, 34, 10, f'rear_indicator_{k+1}', col)
    box(-5, -1, 760, 1240, 1400, 1660, 'rear_water_waste_caps', '#DDE8E5')
    for side_y in (165.0, 1835.0):
        box(-9, 0, side_y, side_y + 150, 900, 1130, f'rear_lamp_{int(side_y)}', '#B94738')
    box(-7, -2, 880, 1120, 745, 812, 'licence_plate', '#F7F5EC')

    return bd.Compound(children=parts, label='TP4208_toilet_trailer')


if __name__ == '__main__':
    toilet_trailer_tp4208()
