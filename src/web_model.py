"""AQUA 08 — premium website visualisation of the TP-4208 trailer.

This is an artistic exterior model derived from the technical proposal, not a fabrication solid.
It replaces the sharp conceptual CAD blocks with bevelled GRP surfaces, PBR materials, alloy wheels,
door jewellery and a few restrained brand details.  Only the exterior presentation model is exported
to GLB; render-stage objects are never included.

Run:  cad run src/web_model.py
Output: assets/aqua08_raw.glb (the unoptimised master; web/package.json optimises it into the site bundle)
        plus an optional .blend under _review if --blend is passed
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'assets' / 'aqua08_raw.glb'
OUT.parent.mkdir(parents=True, exist_ok=True)

FONT_DIR = Path('C:/Windows/Fonts')
F_SEGOE_SB = FONT_DIR / 'seguisb.ttf'
F_SEGOE_B = FONT_DIR / 'segoeuib.ttf'
F_SEGOE_L = FONT_DIR / 'segoeuil.ttf'

# Start from an empty file every time.
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0
MODEL_OBJS: list = []
FONT_CACHE: dict[str, object] = {}


# ---------------------------------------------------------------------------- colour and materials
def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_rgb(hexcol: str) -> tuple[float, float, float]:
    h = hexcol.lstrip('#')
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4))


def make_mat(name, hexcol, *, metallic=0.0, rough=0.4, coat=0.0, coat_rough=0.08,
             emission_hex=None, emission=0.0, specular=0.5, ior=1.45, sheen=0.0) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    rgb = linear_rgb(hexcol)
    bsdf.inputs['Base Color'].default_value = (*rgb, 1.0)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['IOR'].default_value = ior
    bsdf.inputs['Specular IOR Level'].default_value = specular
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Coat Roughness'].default_value = coat_rough
    bsdf.inputs['Sheen Weight'].default_value = sheen
    if emission_hex is not None:
        bsdf.inputs['Emission Color'].default_value = (*linear_rgb(emission_hex), 1.0)
        bsdf.inputs['Emission Strength'].default_value = emission
    mat.diffuse_color = (*rgb, 1.0)
    mat.metallic = metallic
    mat.roughness = rough
    return mat


# Refined warm-mineral / deep-petrol / champagne palette.
M_PEARL = make_mat('PW01_Pearl_Ivory', '#E9E2D2', metallic=0.06, rough=0.27, coat=0.42, coat_rough=0.12)
M_TEAL = make_mat('PW02_Petrol_Enamel', '#0B5B60', metallic=0.16, rough=0.24, coat=0.52, coat_rough=0.09)
M_TEAL_PANEL = make_mat('PW03_Petrol_Satin', '#137579', metallic=0.13, rough=0.30, coat=0.38, coat_rough=0.12)
M_ROOF = make_mat('PW04_Obsidian_Teal', '#142E33', metallic=0.28, rough=0.19, coat=0.50, coat_rough=0.07)
M_GASKET = make_mat('PW05_Graphite_Gasket', '#152529', metallic=0.15, rough=0.38, coat=0.12, coat_rough=0.2)
M_BRASS = make_mat('PW06_Champagne_Brass', '#C7A361', metallic=0.82, rough=0.23, coat=0.24, coat_rough=0.11)
M_BRASS_SATIN = make_mat('PW07_Satin_Champagne', '#BFA46D', metallic=0.68, rough=0.32, coat=0.1)
M_STEEL = make_mat('PW08_Brushed_Titanium', '#BCC6C8', metallic=0.88, rough=0.25, coat=0.18, coat_rough=0.1)
M_CHASSIS = make_mat('PW09_Powdercoat_Graphite', '#22353B', metallic=0.48, rough=0.36, coat=0.16, coat_rough=0.16)
M_RUBBER = make_mat('PW10_Rubber', '#14191C', metallic=0.0, rough=0.78, specular=0.28)
M_RUBBER_DETAIL = make_mat('PW11_Rubber_Sidewall', '#22292C', metallic=0.0, rough=0.63, specular=0.32)
M_ALLOY = make_mat('PW12_Diamond_Cut_Alloy', '#D4D7D4', metallic=0.88, rough=0.19, coat=0.35, coat_rough=0.08)
M_ALLOY_DARK = make_mat('PW13_Alloy_Dark_Barrel', '#33464C', metallic=0.68, rough=0.31, coat=0.18)
M_IVORY_TEXT = make_mat('PW14_Ivory_Lettering', '#FFF5DD', metallic=0.12, rough=0.3, coat=0.15,
                         emission_hex='#FFEAC4', emission=0.12)
M_TEAL_TEXT = make_mat('PW15_Petrol_Lettering', '#0A4C52', metallic=0.12, rough=0.32, coat=0.15)
M_GLASS = make_mat('PW16_Tinted_Glass', '#0A343B', metallic=0.22, rough=0.08, coat=0.8, coat_rough=0.04, ior=1.52)
M_RED = make_mat('PW17_Ruby_Tail_Lamp', '#9C1A13', metallic=0.15, rough=0.2, coat=0.5,
                  emission_hex='#FF2C1C', emission=2.2)
M_AMBER = make_mat('PW18_Amber_Indicator', '#E3A13A', metallic=0.1, rough=0.25, coat=0.45,
                    emission_hex='#FFAA3D', emission=0.75)
M_MINT = make_mat('PW19_Mint_Status', '#71D9C2', metallic=0.05, rough=0.22, coat=0.5,
                   emission_hex='#62FFE0', emission=1.35)
M_DISPLAY = make_mat('PW20_Smoked_Display', '#07161A', metallic=0.18, rough=0.09, coat=0.8, emission_hex='#0C6F69', emission=0.18)
M_MINT_DIGITS = make_mat('PW21_Display_Mint', '#8DF4D9', metallic=0.0, rough=0.3, emission_hex='#7CFFE2', emission=1.8)
M_REFLECTOR = make_mat('PW22_Ruby_Reflector', '#9B1514', metallic=0.18, rough=0.18, coat=0.55)

# Monocrystalline photovoltaic laminate: one 1024 × 540 texture for the four roof modules.
SOLAR_TEX = ROOT / 'assets' / 'solar_cells.png'
M_SOLAR = make_mat('PW23_Monocrystalline_PV', '#0B203C', metallic=0.07, rough=0.28, coat=0.2, coat_rough=0.08, specular=0.38)
if SOLAR_TEX.exists():
    _solar_image = bpy.data.images.load(str(SOLAR_TEX), check_existing=True)
    _solar_image.colorspace_settings.name = 'sRGB'
    _solar_nodes = M_SOLAR.node_tree.nodes
    _solar_bsdf = _solar_nodes.get('Principled BSDF')
    _solar_tex = _solar_nodes.new('ShaderNodeTexImage')
    _solar_tex.name = 'PV_layers_10x6'
    _solar_tex.image = _solar_image
    _solar_tex.interpolation = 'Linear'
    _solar_tex.extension = 'EXTEND'
    M_SOLAR.node_tree.links.new(_solar_tex.outputs['Color'], _solar_bsdf.inputs['Base Color'])
    M_SOLAR['pv_texture'] = 'assets/solar_cells.png'

# Interactive cabin interiors revealed when a door swings open.
M_CABIN = make_mat('PW24_Eucalyptus_Lacquer', '#275B5A', metallic=0.08, rough=0.36, coat=0.24, coat_rough=0.12)
M_CABIN_FLOOR = make_mat('PW25_Terrazzo_Graphite', '#22373A', metallic=0.12, rough=0.3, coat=0.28, coat_rough=0.1)
M_CERAMIC = make_mat('PW26_Warm_Ceramic', '#F3F0E7', metallic=0.0, rough=0.14, coat=0.58, coat_rough=0.055, specular=0.52)
M_WARM_LED = make_mat('PW27_Warm_Cove_LED', '#FFE4AF', metallic=0.0, rough=0.3, coat=0.1,
                      emission_hex='#FFD08A', emission=2.8)
M_MIRROR = make_mat('PW29_Polished_Mirror', '#E8F1F0', metallic=0.93, rough=0.055, coat=0.55, coat_rough=0.03)
# Blue-grey galvanised steel pull-out ladder, styled after the customer's reference photo.
M_STEP_FRAME = make_mat('PW30_BlueGrey_Steel_Ladder', '#526C7A', metallic=0.72, rough=0.31, coat=0.24, coat_rough=0.14, specular=0.5)
M_STEP_TREAD = make_mat('PW31_Galvanised_Perforated_Tread', '#627E8C', metallic=0.58, rough=0.32, coat=0.12, coat_rough=0.16, specular=0.5)
M_STEP_PERF = make_mat('PW32_Tread_Perforations', '#14252C', metallic=0.25, rough=0.48, coat=0.08)
M_STEP_PIN = make_mat('PW33_Brushed_Steel_Pin', '#B8C5C8', metallic=0.88, rough=0.21, coat=0.2)

RIG_DOORS: dict[str, dict] = {}
RIG_STEPS: dict[str, dict] = {}
RIG_NODES: list = []
DOOR_OPEN_DEG = 92.0


# ---------------------------------------------------------------------------- geometry helpers
def _finish(obj, material, *, smooth=True, weighted=False, name=None):
    if name:
        obj.name = name
    obj.data.materials.append(material)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    if weighted:
        wn = obj.modifiers.new('Weighted normals', 'WEIGHTED_NORMAL')
        wn.keep_sharp = True
        wn.weight = 50
    MODEL_OBJS.append(obj)
    return obj


def rounded_box(name, dims_mm, loc_mm, material, *, bevel=16.0, segments=3, rot=(0.0, 0.0, 0.0), weighted=True):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=[v * 0.001 for v in loc_mm], rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = [v * 0.001 for v in dims_mm]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new('Soft edge', 'BEVEL')
        mod.width = bevel * 0.001
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(27)
        mod.harden_normals = True
    return _finish(obj, material, smooth=True, weighted=weighted)


def cylinder(name, radius_mm, depth_mm, loc_mm, material, *, axis='Z', vertices=64, bevel=0.0, segments=3):
    rot = {'Z': (0.0, 0.0, 0.0), 'Y': (math.pi / 2, 0.0, 0.0), 'X': (0.0, math.pi / 2, 0.0)}[axis]
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius_mm * 0.001, depth=depth_mm * 0.001,
                                        end_fill_type='NGON', location=[v * 0.001 for v in loc_mm], rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    if bevel > 0:
        mod = obj.modifiers.new('Edge round', 'BEVEL')
        mod.width = bevel * 0.001
        mod.segments = segments
        mod.limit_method = 'ANGLE'
        mod.angle_limit = math.radians(27)
        mod.harden_normals = True
        # Mark edges between caps and wall sharp? weighted normals handles it with bevel.
    return _finish(obj, material, smooth=True, weighted=bevel > 0)


def torus(name, major_mm, minor_mm, loc_mm, material, *, axis='Y', major_seg=64, minor_seg=14):
    rot = (math.pi / 2, 0.0, 0.0) if axis == 'Y' else (0.0, 0.0, 0.0)
    bpy.ops.mesh.primitive_torus_add(major_radius=major_mm * 0.001, minor_radius=minor_mm * 0.001,
                                     major_segments=major_seg, minor_segments=minor_seg,
                                     location=[v * 0.001 for v in loc_mm], rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    return _finish(obj, material, smooth=True, weighted=False)


def sphere(name, radius_mm, loc_mm, material, segments=32, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=radius_mm * 0.001,
                                         location=[v * 0.001 for v in loc_mm])
    obj = bpy.context.active_object
    obj.name = name
    return _finish(obj, material, smooth=True)


def ellipsoid(name, dims_mm, loc_mm, material, *, segments=32, rings=18):
    """Soft oval solid (full XYZ diameters in mm) for ceramic WC forms."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, radius=1.0,
                                         location=[v * 0.001 for v in loc_mm])
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = [v * 0.0005 for v in dims_mm]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(obj, material, smooth=True, weighted=False)


