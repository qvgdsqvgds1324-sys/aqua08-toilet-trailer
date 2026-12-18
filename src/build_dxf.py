"""Editable 1:1 plan DXF of TP-4208 (millimetres), generated from the same parameters as the PDF."""
from __future__ import annotations

import math
from pathlib import Path

import ezdxf
from ezdxf import colors

import trailer_params as P

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'output' / 'TP-4208_plan_1to1.dxf'


def rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip('#')
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def build():
    doc = ezdxf.new('R2010', setup=True)
    doc.units = ezdxf.units.MM
    doc.header['$INSUNITS'] = 4
    doc.header['$MEASUREMENT'] = 1
    msp = doc.modelspace()
    doc.styles.add('GOST_A', font='GOST_A.TTF')
    doc.styles.add('ARIAL_CYR', font='arial.ttf')

    layers = {
        'A-WALL-EXT': (colors.WHITE, '#263E48'),
        'A-WALL-PART': (colors.WHITE, '#395660'),
        'A-FLOOR': (colors.WHITE, '#F2F6F2'),
        'A-DOOR': (colors.CYAN, '#0B6B69'),
        'A-FIXTURE': (colors.WHITE, '#1A303A'),
        'A-FIXTURE-DETAIL': (colors.WHITE, '#7D9B99'),
        'A-DRAWBAR': (colors.WHITE, '#40545D'),
        'A-DIMS': (colors.WHITE, '#3D5661'),
        'A-CENTER': (colors.WHITE, '#3D5661'),
        'A-TEXT': (colors.WHITE, '#14262F'),
    }
    for name, (aci, hexcol) in layers.items():
        lay = doc.layers.add(name, color=aci)
        lay.rgb = rgb(hexcol)
    # make the working layers visible on both dark and light CAD backgrounds by white/light grey where appropriate
    for name in ('A-FLOOR', 'A-FIXTURE', 'A-FIXTURE-DETAIL', 'A-WALL-EXT', 'A-WALL-PART', 'A-DRAWBAR', 'A-DIMS', 'A-TEXT'):
        if name in ('A-FLOOR',):
            continue

    # default lineweight
    for name in layers:
        doc.layers.get(name).dxf.lineweight = 25

    def rect(layer, x0, y0, x1, y1, color=None, const_width=0.0):
        x0, x1 = sorted((x0, x1))
        y0, y1 = sorted((y0, y1))
        attribs = {'layer': layer, 'closed': True, 'const_width': const_width}
        if color is not None:
            attribs['true_color'] = color
        return msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], dxfattribs=attribs)

    def hatch_rect(layer, x0, y0, x1, y1, hexcol):
        h = msp.add_hatch(dxfattribs={'layer': layer})
        h.rgb = rgb(hexcol)
        h.paths.add_polyline_path([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], is_closed=True)

    # finished floors
    for row, bay, n in P.iter_cabins():
        x0 = P.BAY_STARTS[bay]
        y0 = P.INT_Y0 if row == 0 else P.CENTRAL_Y1
        hatch_rect('A-FLOOR', x0, y0, x0 + P.CLEAR_W, y0 + P.CLEAR_D, '#F2F6F2')

    # walls and partitions as solid fills + outlines
    for row, y0 in ((0, 0), (1, P.BODY_W - P.EXT_WALL_T)):
        cursor = 0.0
        for l, r in zip(P.DOOR_X0, P.DOOR_X1):
            if l > cursor:
                hatch_rect('A-WALL-EXT', cursor, y0, l, y0 + P.EXT_WALL_T, '#263E48')
                rect('A-WALL-EXT', cursor, y0, l, y0 + P.EXT_WALL_T)
            cursor = r
        if cursor < P.BODY_L:
            hatch_rect('A-WALL-EXT', cursor, y0, P.BODY_L, y0 + P.EXT_WALL_T, '#263E48')
            rect('A-WALL-EXT', cursor, y0, P.BODY_L, y0 + P.EXT_WALL_T)
    for x0 in (0, P.BODY_L - P.EXT_WALL_T):
        hatch_rect('A-WALL-EXT', x0, P.EXT_WALL_T, x0 + P.EXT_WALL_T, P.BODY_W - P.EXT_WALL_T, '#263E48')
        rect('A-WALL-EXT', x0, P.EXT_WALL_T, x0 + P.EXT_WALL_T, P.BODY_W - P.EXT_WALL_T)
    for xp in P.PART_XS:
        hatch_rect('A-WALL-PART', xp, P.INT_Y0, xp + P.PART_T, P.INT_Y1, '#395660')
        rect('A-WALL-PART', xp, P.INT_Y0, xp + P.PART_T, P.INT_Y1)
    hatch_rect('A-WALL-PART', P.INT_X0, P.CENTRAL_Y0, P.INT_X1, P.CENTRAL_Y1, '#395660')
    rect('A-WALL-PART', P.INT_X0, P.CENTRAL_Y0, P.INT_X1, P.CENTRAL_Y1)
    rect('A-WALL-EXT', 0, 0, P.BODY_L, P.BODY_W)

    # doors: open leaf + dashed swing arc; angle values in DXF are degrees CCW from +X
    for bay in range(P.BAYS):
        l = P.DOOR_X0[bay]
        # A row, swings towards -Y: lower-right quadrant
        rect('A-DOOR', l, -P.DOOR_W, l + P.LEAF_T, 0)
        msp.add_arc((l, 0), P.DOOR_W, 270, 360, dxfattribs={'layer': 'A-DOOR', 'linetype': 'DASHED'})
        # B row, swings towards +Y: upper-right quadrant
        rect('A-DOOR', l, P.BODY_W, l + P.LEAF_T, P.BODY_W + P.DOOR_W)
        msp.add_arc((l, P.BODY_W), P.DOOR_W, 0, 90, dxfattribs={'layer': 'A-DOOR', 'linetype': 'DASHED'})
        # small lock/handle mark at the free edge of each leaf
        msp.add_circle((l + P.LEAF_T / 2, -605), 22, dxfattribs={'layer': 'A-DOOR'})
        msp.add_circle((l + P.LEAF_T / 2, P.BODY_W + 605), 22, dxfattribs={'layer': 'A-DOOR'})

    # fixtures
    for row, bay, n in P.iter_cabins():
        cx = P.BAY_CENTERS[bay]
        yb = P.back_y(row)
        dr = P.dir_from_back(row)
        # toilet pan / seat
        cy = yb + dr * 370
        msp.add_ellipse((cx, cy), major_axis=(0, 230), ratio=180 / 230, dxfattribs={'layer': 'A-FIXTURE'})
        msp.add_ellipse((cx, yb + dr * 382), major_axis=(0, 172), ratio=133 / 172,
                        dxfattribs={'layer': 'A-FIXTURE-DETAIL'})
        msp.add_ellipse((cx, yb + dr * 418), major_axis=(0, 110), ratio=90 / 110,
                        dxfattribs={'layer': 'A-FIXTURE-DETAIL'})
        # cistern
        yc0, yc1 = sorted((yb + dr * 8, yb + dr * 155))
        rect('A-FIXTURE', cx - 180, yc0, cx + 180, yc1)
        msp.add_circle((cx, yb + dr * 76), 34, dxfattribs={'layer': 'A-FIXTURE-DETAIL'})
        # basin (right-hand end of service wall)
        bx = cx + P.BASIN_U - P.CLEAR_W / 2
        by0, by1 = sorted((yb + dr * 8, yb + dr * (8 + P.BASIN_D)))
        rect('A-FIXTURE', bx - P.BASIN_W / 2, by0, bx + P.BASIN_W / 2, by1)
        msp.add_ellipse((bx, yb + dr * 112), major_axis=(80, 0), ratio=68 / 80,
                        dxfattribs={'layer': 'A-FIXTURE-DETAIL'})
        msp.add_circle((bx, yb + dr * 42), 21, dxfattribs={'layer': 'A-FIXTURE'})
        # floor drain
        fx, fy = cx - 260, yb + dr * 690
        msp.add_circle((fx, fy), 38, dxfattribs={'layer': 'A-FIXTURE-DETAIL'})
        for a in (0, 45, 90, 135):
            ar = math.radians(a)
            msp.add_line((fx - 26 * math.cos(ar), fy - 26 * math.sin(ar)),
                         (fx + 26 * math.cos(ar), fy + 26 * math.sin(ar)),
                         dxfattribs={'layer': 'A-FIXTURE-DETAIL'})
        # cabin number as DText at clear floor field
        txt = msp.add_text(f'{n:02d}', dxfattribs={'layer': 'A-TEXT', 'style': 'GOST_A', 'height': 110})
        txt.set_placement((cx, yb + dr * 800), align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)

    # drawbar beyond front wall: two straight A-frame legs + coupler + jockey wheel
    y1, y2 = P.FRAME_YS

    def yinterp(y0, x):
        return y0 + (P.BODY_W / 2 - y0) * (x - P.DRAWBAR_START_X) / (P.DRAWBAR_TIP_X - P.DRAWBAR_START_X)

    for y0 in (y1, y2):
        msp.add_lwpolyline([(P.BODY_L, yinterp(y0, P.BODY_L)), (P.DRAWBAR_TIP_X + 20, P.BODY_W / 2)],
                           dxfattribs={'layer': 'A-DRAWBAR', 'const_width': 90})
    msp.add_lwpolyline([(P.DRAWBAR_TIP_X + 15, P.BODY_W / 2), (P.COUPLER_X, P.BODY_W / 2)],
                       dxfattribs={'layer': 'A-DRAWBAR', 'const_width': 70})
    msp.add_circle((P.COUPLER_X, P.BODY_W / 2), 60, dxfattribs={'layer': 'A-DRAWBAR'})
    msp.add_circle((P.JOCKEY_X, P.BODY_W / 2), P.JOCKEY_R, dxfattribs={'layer': 'A-DRAWBAR'})
    msp.add_circle((P.JOCKEY_X, P.BODY_W / 2), 22, dxfattribs={'layer': 'A-DRAWBAR'})
    rect('A-DRAWBAR', P.JOCKEY_X - 70, P.BODY_W / 2 - 90, P.JOCKEY_X + 70, P.BODY_W / 2 + 90)

    # centre lines
    msp.add_line((-250, P.BODY_W / 2), (P.OVERALL_X + 100, P.BODY_W / 2),
                 dxfattribs={'layer': 'A-CENTER', 'linetype': 'CENTER'})

    # actual DIMENSION entities (millimetres)
    dimover = {'dimtxt': 105, 'dimasz': 72, 'dimexo': 45, 'dimexe': 35, 'dimgap': 32, 'dimdec': 0,
               'dimtad': 1, 'dimtih': 0, 'dimtoh': 0, 'dimclrd': 8, 'dimclre': 8, 'dimclrt': 7}
    for p1, p2, base, angle, text in [
        ((0, 0), (0, P.BODY_W), (-360, P.BODY_W / 2), 90, '2000'),
        ((0, 0), (P.BODY_L, 0), (P.BODY_L / 2, -770), 0, '4000'),
        ((P.BODY_L, 0), (P.OVERALL_X, 0), ((P.BODY_L + P.OVERALL_X) / 2, -770), 0, '1220*'),
        ((0, 0), (P.OVERALL_X, 0), (P.OVERALL_X / 2, -950), 0, '5220*'),
    ]:
        dim = msp.add_linear_dim(base=base, p1=p1, p2=p2, angle=angle, text=text, dimstyle='EZDXF',
                                 override=dimover, dxfattribs={'layer': 'A-DIMS'})
        dim.render()

    # heading and explanatory notes, kept outside the plan geometry
    msp.add_text('ТУАЛЕТНЫЙ ПРИЦЕП ТП-4208 · ПЛАН РАЗМЕЩЕНИЯ 8 КАБИН · 1:1, мм',
                 dxfattribs={'layer': 'A-TEXT', 'style': 'GOST_A', 'height': 135}).set_placement((-150, 2800))
    msp.add_text('Габарит кузова 4000 × 2000 мм. * С дышлом: 1220 и 5220 мм. Кабины 2 × 4; вход только наружный.',
                 dxfattribs={'layer': 'A-TEXT', 'style': 'ARIAL_CYR', 'height': 72}).set_placement((-150, -1140))
    msp.add_text('Эскизный проект, не рабочая документация. Кровля условно снята. Двери открыты на 90°.',
                 dxfattribs={'layer': 'A-TEXT', 'style': 'ARIAL_CYR', 'height': 72}).set_placement((-150, -1270))
    msp.add_text('Размеры в миллиметрах. Масштаб модели 1:1.',
                 dxfattribs={'layer': 'A-TEXT', 'style': 'ARIAL_CYR', 'height': 72}).set_placement((-150, -1400))

    doc.set_modelspace_vport(height=5900, center=(2550, 850))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(OUT)
    print(f'written {OUT}')
    check = ezdxf.readfile(OUT)
    auditor = check.audit()
    print('audit errors', len(auditor.errors), 'fixes', len(auditor.fixes), 'entities', len(check.modelspace()))
    return OUT


if __name__ == '__main__':
    build()
