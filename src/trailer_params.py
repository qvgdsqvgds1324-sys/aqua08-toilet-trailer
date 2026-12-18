"""Single source of truth for the compact 8-cubicle toilet trailer concept.

All dimensions are millimetres.  World axes:
    X - rear (0) to front of body (4000), coupler lies beyond at 5200
    Y - side A (0) to side B (2000), body centreline at 1000
    Z - ground (0) upward
The 4000 x 2000 mm envelope is the coach body.  The A-frame drawbar is outside it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

BODY_L = 4000
BODY_W = 2000
BODY_BOTTOM_Z = 700
FLOOR_TOP_Z = 750
CEILING_Z = 2900
ROOF_TOP_Z = 3000
BODY_H = ROOF_TOP_Z - BODY_BOTTOM_Z
INT_H = CEILING_Z - FLOOR_TOP_Z

EXT_WALL_T = 50
PART_T = 40
ROOF_T = ROOF_TOP_Z - CEILING_Z
FLOOR_SANDWICH_T = FLOOR_TOP_Z - BODY_BOTTOM_Z

INT_X0 = EXT_WALL_T
INT_X1 = BODY_L - EXT_WALL_T
INT_Y0 = EXT_WALL_T
INT_Y1 = BODY_W - EXT_WALL_T
INT_L = INT_X1 - INT_X0
INT_W = INT_Y1 - INT_Y0

ROWS = 2
BAYS = 4
CLEAR_W = (INT_L - (BAYS - 1) * PART_T) / BAYS
CLEAR_D = (INT_W - PART_T) / ROWS
assert CLEAR_W == 945 and CLEAR_D == 930

PART_XS = [INT_X0 + (i + 1) * CLEAR_W + i * PART_T for i in range(BAYS - 1)]
BAY_STARTS = [INT_X0 + i * (CLEAR_W + PART_T) for i in range(BAYS)]
BAY_ENDS = [x + CLEAR_W for x in BAY_STARTS]
BAY_CENTERS = [(a + b) / 2 for a, b in zip(BAY_STARTS, BAY_ENDS)]

CENTRAL_Y0 = INT_Y0 + CLEAR_D
CENTRAL_Y1 = CENTRAL_Y0 + PART_T
assert CENTRAL_Y0 == 980 and CENTRAL_Y1 == 1020

DOOR_W = 650
DOOR_H = 2000
DOOR_TOP_Z = FLOOR_TOP_Z + DOOR_H
LEAF_T = 40
DOOR_X0 = [cx - DOOR_W / 2 for cx in BAY_CENTERS]
DOOR_X1 = [cx + DOOR_W / 2 for cx in BAY_CENTERS]

# Running gear: tandem torsion axles, small commercial tyres.
TYRE_SPEC = '185/65 R14C'
TYRE_R = 298.0
TYRE_W = 185.0
AXLE_X = [1650.0, 2330.0]
TRACK = 1620.0
WHEEL_YC = [BODY_W / 2 - TRACK / 2, BODY_W / 2 + TRACK / 2]  # 190, 1810
FENDER_R = 340.0
FRAME_Z0 = 540.0
FRAME_Z1 = 660.0
FRAME_W = 80.0
FRAME_YS = [580.0, 1420.0]
FRAME_X0 = 80.0
FRAME_X1 = 3920.0
COUPLER_X = 5160.0          # centre of the ball coupling head
OVERALL_X = 5220.0          # outer face of the coupling head = overall length
DRAWBAR_START_X = 3520.0
DRAWBAR_TIP_X = 4980.0
DRAWBAR_TUBE_H = 100.0
COUPLER_Z = 610.0
JOCKEY_X = 4650.0
JOCKEY_R = 110.0

# Underfloor tanks (gross envelope).  Values in drawing are nominal usable volumes.
WASTE_TANK = dict(x0=140.0, x1=1510.0, y0=650.0, y1=1350.0, z0=265.0, z1=685.0)
FRESH_TANK = dict(x0=2920.0, x1=3920.0, y0=650.0, y1=1350.0, z0=280.0, z1=680.0)
WASTE_V_GROSS = (WASTE_TANK['x1'] - WASTE_TANK['x0']) * (WASTE_TANK['y1'] - WASTE_TANK['y0']) * (WASTE_TANK['z1'] - WASTE_TANK['z0']) / 1e6
FRESH_V_GROSS = (FRESH_TANK['x1'] - FRESH_TANK['x0']) * (FRESH_TANK['y1'] - FRESH_TANK['y0']) * (FRESH_TANK['z1'] - FRESH_TANK['z0']) / 1e6
WASTE_V_NOMINAL = 400
FRESH_V_NOMINAL = 250
assert WASTE_V_GROSS >= WASTE_V_NOMINAL and FRESH_V_GROSS >= FRESH_V_NOMINAL

# Compact sanitary fittings, same position in each bay, mirrored about central wall.
TOILET_W = 360.0
TOILET_D = 600.0
TOILET_H = 800.0
BASIN_W = 230.0
BASIN_D = 200.0
BASIN_TOP_ABOVE_FLOOR = 800.0
BASIN_U = CLEAR_W / 2 + 305.0  # local X centre measured from bay interior left

# Mass budget (preliminary estimate, kg).
MASS_EMPTY_EST = 1600
MASS_FULL_EST = 2900

# Geometry checks that protect the drawing from silent parameter edits.
assert INT_X1 - INT_X0 == 3900
assert INT_Y1 - INT_Y0 == 1900
assert sum(CLEAR_W if i % 2 == 0 else PART_T for i in range(2 * BAYS - 1)) == 3900.0
assert len(PART_XS) == 3
assert all(BAY_ENDS[i] < BAY_STARTS[i + 1] for i in range(BAYS - 1))
assert DOOR_TOP_Z == 2750
assert ROOF_TOP_Z - CEILING_Z == 100
assert BODY_BOTTOM_Z - (TYRE_R * 2) == 104
assert FLOOR_TOP_Z - TYRE_R * 2 == 154
assert FLOOR_TOP_Z - BODY_BOTTOM_Z == 50


def bay_for_x(x: float) -> int | None:
    for i, (a, b) in enumerate(zip(BAY_STARTS, BAY_ENDS)):
        if a <= x <= b:
            return i
    return None


def cabin_number(row: int, bay: int) -> int:
    """row 0 = side A (bottom in plan), row 1 = side B (top)."""
    return row * BAYS + bay + 1


def iter_cabins():
    for row in range(ROWS):
        for bay in range(BAYS):
            yield row, bay, cabin_number(row, bay)


def back_y(row: int) -> float:
    return CENTRAL_Y0 if row == 0 else CENTRAL_Y1


def dir_from_back(row: int) -> float:
    return -1.0 if row == 0 else 1.0


if __name__ == '__main__':
    print('clear stall', CLEAR_W, CLEAR_D, 'pitch', CLEAR_W + PART_T)
    print('bay starts', BAY_STARTS)
    print('bay ends', BAY_ENDS)
    print('centres', BAY_CENTERS)
    print('doors', list(zip(DOOR_X0, DOOR_X1)))
    print('gross tank volumes, L:', round(WASTE_V_GROSS, 1), round(FRESH_V_GROSS, 1))
    print('body height', BODY_H, 'interior height', INT_H)