def oval_inset(name, width_mm, depth_mm, loc_mm, material, *, vertices=14):
    """Flat dark oval sitting just above a tread face — reads as a punched anti-slip hole."""
    bpy.ops.mesh.primitive_circle_add(vertices=vertices, radius=1.0, fill_type='NGON',
                                     location=[v * 0.001 for v in loc_mm])
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (width_mm * 0.0005, depth_mm * 0.0005, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(obj, material, smooth=False, weighted=False)


def apply_modifiers(obj):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def _catmull(p0, p1, p2, p3, t):
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t)


def _dense_stations(stations, sub):
    rings = []
    for i in range(len(stations) - 1):
        p0 = stations[max(0, i - 1)]
        p1 = stations[i]
        p2 = stations[i + 1]
        p3 = stations[min(len(stations) - 1, i + 2)]
        for k in range(sub):
            t = k / sub
            vals = [_catmull(p0[d], p1[d], p2[d], p3[d], t) for d in range(4)]
            rings.append(vals)
    rings.append(list(stations[-1]))
    return rings


def lofted_shell(name, stations, material, *, n_theta=48, sub=5, power=2.25, center_y=1000.0):
    """Smooth closed fairing lofted through (x, half_width, z_bottom, z_top) stations in mm.

    Stations are interpolated with a Catmull–Rom spline so glossy reflections flow along the
    aerodynamic cover instead of showing hard bands. Ring winding is chosen outward-facing.
    """
    rings = _dense_stations(stations, sub)
    verts = []
    for x, hw, zb, zt in rings:
        hw = max(1.0, hw)
        zt = max(zb + 1.5, zt)
        zc = (zb + zt) * 0.5
        hh = (zt - zb) * 0.5
        for j in range(n_theta):
            a = 2.0 * math.pi * j / n_theta
            ca, sa = math.cos(a), math.sin(a)
            yy = center_y + hw * math.copysign(abs(ca) ** (2.0 / power), ca)
            zz = zc + hh * math.copysign(abs(sa) ** (2.0 / power), sa)
            verts.append((x * 0.001, yy * 0.001, zz * 0.001))
    faces = []
    for i in range(len(rings) - 1):
        for j in range(n_theta):
            j2 = (j + 1) % n_theta
            faces.append((i * n_theta + j, i * n_theta + j2, (i + 1) * n_theta + j2, (i + 1) * n_theta + j))
    faces.append(tuple(reversed(range(n_theta))))  # rear cap
    faces.append(tuple((len(rings) - 1) * n_theta + j for j in range(n_theta)))  # front cap
    mesh = bpy.data.meshes.new(name + '_mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj = _finish(obj, material, smooth=True, weighted=False)
    # keep caps flat; the long lofted skin stays perfectly smooth
    obj.data.polygons[-1].use_smooth = False
    obj.data.polygons[-2].use_smooth = False
    return obj


def arc_moulding(name, material, *, ax, wz, radius, radial_half, width_half, y_center,
                 start_deg, end_deg, n_theta=76, n_phi=20, power=2.0):
    """Swept wheel-arch section around the XZ plane, with rounded ends.

    radius is the centreline radius; radial_half is section thickness in the wheel plane and
    width_half is its depth along the axle axis. The superellipse power gives a tailored
    squircle profile instead of a plain pipe.
    """
    verts = []
    for i in range(n_theta + 1):
        theta = math.radians(start_deg + (end_deg - start_deg) * i / n_theta)
        ct, st = math.cos(theta), math.sin(theta)
        for j in range(n_phi):
            phi = 2.0 * math.pi * j / n_phi
            cp, sp = math.cos(phi), math.sin(phi)
            dr = radial_half * math.copysign(abs(cp) ** (2.0 / power), cp)
            dy = width_half * math.copysign(abs(sp) ** (2.0 / power), sp)
            rr = radius + dr
            verts.append(((ax + rr * ct) * 0.001, (y_center + dy) * 0.001, (wz + rr * st) * 0.001))
    faces = []
    for i in range(n_theta):
        for j in range(n_phi):
            j2 = (j + 1) % n_phi
            faces.append((i * n_phi + j, i * n_phi + j2, (i + 1) * n_phi + j2, (i + 1) * n_phi + j))
    faces.append(tuple(reversed(range(n_phi))))
    faces.append(tuple(n_theta * n_phi + j for j in range(n_phi)))
    mesh = bpy.data.meshes.new(name + '_mesh')
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    obj = _finish(obj, material, smooth=True, weighted=False)
    obj.data.polygons[-1].use_smooth = False
    obj.data.polygons[-2].use_smooth = False
    return obj


def R_for_normal(normal: str) -> Matrix:
    cols = {
        '-Y': [(1, 0, 0), (0, 0, 1), (0, -1, 0)],
        '+Y': [(-1, 0, 0), (0, 0, 1), (0, 1, 0)],
        '+X': [(0, 1, 0), (0, 0, 1), (1, 0, 0)],
        '-X': [(0, -1, 0), (0, 0, 1), (-1, 0, 0)],
    }[normal]
    return Matrix(cols).transposed()


def text_mesh(name: str, body: str, size_mm: float, loc_mm: tuple, normal: str, material: bpy.types.Material,
              *, font=F_SEGOE_SB, extrude_mm=3.5, bevel_mm=0.35, resolution=3, spacing=1.0):
    key = str(font)
    if key not in FONT_CACHE:
        FONT_CACHE[key] = bpy.data.fonts.load(str(font))
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.font = FONT_CACHE[key]
    cu.size = size_mm * 0.001
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude_mm * 0.001
    cu.bevel_depth = bevel_mm * 0.001
    cu.bevel_resolution = 0
    cu.resolution_u = resolution
    cu.space_character = spacing
    obj = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(obj)
    trans = Matrix.Translation([v * 0.001 for v in loc_mm])
    obj.matrix_world = trans @ R_for_normal(normal).to_4x4()
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.active_object
    obj.data.materials.append(material)
    # After conversion faces carry decent normals; set smooth only for the rounded side strokes.
    for p in obj.data.polygons:
        p.use_smooth = True
    # Mark flat caps + bevel sharper than the gently curved stems.
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28), keep_sharp_edges=True)
    except Exception:
        pass
    MODEL_OBJS.append(obj)
    return obj


# ---------------------------------------------------------------------------- external dimensions
L, W = 4000.0, 2000.0
Z_FLOOR = 750.0
Z_TOP = 3000.0
CX = [522.5, 1507.5, 2492.5, 3477.5]
DOOR_X0 = [c - 325 for c in CX]
DOOR_X1 = [c + 325 for c in CX]


# ============================================================================ main exterior shell
body_shell = rounded_box('PW_body_shell', (4000, 2000, 2280), (2000, 1000, 1840), M_PEARL, bevel=67, segments=6)
# Apply the GRP soft edge before carving the eight real doorway alcoves. The closed doors entirely
# cover these openings; once a door swings outward the illuminated cabin interior is revealed.
apply_modifiers(body_shell)


def build_doorway_cutters():
    cutters = []
    for row, ysurf, inward in ((0, 0.0, 1), (1, 2000.0, -1)):
        for bay, cx in enumerate(CX):
            # cavity extends 120 mm outside the skin and 880 mm into the body
            y_a, y_b = sorted((ysurf - inward * 120.0, ysurf + inward * 880.0))
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx * 0.001, (y_a + y_b) * 0.0005, 1750.0 * 0.001))
            cut = bpy.context.active_object
            cut.name = f'TEMP_doorway_cutter_{row}_{bay}'
            cut.scale = (650.0 * 0.001, (y_b - y_a) * 0.001, 2000.0 * 0.001)
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            cut.data.materials.append(M_CABIN)
            cutters.append(cut)
    return cutters


for _cutter in build_doorway_cutters():
    bpy.context.view_layer.objects.active = body_shell
    _bo = body_shell.modifiers.new('Doorway', 'BOOLEAN')
    _bo.operation = 'DIFFERENCE'
    _bo.solver = 'EXACT'
    _bo.object = _cutter
    try:
        _bo.material_mode = 'TRANSFER'
    except Exception:
        pass
    bpy.ops.object.modifier_apply(modifier=_bo.name)
    bpy.data.objects.remove(_cutter, do_unlink=True)
# Refresh weighted normals after the Boolean so the GRP outer skin keeps clean highlights.
_wn = body_shell.modifiers.new('Doorway_weighted_normals', 'WEIGHTED_NORMAL')
_wn.keep_sharp = True
_wn.weight = 50

rounded_box('PW_roof_crown', (4200, 2160, 108), (2000, 1000, 2946), M_ROOF, bevel=48, segments=6)
rounded_box('PW_roof_brass_reveal', (4014, 2014, 22), (2000, 1000, 2897), M_BRASS_SATIN, bevel=9, segments=3)

# Low glossy skirt strips just above the chassis, behind the doors
for side, y_c in (('A', -11.0), ('B', 2011.0)):
    rounded_box(f'PW_lower_skirt_{side}', (3900, 42, 70), (2000, y_c, 742), M_GASKET, bevel=18, segments=4)

# Roof photovoltaic array — four framed monocrystalline modules in a symmetric 2 × 2 field.
# Frames are satin titanium; the laminate is a single shared texture (10 × 6 half-cut cells).
PV_FRAME_W, PV_FRAME_D = 1720.0, 930.0
PV_FRAME_Z = 3018.0
PV_TOP_Z = PV_FRAME_Z + 15.0
for pi, (pvx, pvy) in enumerate(((1110.0, 500.0), (1110.0, 1500.0), (2890.0, 500.0), (2890.0, 1500.0)), 1):
    rounded_box(f'PW_pv_{pi:02d}_frame', (PV_FRAME_W, PV_FRAME_D, 30), (pvx, pvy, PV_FRAME_Z), M_STEEL,
                bevel=11, segments=4)
    # tiny dark elastomer seat under the frame reads as a shadow gap above the roof crown
    rounded_box(f'PW_pv_{pi:02d}_bed', (PV_FRAME_W - 30, PV_FRAME_D - 30, 8), (pvx, pvy, 3001.5), M_GASKET,
                bevel=10, segments=3)
    # thin laminate plane, inset 24 mm from the frame on every side; UVs cover the full texture
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(pvx * 0.001, pvy * 0.001, (PV_TOP_Z + 1.8) * 0.001))
    lam = bpy.context.active_object
    lam.name = f'PW_pv_{pi:02d}_laminate'
    lam.scale = ((PV_FRAME_W - 48.0) * 0.001, (PV_FRAME_D - 48.0) * 0.001, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    _finish(lam, M_SOLAR, smooth=False, weighted=False)
    # four neat champagne mid-edge mounting clamps per module, pressing the frame to the roof rails
    for k, (dx, dy) in enumerate(((-842, 0), (842, 0), (0, -448), (0, 448)), 1):
        rounded_box(f'PW_pv_{pi:02d}_clamp_{k}', (44, 52, 16), (pvx + dx, pvy + dy, PV_TOP_Z + 3), M_BRASS_SATIN,
                    bevel=7, segments=3)


# ============================================================================ doors
def build_door(side: str, sign: int, ysurf: float, bay: int, n: int):
    cx = CX[bay]
    yg = lambda d: ysurf + sign * d
    start_idx = len(MODEL_OBJS)

    # dark shadow-gap surround built as four bars around a genuine open doorway (not a solid slab)
    for _gk, _gdims, _gloc in (
        ('l', (22, 26, 2024), (cx - 334.0, yg(0), 1750)),
        ('r', (22, 26, 2024), (cx + 334.0, yg(0), 1750)),
        ('t', (690, 26, 24), (cx, yg(0), 2750)),
        ('b', (690, 26, 24), (cx, yg(0), 750)),
    ):
        rounded_box(f'P{side}_door{n:02d}_shadow_gasket_{_gk}', _gdims, _gloc, M_GASKET, bevel=9.0, segments=4)
    # softly radiused leaf
    rounded_box(f'P{side}_door{n:02d}_leaf', (662, 52, 2001), (cx, yg(20), 1750.5), M_TEAL,
                bevel=19, segments=5)
    # tone-on-tone pressed inner panel
    rounded_box(f'P{side}_door{n:02d}_pressed_panel', (568, 13, 1672), (cx, yg(49), 1750), M_TEAL_PANEL,
                bevel=6, segments=4)

    # champagne medallion: torus ring, cabin number, tiny caption
    outer = yg(56.5)
    torus(f'P{side}_door{n:02d}_medallion_ring', 107, 8.5, (cx, outer, 2200), M_BRASS,
          major_seg=72, minor_seg=14)
    text_mesh(f'P{side}_door{n:02d}_number', f'{n:02d}', 156, (cx, yg(57.2), 2192), '-Y' if sign < 0 else '+Y',
              M_IVORY_TEXT, font=F_SEGOE_SB, extrude_mm=4.5, bevel_mm=0.45, resolution=4, spacing=1.0)
    text_mesh(f'P{side}_door{n:02d}_cabin_word', 'C A B I N', 26, (cx, yg(57.4), 2050),
              '-Y' if sign < 0 else '+Y', M_BRASS, font=F_SEGOE_SB, extrude_mm=2.2, bevel_mm=0.22,
              resolution=3, spacing=1.0)

    # hinges on the left stile, satin brass capsules
    for k, hz in enumerate((910, 1690, 2530), 1):
        rounded_box(f'P{side}_door{n:02d}_hinge_{k}', (29, 24, 124), (cx - 323, yg(54), hz), M_BRASS_SATIN,
                    bevel=10, segments=4)

    # handle backplate, lever and jewel indicator
    hx = cx + 228
    rounded_box(f'P{side}_door{n:02d}_handle_backplate', (37, 18, 190), (hx, yg(64), 1550), M_BRASS_SATIN,
                bevel=8.8, segments=4)
    rounded_box(f'P{side}_door{n:02d}_handle_lever', (150, 26, 28), (hx - 56, yg(78), 1588), M_BRASS,
                bevel=12.0, segments=4)
    cylinder(f'P{side}_door{n:02d}_handle_pivot', 18.5, 20, (hx, yg(80), 1588), M_BRASS_SATIN,
             axis='Y', vertices=40, bevel=4, segments=3)
    # occupancy jewel: brass bezel + luminous mint centre
    cylinder(f'P{side}_door{n:02d}_status_bezel', 19, 9, (hx, yg(65.5), 1688), M_BRASS,
             axis='Y', vertices=40, bevel=3, segments=3)
    cylinder(f'P{side}_door{n:02d}_status_glow', 12.2, 5.5, (hx, yg(72.5), 1688), M_MINT,
             axis='Y', vertices=36, bevel=2, segments=3)

    # dark louvre recess with five fine champagne blades
    rounded_box(f'P{side}_door{n:02d}_louvre_recess', (390, 8, 136), (cx, yg(59.5), 992), M_GASKET,
                bevel=4, segments=3)
    for k in range(5):
        zz = 946 + k * 26
        rounded_box(f'P{side}_door{n:02d}_louvre_blade_{k+1}', (354, 7, 7.2), (cx, yg(65.4), zz), M_BRASS_SATIN,
                    bevel=3.3, segments=3)

    # Everything except the stationary frame seal and hinge bodies becomes the rotating leaf group.
    moving = [o for o in MODEL_OBJS[start_idx:]
              if '_shadow_gasket' not in o.name and '_hinge_' not in o.name]
    RIG_DOORS[f'{side}_{n:02d}'] = {
        'side': side, 'n': n, 'row': 0 if side == 'A' else 1, 'sign': sign,
        'bay': bay, 'cx': cx, 'ysurf': ysurf, 'ysign': sign,
        'hinge': (cx - 323.0, yg(50.0), 1750.0), 'parts': moving, 'name': f'RIG_door_{side}_{n:02d}',
    }


for bay in range(4):
    build_door('A', -1, 0.0, bay, bay + 1)
    build_door('B', +1, 2000.0, bay, bay + 5)


# ============================================================================ brand plaque on the front
# a jewellery-like layered badge: champagne backplate, deep petrol enamel face, ivory lettering
rounded_box('PW_front_badge_brass_rim', (38, 1280, 448), (4001, 1000, 2345), M_BRASS, bevel=14, segments=5)
rounded_box('PW_front_badge_enamel', (48, 1238, 404), (4012, 1000, 2345), M_ROOF, bevel=18, segments=5)
text_mesh('PW_front_wordmark', 'AQUA 08', 178, (4037.0, 1000, 2362), '+X', M_IVORY_TEXT,
          font=F_SEGOE_SB, extrude_mm=5.0, bevel_mm=0.5, resolution=4, spacing=1.04)
text_mesh('PW_front_subline', 'M O B I L E   S A N I T A T I O N', 29, (4037.2, 1000, 2250), '+X', M_BRASS,
          font=F_SEGOE_SB, extrude_mm=2.5, bevel_mm=0.24, resolution=3, spacing=1.0)
# tiny three-droplet motif under the wordmark, reads as a water mark
for k, dy in enumerate((-24, 0, 24)):
    cylinder(f'PW_front_droplet_{k+1}', 5.2, 4, (4037.8, 1000 + dy, 2202), M_BRASS, axis='X', vertices=24,
             bevel=1.8, segments=2)

# subtle side marque on the cream band above the doors, both sides
for side, sign, ysurf in (('A', -1, 0.0), ('B', +1, 2000.0)):
    text_mesh(f'PW_side_{side}_marque', 'A Q U A   0 8', 54, (2000, ysurf + sign * 1.0, 2828),
              '-Y' if sign < 0 else '+Y', M_TEAL_TEXT, font=F_SEGOE_SB, extrude_mm=2.0, bevel_mm=0.22,
              resolution=3, spacing=1.0)


# ============================================================================ interactive rig helpers
def make_pivot(name, loc_mm):
    node = bpy.data.objects.new(name, None)
    node.empty_display_type = 'PLAIN_AXES'
    node.empty_display_size = 0.08
    scene.collection.objects.link(node)
    node.location = [v * 0.001 for v in loc_mm]
    return node


def attach_parts(parts, pivot):
    bpy.context.view_layer.update()
    inv = pivot.matrix_world.inverted()
    for part in parts:
        world = part.matrix_world.copy()
        part.parent = pivot
        part.matrix_parent_inverse = inv.copy()
        part.matrix_world = world
    bpy.context.view_layer.update()


# Each door leaf becomes a child of a vertical hinge empty named RIG_door_<side>_<nn>.
for _key, _info in RIG_DOORS.items():
    _pivot = make_pivot(_info['name'], _info['hinge'])
    attach_parts(_info['parts'], _pivot)
    _info['pivot'] = _pivot
    RIG_NODES.append(_pivot)


# ============================================================================ cabin interiors behind the doors
def build_cabin_interior(side, sign, ysurf, bay, n):
    """Small jewel-box restroom visible through a real carved doorway when the leaf opens."""
    cx = CX[bay]
    back = -sign  # +1 for row A (inward = increasing world Y), −1 for row B

    def wy(depth):
        return ysurf + back * depth

    # terrazzo-look non-slip floor tile and warm ceiling cove light
    rounded_box(f'PW_cabin_{n:02d}_floor', (632, 850, 14), (cx, wy(440), 758.5), M_CABIN_FLOOR, bevel=7, segments=3)
    rounded_box(f'PW_cabin_{n:02d}_ceiling_cove', (428, 52, 16), (cx, wy(248), 2727), M_WARM_LED, bevel=8, segments=3)
    rounded_box(f'PW_cabin_{n:02d}_ceiling_cove_trim', (454, 72, 10), (cx, wy(248), 2737), M_BRASS_SATIN, bevel=8, segments=3)
    # subtle wall-washer on the back wall above the mirror
    rounded_box(f'PW_cabin_{n:02d}_vanity_glow', (188, 28, 14), (cx + 230, wy(858), 2170), M_WARM_LED, bevel=7, segments=3)

    # compact ceramic WC, centred on the back wall
    cylinder(f'PW_cabin_{n:02d}_wc_pedestal', 108, 230, (cx, wy(665), 875), M_CERAMIC, vertices=44, bevel=20, segments=4)
    ellipsoid(f'PW_cabin_{n:02d}_wc_bowl', (342, 468, 250), (cx, wy(585), 1052), M_CERAMIC, segments=36, rings=20)
    rounded_box(f'PW_cabin_{n:02d}_wc_cistern', (340, 150, 490), (cx, wy(795), 1200), M_CERAMIC, bevel=31, segments=5)
    ellipsoid(f'PW_cabin_{n:02d}_wc_lid', (306, 410, 50), (cx, wy(568), 1180), M_CERAMIC, segments=32, rings=14)
    rounded_box(f'PW_cabin_{n:02d}_wc_flush', (132, 18, 58), (cx, wy(716), 1335), M_BRASS, bevel=8, segments=3)
    rounded_box(f'PW_cabin_{n:02d}_wc_flush_inset', (92, 9, 24), (cx, wy(704), 1335), M_TEAL, bevel=5, segments=3)

    # hand-rinse basin, brass mixer and backlit mirror on the right-hand side
    bx = cx + 230
    rounded_box(f'PW_cabin_{n:02d}_basin', (164, 205, 42), (bx, wy(756), 1545), M_CERAMIC, bevel=20, segments=5)
    ellipsoid(f'PW_cabin_{n:02d}_basin_inner', (122, 152, 15), (bx, wy(745), 1565), M_CABIN, segments=28, rings=12)
    cylinder(f'PW_cabin_{n:02d}_tap_body', 11, 95, (bx, wy(836), 1610), M_BRASS, vertices=28, bevel=4, segments=3)
    rounded_box(f'PW_cabin_{n:02d}_tap_spout', (17, 98, 17), (bx, wy(797), 1642), M_BRASS, bevel=7.5, segments=3)
    rounded_box(f'PW_cabin_{n:02d}_mirror_frame', (186, 16, 420), (bx, wy(871), 1938), M_BRASS, bevel=8, segments=4)
    rounded_box(f'PW_cabin_{n:02d}_mirror_glass', (154, 8, 382), (bx, wy(859.5), 1938), M_MIRROR, bevel=5.5, segments=3)
    # small brass robe hook beside the entrance
    cylinder(f'PW_cabin_{n:02d}_robe_hook', 18, 34, (cx - 270, wy(760), 1700), M_BRASS, axis='Y', vertices=28, bevel=8, segments=3)


for bay in range(4):
    build_cabin_interior('A', -1, 0.0, bay, bay + 1)
    build_cabin_interior('B', +1, 2000.0, bay, bay + 5)


# ============================================================================ retractable entry steps
def build_step_unit(side, sign, ysurf, bay, n):
    """Blue-grey steel pull-out folding ladder per door, styled after the supplied photo.

    Two nested box-section rails slide out of a graphite cassette under the sill. At their
    outboard end a transverse axle carries a three-rung ladder: thick rectangular side
    stringers and light galvanised tread plates with staggered rows of dark oval perforations.
    In the rig RIG_steps_* translates the sliding carriage and RIG_ladder_* is its hinged child,
    so the page can fold the ladder up for stowage and swing it down after the slide extends.
    """
    key = f'{side}_{n:02d}'
    cx = CX[bay]

    def wy(depth):
        return ysurf + sign * depth

    # Static slim graphite cassette tucked under the threshold; the ladder carriage emerges from it.
    rounded_box(f'PW_step_cassette_{side}_{n:02d}', (700, 72, 54), (cx, ysurf + sign * 10.0, 709), M_GASKET,
                bevel=14, segments=4)

    # ---- sliding carriage: telescoping rectangular rails and hinge cheeks -----------------
    start_idx = len(MODEL_OBJS)
    for rail, dx in (('l', -214.0), ('r', 214.0)):
        # outer guide sleeve
        rounded_box(f'PW_steps_{key}_rail_{rail}_sleeve', (54, 410, 54),
                    (cx + dx, wy(185.0), 704.0), M_STEP_FRAME, bevel=15.0, segments=4)
        # inner telescoping rail, a lighter galvanised finish
        rounded_box(f'PW_steps_{key}_rail_{rail}_slide', (40, 284, 40),
                    (cx + dx, wy(470.0), 700.0), M_STEP_TREAD, bevel=11.0, segments=4)
        # outboard hinge cheek
        rounded_box(f'PW_steps_{key}_hinge_cheek_{rail}', (70, 90, 68),
                    (cx + dx, wy(582.0), 678.0), M_STEP_FRAME, bevel=17.0, segments=4)
    # hinge axle + subtle brass end plugs tie the steel ladder into the AQUA palette
    HINGE_S, HINGE_Z = 590.0, 646.0
    DROP_MM, OUT_SHIFT_MM = 570.0, 105.0
    LADDER_LEN = math.hypot(DROP_MM, OUT_SHIFT_MM)
    cylinder(f'PW_steps_{key}_hinge_axle', 19.0, 484.0, (cx, wy(HINGE_S), HINGE_Z), M_STEP_PIN,
             axis='X', vertices=48, bevel=6.0, segments=3)
    for plug, dx in (('l', -248.0), ('r', 248.0)):
        cylinder(f'PW_steps_{key}_hinge_plug_{plug}', 24.0, 13.0, (cx + dx, wy(HINGE_S), HINGE_Z),
                 M_BRASS_SATIN, axis='X', vertices=36, bevel=4.0, segments=3)
    carriage_parts = [o for o in MODEL_OBJS[start_idx:]]

    # ---- hanging ladder frame, authored in its fully deployed pose ------------------------
    start_ladder = len(MODEL_OBJS)
    # rectangular side stringers follow the slightly outward-raked ladder plane
    ladder_center_d = 270.0
    rail_beta = math.atan2(-DROP_MM, sign * OUT_SHIFT_MM)
    rail_s = HINGE_S + OUT_SHIFT_MM * ladder_center_d / LADDER_LEN
    rail_z = HINGE_Z - DROP_MM * ladder_center_d / LADDER_LEN
    for stringer, dx in (('l', -224.0), ('r', 224.0)):
        rounded_box(f'PW_steps_{key}_stringer_{stringer}', (44, 592, 62),
                    (cx + dx, wy(rail_s), rail_z), M_STEP_FRAME,
                    bevel=13.0, segments=5, rot=(rail_beta, 0.0, 0.0))

    # three horizontal galvanised tread plates with staggered punched anti-slip ovals
    rungs = [('upper', 130.0), ('middle', 305.0), ('lower', 480.0)]
    for rung_name, d in rungs:
        s_rung = HINGE_S + OUT_SHIFT_MM * d / LADDER_LEN
        z_rung = HINGE_Z - DROP_MM * d / LADDER_LEN
        rounded_box(f'PW_steps_{key}_tread_{rung_name}', (460, 104, 20),
                    (cx, wy(s_rung), z_rung), M_STEP_TREAD, bevel=7.0, segments=4)
        for row, y_off in enumerate((-32.0, 0.0, 32.0)):
            xs = [(-160.0 + i * 40.0) for i in range(9)] if row == 1 else [(-180.0 + i * 40.0) for i in range(10)]
            for col, x_off in enumerate(xs, 1):
                oval_inset(f'PW_steps_{key}_perf_{rung_name}_{row}_{col:02d}', 18.0, 24.0,
                           (cx + x_off, wy(s_rung + y_off), z_rung + 11.4), M_STEP_PERF, vertices=14)
    ladder_parts = [o for o in MODEL_OBJS[start_ladder:]]

    # carriage pivot translates outward; hinged ladder pivot is nested below it
    carriage_pivot = make_pivot(f'RIG_steps_{key}', (cx, ysurf, 700.0))
    attach_parts(carriage_parts, carriage_pivot)
    ladder_pivot = make_pivot(f'RIG_ladder_{key}', (cx, wy(HINGE_S), HINGE_Z))
    attach_parts(ladder_parts, ladder_pivot)
    attach_parts([ladder_pivot], carriage_pivot)

    RIG_STEPS[key] = {
        'side': side, 'n': n, 'row': 0 if side == 'A' else 1, 'sign': sign,
        'bay': bay, 'cx': cx, 'ysurf': ysurf, 'name': carriage_pivot.name, 'pivot': carriage_pivot,
        'ladder_pivot': ladder_pivot, 'ladder_name': ladder_pivot.name,
        'parts': carriage_parts, 'ladder_parts': ladder_parts,
        'travel_mm': 600.0, 'drop_mm': DROP_MM, 'out_shift_mm': OUT_SHIFT_MM,
    }
    RIG_NODES.extend([carriage_pivot, ladder_pivot])


for bay in range(4):
    build_step_unit('A', -1, 0.0, bay, bay + 1)
    build_step_unit('B', +1, 2000.0, bay, bay + 5)


# ============================================================================ wheels, tyres and fenders
AXLES = (1650.0, 2330.0)
WHEEL_YC = (190.0, 1810.0)


def build_wheel(ax: float, wy: float, idx: str, outdir: int):
    wz = 298.0
    # tyre: fat cylinder with generous rounded shoulders
    cylinder(f'PW_tyre_{idx}', 298, 185, (ax, wy, wz), M_RUBBER, axis='Y', vertices=80, bevel=46, segments=6)
    yface = wy + outdir * 86.0
    # moulded sidewall rings
    torus(f'PW_tyre_ring_outer_{idx}', 251, 7.0, (ax, wy + outdir * 78.5, wz), M_RUBBER_DETAIL, axis='Y', major_seg=80, minor_seg=10)
    torus(f'PW_tyre_ring_inner_{idx}', 214, 3.0, (ax, wy + outdir * 86.0, wz), M_RUBBER_DETAIL, axis='Y', major_seg=72, minor_seg=8)
    # forged rim barrel and diamond-cut lip
    cylinder(f'PW_rim_barrel_{idx}', 199, 26, (ax, wy + outdir * 82.0, wz), M_ALLOY, axis='Y', vertices=72, bevel=7, segments=4)
    torus(f'PW_rim_lip_{idx}', 188, 8.0, (ax, wy + outdir * 91.0, wz), M_ALLOY, axis='Y', major_seg=80, minor_seg=12)
    cylinder(f'PW_rim_dark_well_{idx}', 174, 16, (ax, wy + outdir * 91.5, wz), M_ALLOY_DARK, axis='Y', vertices=72, bevel=5, segments=3)
    # six swept spokes, crisp machined faces
    for k in range(6):
        theta = math.radians(k * 60 + 30)
        rr = 113.0
        px = ax + math.cos(theta) * rr
        pz = wz + math.sin(theta) * rr
        rounded_box(f'PW_rim_spoke_{idx}_{k+1}', (135, 16, 30), (px, wy + outdir * 96.0, pz), M_ALLOY,
                    bevel=7.3, segments=4, rot=(0.0, -theta, 0.0))
    # champagne hub with enamel centre cap
    cylinder(f'PW_hub_{idx}', 66, 24, (ax, wy + outdir * 96.0, wz), M_BRASS, axis='Y', vertices=56, bevel=8, segments=4)
    cylinder(f'PW_hub_enamel_{idx}', 43, 12, (ax, wy + outdir * 108.0, wz), M_TEAL, axis='Y', vertices=48, bevel=5, segments=3)
    torus(f'PW_hub_ring_{idx}', 49, 3.0, (ax, wy + outdir * 112.0, wz), M_BRASS, axis='Y', major_seg=48, minor_seg=8)
    # five neat lug fasteners on a slightly outer circle
    for k in range(5):
        a = math.radians(k * 72 + 18)
        cylinder(f'PW_lug_{idx}_{k+1}', 9.0, 10, (ax + 74 * math.cos(a), wy + outdir * 106.0, wz + 74 * math.sin(a)),
                 M_ALLOY, axis='Y', vertices=24, bevel=2.5, segments=2)


for ai, ax in enumerate(AXLES, 1):
    for wi, wy in enumerate(WHEEL_YC):
        side = 'A' if wi == 0 else 'B'
        outdir = -1 if wi == 0 else +1
        build_wheel(ax, wy, f'{ai}_{side}', outdir)
        # Sculpted petrol-enamel wheel arches: a soft squircle sweep hugging each tyre,
        # finished with a fine satin-champagne brass pinstripe on the outboard shoulder.
        arch_y = wy + outdir * 100.0
        arc_moulding(f'PW_wheel_arch_{ai}_{side}', M_TEAL, ax=ax, wz=298.0, radius=335.0,
                     radial_half=35.0, width_half=110.0, y_center=arch_y, start_deg=-15.0, end_deg=195.0,
                     n_theta=84, n_phi=22, power=2.45)
        arc_moulding(f'PW_wheel_arch_pinstripe_{ai}_{side}', M_BRASS, ax=ax, wz=298.0, radius=335.0,
                     radial_half=6.0, width_half=5.2, y_center=arch_y + outdir * 106.6, start_deg=-9.0,
                     end_deg=189.0, n_theta=78, n_phi=12, power=2.0)

# axle tubes
for i, ax in enumerate(AXLES, 1):
    cylinder(f'PW_axle_{i}', 33, 1620, (ax, 1000, 298), M_CHASSIS, axis='Y', vertices=48, bevel=5, segments=2)


# ============================================================================ ladder frame and A-frame drawbar
for i, fy in enumerate((580.0, 1420.0), 1):
    rounded_box(f'PW_chassis_rail_{i}', (3840, 80, 120), (2000, fy, 600), M_CHASSIS, bevel=19, segments=4)
for i, xc in enumerate((150, 520, 980, 1450, 1920, 2390, 2860, 3330, 3770), 1):
    rounded_box(f'PW_chassis_crossmember_{i}', (64, 760, 84), (xc, 1000, 590), M_CHASSIS, bevel=15, segments=3)

# drawbar: two soft-edged beams converging at the coupler
for j, fy in enumerate((580.0, 1420.0)):
    p1 = Vector((3520.0, fy))
    p2 = Vector((4980.0, 1000.0))
    mid = (p1 + p2) / 2.0
    dv = p2 - p1
    length = dv.length
    ang = math.atan2(dv.y, dv.x)
    rounded_box(f'PW_drawbar_beam_{j+1}', (length, 96, 100), (mid.x, mid.y, 605), M_CHASSIS, bevel=28, segments=5,
                rot=(0.0, 0.0, ang))

# Aerodynamic front-drawbar overlay (“накладка на дышло”): a sculpted petrol-enamel fairing
# with a champagne brass dorsal spine. It starts flush against the front wall and tapers just
# before the jockey stem, so the coupling, jockey wheel and forward A-frame stay fully readable.
FAIRING_STATIONS = [
    (3975.0, 330.0, 625.0, 698.0),
    (4015.0, 352.0, 620.0, 726.0),
    (4130.0, 343.0, 617.0, 750.0),
    (4255.0, 312.0, 618.0, 766.0),
    (4375.0, 267.0, 622.0, 767.0),
    (4475.0, 211.0, 628.0, 753.0),
    (4545.0, 158.0, 634.0, 731.0),
    (4590.0, 102.0, 640.0, 708.0),
    (4618.0, 22.0, 650.0, 667.0),
]
FAIRING_RINGS = _dense_stations(FAIRING_STATIONS, 6)
lofted_shell('PW_drawbar_fairing', FAIRING_STATIONS, M_TEAL, n_theta=56, sub=6, power=2.35)


def _fairing_top(x):
    for a, b in zip(FAIRING_RINGS[:-1], FAIRING_RINGS[1:]):
        if a[0] <= x <= b[0]:
            t = (x - a[0]) / (b[0] - a[0])
            return a[3] * (1 - t) + b[3] * t
    return FAIRING_RINGS[-1][3]


spine_stations = []
for sx in range(4055, 4521, 18):
    tz = _fairing_top(float(sx))
    spine_stations.append((float(sx), 10.5, tz - 3.0, tz + 4.8))
lofted_shell('PW_drawbar_fairing_brass_spine', spine_stations, M_BRASS, n_theta=18, sub=1, power=2.0)

# front cross-tube / stiffener, polished coupler neck and ball head
rounded_box('PW_drawbar_front_member', (92, 1000, 112), (3700, 1000, 601), M_CHASSIS, bevel=25, segments=4)
rounded_box('PW_drawbar_coupler_neck', (202, 88, 82), (5078, 1000, 609), M_CHASSIS, bevel=27, segments=4)
sphere('PW_coupler_ball_head', 61, (5160, 1000, 610), M_STEEL, segments=40, rings=20)
cylinder('PW_coupler_collar', 47, 34, (5115, 1000, 610), M_BRASS_SATIN, axis='X', vertices=48, bevel=8, segments=3)
# small safety-socket accent on the beam
cylinder('PW_drawbar_socket', 21, 75, (4570, 895, 606), M_STEEL, axis='Y', vertices=32, bevel=5, segments=2)

# jockey assembly: titanium stem, alloy/brass wheel and brass winding handle
cylinder('PW_jockey_stem', 23, 900, (4650, 1000, 562), M_STEEL, axis='Z', vertices=40, bevel=6, segments=3)
rounded_box('PW_jockey_clamp', (120, 108, 95), (4650, 1000, 610), M_CHASSIS, bevel=25, segments=4, )
cylinder('PW_jockey_handle_bar', 12, 150, (4595, 1000, 1020), M_STEEL, axis='X', vertices=28, bevel=4, segments=2)
torus('PW_jockey_crank_loop', 33, 8.0, (4525, 1000, 1020), M_BRASS, axis='Y', major_seg=40, minor_seg=12)
cylinder('PW_jockey_wheel_tyre', 110, 50, (4650, 1000, 110), M_RUBBER, axis='Y', vertices=64, bevel=22, segments=4)
cylinder('PW_jockey_wheel_rim', 74, 56, (4650, 1000, 110), M_ALLOY, axis='Y', vertices=48, bevel=15, segments=3)
cylinder('PW_jockey_wheel_hub', 36, 64, (4650, 1000, 110), M_BRASS, axis='Y', vertices=40, bevel=9, segments=3)


# ============================================================================ rear signature and service panel
for i, ly in enumerate((150.0, 1850.0), 1):
    rounded_box(f'PW_rear_lamp_housing_{i}', (31, 122, 314), (-9, ly, 1118), M_GASKET, bevel=14, segments=4)
    rounded_box(f'PW_rear_ruby_bar_{i}', (12, 72, 196), (-25.0, ly, 1075), M_RED, bevel=5.5, segments=3)
    rounded_box(f'PW_rear_amber_bar_{i}', (12, 72, 34), (-25.0, ly, 1210), M_AMBER, bevel=5.0, segments=3)
    # little reverse-light pearl below the signature
    rounded_box(f'PW_rear_reverse_lens_{i}', (10, 46, 18), (-24.5, ly, 976), M_IVORY_TEXT, bevel=4.0, segments=3)

# service panel: brass surround, graphite enamel hatch, smoked status display
rounded_box('PW_rear_service_surround', (18, 690, 1540), (-3, 1000, 1620), M_BRASS_SATIN, bevel=10, segments=3)
rounded_box('PW_rear_service_hatch', (29, 640, 1490), (-12, 1000, 1620), M_ROOF, bevel=15, segments=4)
rounded_box('PW_rear_display_bezel', (11, 318, 180), (-29.5, 1000, 2110), M_BRASS, bevel=5.4, segments=3)
rounded_box('PW_rear_display_glass', (7, 286, 148), (-36.5, 1000, 2110), M_DISPLAY, bevel=4.5, segments=3)
text_mesh('PW_rear_display_text', '08   READY', 43, (-40.5, 1000, 2111), '-X', M_MINT_DIGITS,
          font=F_SEGOE_SB, extrude_mm=1.2, bevel_mm=0.12, resolution=3)
text_mesh('PW_rear_service_word', 'S E R V I C E', 35, (-27.0, 1000, 2260), '-X', M_BRASS,
          font=F_SEGOE_SB, extrude_mm=2.0, bevel_mm=0.2, resolution=3)
for k, (dy, mat, rr) in enumerate(((-92, M_MINT, 13), (-22, M_BRASS, 13), (48, M_AMBER, 13))):
    cylinder(f'PW_rear_indicator_{k+1}', rr, 10, (-29.0, 1000 + dy, 1910), mat, axis='X', vertices=32, bevel=3.5, segments=3)
    # tiny bezel disc behind each jewel
    cylinder(f'PW_rear_indicator_bezel_{k+1}', rr + 6, 7, (-26.0, 1000 + dy, 1910), M_BRASS, axis='X', vertices=32, bevel=2.2, segments=2)
# water and waste service caps with engraved-style letters via raised capsules
for k, (dy, label) in enumerate(((-105, 'H2O'), (105, 'OUT'))):
    cylinder(f'PW_rear_cap_bezel_{k+1}', 49, 17, (-29.0, 1000 + dy, 1500), M_BRASS, axis='X', vertices=40, bevel=5, segments=3)
    cylinder(f'PW_rear_cap_{k+1}', 37, 22, (-33.0, 1000 + dy, 1500), M_IVORY_TEXT if k == 0 else M_GASKET, axis='X',
             vertices=36, bevel=5, segments=3)
    text_mesh(f'PW_rear_cap_text_{k+1}', label, 22, (-45.1, 1000 + dy, 1500), '-X', M_TEAL_TEXT if k == 0 else M_BRASS,
              font=F_SEGOE_SB, extrude_mm=1.3, bevel_mm=0.12, resolution=3)
# a small model designation on the rear shoulder
text_mesh('PW_rear_wordmark', 'AQUA 08', 55, (-1.6, 1000, 2510), '-X', M_TEAL_TEXT,
          font=F_SEGOE_SB, extrude_mm=2.4, bevel_mm=0.24, resolution=3, spacing=1.03)
# underrun bumper with a satin champagne insert
rounded_box('PW_rear_underrun', (95, 1660, 96), (-32, 1000, 572), M_CHASSIS, bevel=24, segments=4)
rounded_box('PW_rear_underrun_inlay', (17, 1180, 26), (-82, 1000, 598), M_BRASS_SATIN, bevel=7, segments=3)
for i, by in enumerate((690.0, 1310.0), 1):
    # forged brackets visually tie the underrun beam to the rear crossmember
    rounded_box(f'PW_rear_underrun_bracket_{i}', (172, 72, 62), (32, by, 598), M_CHASSIS, bevel=20, segments=4)
# reflectors low on the rear corners
for i, ly in enumerate((95.0, 1905.0), 1):
    rounded_box(f'PW_rear_side_reflector_{i}', (14, 36, 86), (-8, ly, 802), M_REFLECTOR, bevel=7, segments=3)


# ============================================================================ export only the model objects
# Merge for an efficient web draw graph: keep the 24 animated pivots intact, but collapse
# children into one multi-material mesh per door / carriage / hanging ladder. Static geometry
# becomes one further mesh: 25 meshes + 24 pivots in total.
def join_group(name, objs):
    if len(objs) == 1:
        objs[0].name = name
        return objs[0]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    return joined


for _obj in list(MODEL_OBJS):
    if len(_obj.modifiers):
        apply_modifiers(_obj)

_animated_names = set()
for _info in RIG_DOORS.values():
    _animated_names.update(o.name for o in _info['parts'])
for _info in RIG_STEPS.values():
    _animated_names.update(o.name for o in _info['parts'])
    _animated_names.update(o.name for o in _info['ladder_parts'])
_static_parts = [o for o in MODEL_OBJS if o.name not in _animated_names]
_final_meshes = [join_group('PW_AQUA08_static_body', _static_parts)]
for _key, _info in RIG_DOORS.items():
    _joined = join_group(f'PW_doorleaf_{_key}', _info['parts'])
    _info['parts'] = [_joined]
    _final_meshes.append(_joined)
for _key, _info in RIG_STEPS.items():
    _joined = join_group(f'PW_stepset_{_key}', _info['parts'])
    _info['parts'] = [_joined]
    _final_meshes.append(_joined)
    _joined_ladder = join_group(f'PW_ladder_{_key}', _info['ladder_parts'])
    _info['ladder_parts'] = [_joined_ladder]
    _final_meshes.append(_joined_ladder)
MODEL_OBJS[:] = [o for o in _final_meshes if o is not None and o.name in bpy.data.objects]

RIG_NODES[:] = [o for o in RIG_NODES if o is not None and o.name in bpy.data.objects]
print(f'MODEL OBJECTS: {len(MODEL_OBJS)} meshes + {len(RIG_NODES)} rig pivots')
# Deselect everything, select only model geometry, keep one active object for the exporter context.
bpy.ops.object.select_all(action='DESELECT')
for o in MODEL_OBJS + RIG_NODES:
    o.select_set(True)
bpy.context.view_layer.objects.active = MODEL_OBJS[0]
bpy.context.view_layer.update()

# scene-level metadata travels to GLB extras
scene['asset_name'] = 'AQUA 08 — toilet trailer TP-4208, website exterior visualisation'
scene['nominal_body_mm'] = '4000 x 2000 x 3000'
scene['nominal_overall_length_mm'] = '5220'
scene['note'] = 'Artistic exterior visualisation based on technical proposal TP-4208. Not for manufacturing.'
scene['interactivity'] = 'RIG_door_* rotate about local vertical axis; RIG_steps_* sliding carriages translate outward; nested RIG_ladder_* pivots fold the perforated steel ladders. Frontend drives everything.'

export_kwargs = dict(
    filepath=str(OUT), export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
    export_materials='EXPORT', export_cameras=False, export_lights=False, export_animations=False,
    export_extras=True, export_texcoords=True, export_tangents=False, export_attributes=False,
)
try:
    bpy.ops.export_scene.gltf(**export_kwargs)
except TypeError as exc:
    print('EXPORT KWARG ISSUE', exc)
    for key in ('export_attributes', 'export_extras', 'export_texcoords', 'export_tangents'):
        export_kwargs.pop(key, None)
    bpy.ops.export_scene.gltf(**export_kwargs)
print('EXPORTED', OUT, OUT.stat().st_size)

if '--blend' in sys.argv:
    blend_path = ROOT / '_review' / 'AQUA08_model.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print('SAVED BLEND', blend_path)
