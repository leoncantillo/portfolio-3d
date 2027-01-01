# blender -b --factory-startup --python-exit-code 1 --python tools/build_workshop.py -- out.glb
# The workshop: a cabin with an open porch, the pedestals of its projects, and one carved
# wooden figure per project with a working mechanism. Same conventions as build_dock.py: one
# object per material under a named root, materials carry only a name.
#
# Everything here is authored in game coordinates (x right, y up) with its front at +z.
#   Workshop        turned half a turn on export: the game expects its open side at -z
#   Pedestal        origin on the ground, top at y = 0.9
#   Figure_<slug>   origin on top of the pedestal, front at +z; Figure_default is for new projects
# The moving parts are nodes of their own inside a figure, with the origin at the pivot, and
# their prefix tells the game how they move:
#   Spin_ about y    Turn_ about z    Swing_ about z, rising from rest    Beat_ in size    Bob_ up and down
import math
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

out = sys.argv[sys.argv.index('--') + 1]
rng = random.Random(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}
movers = {}  # node -> (figure, pivot); its geometry is relative to the pivot

# Preview colours, close to the game's; distinct, or the optimiser would merge materials.
# All are names of propMaterials() in src/toon.ts.
COLORS = {
    'bark': 0x6e4a32, 'wood': 0xa77b52, 'wood_light': 0xc59a68, 'stone': 0xa9b2a3, 'stone_dark': 0x7f897d,
    'metal': 0x6d7675, 'steel': 0xb4bcbc, 'roof': 0x9a4f35, 'roof_dark': 0x7d3d2c, 'cream': 0xe8dcc0,
    'moss': 0x78945b, 'leaf': 0x4f7544, 'rubber': 0x2b2f33, 'screen': 0x223250, 'brass': 0xd9a441,
    'cable': 0x2f4a44, 'glow': 0x9af0e2, 'warm': 0xffc877, 'brick': 0xb5452f, 'coal': 0x2f3033, 'chalk': 0xe6e2d8,
}


def material(name):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        rgb = [((COLORS[name] >> shift) & 255) / 255 for shift in (16, 8, 0)]
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1)
    return mat


def part(root, name):
    return parts.setdefault((root, name), bmesh.new())


def merge(root, mat, tmp):
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    mesh = bpy.data.meshes.new('tmp')
    tmp.to_mesh(mesh)
    tmp.free()
    part(root, mat).from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


# --- Shapes ------------------------------------------------------------------------------
def box(root, mat, at, size, rot=(0, 0, 0), bevel=0.0, frame=None):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    if bevel:
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect='EDGES')
    matrix = Matrix.LocRotScale(Vector(at), Euler(rot), None)
    bmesh.ops.transform(tmp, matrix=frame @ matrix if frame else matrix, verts=tmp.verts)
    merge(root, mat, tmp)


def rod(root, mat, a, b, r1, r2=None, sides=8):
    """A closed cylinder or cone from a to b."""
    a, b = Vector(a), Vector(b)
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=sides, radius1=r1, radius2=r1 if r2 is None else r2,
                          depth=(b - a).length)
    turn = Vector((0, 0, 1)).rotation_difference(b - a).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ turn, verts=tmp.verts)
    merge(root, mat, tmp)


def tube(root, mat, points, radius, sides=5, closed=False):
    """A cable through the points; closed makes a hoop."""
    points = [Vector(p) for p in points]
    n = len(points)
    tmp = bmesh.new()
    rings = []
    side = None
    for i, p in enumerate(points):
        ahead = points[(i + 1) % n] if closed else points[min(i + 1, n - 1)]
        behind = points[i - 1] if closed else points[max(i - 1, 0)]
        along = (ahead - behind).normalized()
        side = along.orthogonal().normalized() if side is None else (side - along * side.dot(along)).normalized()
        other = along.cross(side)
        rings.append([tmp.verts.new(p + (side * math.cos(a) + other * math.sin(a)) * radius)
                      for a in (math.tau * k / sides for k in range(sides))])
    for a, b in zip(rings, rings[1:] + rings[:1] if closed else rings[1:]):
        for k in range(sides):
            tmp.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    if not closed:
        tmp.faces.new(rings[0])
        tmp.faces.new(rings[-1])
    merge(root, mat, tmp)


def ring(root, mat, at, radius, thickness, segments=8, axis=(0, 1, 0), sides=3):
    """A hoop around an axis, upright by default."""
    axis = Vector(axis).normalized()
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    tube(root, mat, [Vector(at) + (side * math.cos(a) + other * math.sin(a)) * radius
                     for a in (math.tau * i / segments for i in range(segments))], thickness, sides, closed=True)


def hull(root, mat, points):
    tmp = bmesh.new()
    for p in points:
        tmp.verts.new(p)
    result = bmesh.ops.convex_hull(tmp, input=tmp.verts[:])
    spare = {g for g in result['geom_interior'] + result['geom_unused'] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(tmp, geom=list(spare), context='VERTS')
    merge(root, mat, tmp)


def leaf(root, mat, base, direction, up, length, width):
    """A folded leaf: four triangles, closed, so it shows from both sides."""
    base, direction, up = Vector(base), Vector(direction).normalized(), Vector(up)
    side = direction.cross(up).normalized()
    up = side.cross(direction)
    tmp = bmesh.new()
    a = tmp.verts.new(base)
    tip = tmp.verts.new(base + direction * length - up * length * 0.12)
    sides = [tmp.verts.new(base + direction * length * 0.42 + side * s * width / 2 - up * width * 0.28) for s in (-1, 1)]
    for face in ((a, tip, sides[0]), (a, tip, sides[1]), (a, sides[0], sides[1]), (tip, sides[0], sides[1])):
        tmp.faces.new(face)
    merge(root, mat, tmp)


def solid(root, mat, outline, layers, frame=Matrix.Identity(4)):
    """A flat outline (x, y) given thickness: one copy per (z, scale) layer, back to front."""
    tmp = bmesh.new()
    rings = [[tmp.verts.new(frame @ Vector((x * k, y * k, z))) for x, y in outline] for z, k in layers]
    n = len(outline)
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            tmp.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.triangulate(tmp, faces=[tmp.faces.new(rings[0]), tmp.faces.new(rings[-1])])
    merge(root, mat, tmp)


def ball(root, mat, at, radius, subdivisions=2, size=(1, 1, 1)):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=radius)
    bmesh.ops.transform(tmp, matrix=Matrix.LocRotScale(Vector(at), None, Vector(size)), verts=tmp.verts)
    merge(root, mat, tmp)


def gear(root, mat, radius, depth, teeth, frame=Matrix.Identity(4)):
    outline = []
    for i in range(teeth):
        for turn, r in ((-0.32, 0.8), (-0.2, 1), (0.2, 1), (0.32, 0.8)):
            a = math.tau * (i + turn) / teeth
            outline.append((math.cos(a) * radius * r, math.sin(a) * radius * r))
    solid(root, mat, outline, ((-depth / 2, 1), (depth / 2, 1)), frame)


def shift(x, y, z, turn=0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, 'Y')


def mover(name, figure, pivot):
    movers[name] = (figure, Vector(pivot))
    return name


# --- Cabin ---------------------------------------------------------------------------------
S = 'Workshop'
FLOOR, EAVE, RIDGE, HALF = 0.22, 2.6, 5.7, 3.1
BACK, FRONT, PORCH = -2.85, 1.7, 2.85
SLOPE = math.atan2(RIDGE - EAVE, HALF)


def roof_y(x):
    return RIDGE - abs(x) * math.tan(SLOPE)


box(S, 'stone_dark', (0, -0.1, 0), (5.9, 0.4, 5.8))
for i in range(14):
    z = -2.95 + (i + 0.5) * 6 / 14
    box(S, 'wood_light' if i % 3 == 1 else 'wood', (0, FLOOR - 0.04, z), (6.1, 0.1, 6 / 14 - 0.02))
box(S, 'bark', (0, 0.0, 3.1), (2.2, 0.24, 0.34))

for x in (-2.85, 2.85):
    for z, top in ((BACK, 2.6), (FRONT, 2.6), (PORCH, 2.5)):
        box(S, 'bark', (x, top / 2, z), (0.28, top, 0.28))
    box(S, 'bark', (x * 0.97, 2.58, (BACK + FRONT) / 2), (0.24, 0.2, FRONT - BACK + 0.5))
# Side and back walls: thick boards, each a little different.
for i in range(6):
    y = FLOOR + 0.2 + i * 0.4
    mat = 'wood_light' if i % 3 == 1 else 'wood'
    for s in (-1, 1):
        box(S, mat, (s * 2.84, y, (BACK + FRONT) / 2), (0.14 + rng.uniform(0, 0.06), 0.385, FRONT - BACK))
    box(S, mat, (0, y, BACK), (5.7, 0.385, 0.14 + rng.uniform(0, 0.06)))
for s in (-1, 1):
    box(S, 'bark', (s * 2.9, 1.6, -0.7), (0.24, 1.0, 1.3))
    box(S, 'warm', (s * 2.93, 1.6, -0.7), (0.24, 0.8, 1.1))
    box(S, 'bark', (s * 2.95, 1.6, -0.7), (0.24, 0.07, 1.1))
    box(S, 'bark', (s * 2.95, 1.6, -0.7), (0.24, 0.8, 0.07))

# Gables: boards up to the roof, with the frame of the reference on the front one.
for z in (BACK, FRONT - 0.2):
    for i in range(6):
        lo, hi = 2.6 + i * 0.46, 2.6 + (i + 1) * 0.46 - 0.02
        wide = [(RIDGE - 0.16 - y) / math.tan(SLOPE) for y in (lo, hi)]
        hull(S, 'wood_light' if i % 3 == 1 else 'wood',
             [(s * max(w, 0.02), y, z + d) for y, w in ((lo, wide[0]), (hi, wide[1])) for s in (-1, 1) for d in (-0.06, 0.06)])
box(S, 'bark', (0, 3.3, FRONT + 0.02), (4.7, 0.24, 0.24))
box(S, 'bark', (0, 4.4, FRONT), (0.22, 2.3, 0.2))
for s in (-1, 1):
    rod(S, 'bark', (s * 0.1, 3.4, FRONT), (s * 1.25, 4.35, FRONT), 0.1, sides=4)
    for z in (FRONT + 0.14, BACK - 0.25):  # barge boards
        frame = Matrix.Translation((0, RIDGE, z)) @ Matrix.Rotation(-s * SLOPE, 4, 'Z')
        box(S, 'bark', (s * 2.28, -0.02, 0), (4.5, 0.3, 0.1), frame=frame)

# Roof: rows of uneven shingles over a slab.
LONG = HALF / math.cos(SLOPE)
Z0, Z1 = BACK - 0.25, FRONT + 0.14
for s in (-1, 1):
    down = Vector((s * math.cos(SLOPE), -math.sin(SLOPE), 0))
    normal = Vector((s * math.sin(SLOPE), math.cos(SLOPE), 0))
    frame = Matrix.Translation((0, RIDGE, 0)) @ Matrix((down, normal, down.cross(normal))).transposed().to_4x4()
    mid = s * (Z0 + Z1) / 2
    box(S, 'bark', (LONG / 2, -0.04, mid), (LONG, 0.1, Z1 - Z0 - 0.04), frame=frame)
    for row in range(7):
        cuts = [Z0] + [Z0 + (Z1 - Z0) * (k + (0.5 if row % 2 else 0) + rng.uniform(-0.12, 0.12)) / 5
                       for k in range(0 if row % 2 else 1, 5)] + [Z1]
        for lo, hi in zip(cuts, cuts[1:]):
            size = LONG / 7 + 0.12 + rng.uniform(0, 0.08)
            box(S, 'roof_dark' if rng.random() < 0.25 else 'roof', (row * LONG / 7 + size / 2, 0.055, s * (lo + hi) / 2),
                (size, 0.09, hi - lo - 0.015), (0, 0, -0.1), frame=frame)
box(S, 'roof_dark', (0, RIDGE + 0.1, (Z0 + Z1) / 2), (0.4, 0.16, Z1 - Z0 + 0.1), bevel=0.05)

# The porch roof leans to the visitor, so its solar panels are in plain sight.
PITCH = math.atan2(0.95, 1.55)
AWNING = Matrix.Translation((0, 2.93, 2.47)) @ Matrix.Rotation(PITCH, 4, 'X')
box(S, 'bark', (0, 2.42, PORCH), (6.0, 0.2, 0.24))
for i in range(12):
    box(S, 'roof' if i % 2 else 'roof_dark', (-2.78 + i * 5.56 / 11, 0, 0), (0.49, 0.1, 1.86 + rng.uniform(0, 0.06)), frame=AWNING)
for s in (-1, 1):
    x = s * 1.5
    box(S, 'steel', (x, 0.12, 0.07), (2.5, 0.07, 1.46), frame=AWNING)
    box(S, 'screen', (x, 0.15, 0.07), (2.38, 0.05, 1.34), frame=AWNING)
    for k in range(1, 4):
        box(S, 'steel', (x - 1.19 + k * 0.595, 0.175, 0.07), (0.03, 0.02, 1.34), frame=AWNING)
    box(S, 'steel', (x, 0.175, 0.07), (2.38, 0.02, 0.03), frame=AWNING)
    rod(S, 'bark', (s * 2.85, 1.75, PORCH), (s * 2.2, 2.4, PORCH), 0.07, sides=4)

# Railing, open in the middle.
for s in (-1, 1):
    box(S, 'bark', (s * 1.25, 0.62, PORCH), (0.16, 0.9, 0.16))
    box(S, 'wood_light', (s * 2.05, 0.98, PORCH), (1.7, 0.09, 0.16))
    for k in range(4):
        box(S, 'wood', (s * (1.53 + k * 0.33), 0.6, PORCH), (0.09, 0.75, 0.07))

# The sign of the house: a brass gear around a lit window.
SIGN = shift(0, 4.35, FRONT + 0.16)
gear(S, 'brass', 0.5, 0.12, 10, SIGN)
rod(S, 'bark', SIGN @ Vector((0, 0, 0)), SIGN @ Vector((0, 0, 0.09)), 0.32, sides=12)
rod(S, 'glow', SIGN @ Vector((0, 0, 0)), SIGN @ Vector((0, 0, 0.12)), 0.24, sides=12)

# Forge and chimney.
CX, CZ = -1.75, -1.95
box(S, 'stone_dark', (CX, 0.75, CZ), (1.7, 1.1, 1.4), bevel=0.06)
box(S, 'coal', (CX, 0.85, CZ + 0.69), (0.95, 0.6, 0.08))
box(S, 'warm', (CX, 0.72, CZ + 0.72), (0.75, 0.3, 0.08))
hull(S, 'stone', [(CX + s * w, y, CZ + d * w * 0.8) for y, w in ((1.28, 0.8), (2.2, 0.42)) for s in (-1, 1) for d in (-1, 1)])
for i in range(7):
    w = 0.78 + rng.uniform(-0.04, 0.04)
    box(S, 'stone_dark' if i % 2 else 'stone', (CX, 2.4 + i * 0.5, CZ), (w, 0.5, w), bevel=0.04)
box(S, 'stone_dark', (CX, 5.7, CZ), (1.0, 0.18, 1.0), bevel=0.04)
box(S, 'coal', (CX, 5.8, CZ), (0.5, 0.06, 0.5))

# Work table, with a computer among the tools.
box(S, 'wood_light', (1.05, 1.05, 0.35), (2.5, 0.12, 1.0))
for x in (-0.1, 2.2):
    for z in (-0.05, 0.75):
        box(S, 'bark', (x, 0.6, z), (0.14, 0.8, 0.14))
box(S, 'metal', (1.55, 1.13, 0.3), (0.5, 0.05, 0.3))
box(S, 'metal', (1.55, 1.5, 0.2), (0.95, 0.62, 0.07), (-0.1, 0, 0))
box(S, 'screen', (1.55, 1.5, 0.235), (0.85, 0.52, 0.03), (-0.1, 0, 0))
for i, w in enumerate((0.5, 0.3, 0.6)):  # lines of code
    box(S, 'glow', (1.2 + w / 2, 1.64 - i * 0.13, 0.245 + i * 0.013), (w, 0.05, 0.03), (-0.1, 0, 0))
gear(S, 'brass', 0.17, 0.07, 8, shift(0.72, 1.3, 0.45, 0.3))
box(S, 'metal', (0.15, 1.2, 0.5), (0.3, 0.2, 0.24))  # vice
box(S, 'steel', (0.15, 1.36, 0.58), (0.34, 0.14, 0.08))
box(S, 'steel', (0.15, 1.36, 0.43), (0.34, 0.14, 0.08))
# Tools on the back wall, large enough to read from the path.
box(S, 'bark', (0.95, 2.05, BACK + 0.13), (2.9, 1.0, 0.08))
WALL = BACK + 0.2
hull(S, 'steel', [(x, y, WALL + d) for x, y in ((-0.3, 2.3), (-0.3, 2.0), (0.6, 2.25), (0.6, 2.13)) for d in (0, 0.05)])
box(S, 'brick', (-0.38, 2.15, WALL + 0.03), (0.18, 0.36, 0.1))
for x, top in ((1.05, 'metal'), (1.95, 'steel')):
    box(S, 'wood_light', (x, 2.0, WALL + 0.03), (0.08, 0.75, 0.07))
    box(S, top, (x, 2.36, WALL + 0.04), (0.38, 0.17, 0.13))

# On the porch: anvil on a stump, barrel, crate, and a pile of logs.
rod(S, 'bark', (-1.75, FLOOR, 1.75), (-1.75, 0.62, 1.75), 0.3, 0.26, 9)
rod(S, 'wood_light', (-1.75, 0.6, 1.75), (-1.75, 0.635, 1.75), 0.22, sides=9)
box(S, 'metal', (-1.75, 0.69, 1.75), (0.42, 0.12, 0.26))
box(S, 'metal', (-1.75, 0.8, 1.75), (0.24, 0.14, 0.18))
box(S, 'metal', (-1.75, 0.95, 1.75), (0.56, 0.18, 0.28))
rod(S, 'metal', (-1.48, 0.97, 1.75), (-1.1, 1.01, 1.75), 0.1, 0.02, 6)
for row, count in enumerate((3, 2, 1)):
    for k in range(count):
        x, y = -2.45 + (k - (count - 1) / 2) * 0.29, FLOOR + 0.16 + row * 0.25
        rod(S, 'bark', (x, y, -0.5), (x, y, 1.2 + rng.uniform(-0.05, 0.1)), 0.145, sides=8)
        rod(S, 'wood_light', (x, y, 1.2), (x, y, 1.33), 0.11, sides=8)
rod(S, 'wood', (2.3, FLOOR, 2.3), (2.3, 0.62, 2.3), 0.25, 0.32, 9)
rod(S, 'wood', (2.3, 0.62, 2.3), (2.3, 1.02, 2.3), 0.32, 0.25, 9)
for y, r in ((0.36, 0.3), (0.88, 0.3)):
    rod(S, 'metal', (2.3, y - 0.03, 2.3), (2.3, y + 0.03, 2.3), r + 0.005, sides=9)
CRATE = shift(1.55, FLOOR, 2.25, 0.25)
box(S, 'wood', (0, 0.27, 0), (0.5, 0.5, 0.5), frame=CRATE)
for s in (-1, 1):
    for y in (0.06, 0.48):
        box(S, 'wood_light', (0, y, s * 0.25), (0.56, 0.1, 0.06), frame=CRATE)
        box(S, 'wood_light', (s * 0.25, y, 0), (0.06, 0.1, 0.5), frame=CRATE)
# Lanterns on the porch beam.
for s in (-1, 1):
    x = s * 1.0
    rod(S, 'metal', (x, 2.12, PORCH), (x, 2.34, PORCH), 0.02, sides=4)
    rod(S, 'metal', (x, 1.98, PORCH), (x, 2.14, PORCH), 0.17, 0.04, 6)
    rod(S, 'warm', (x, 1.72, PORCH), (x, 1.98, PORCH), 0.1, 0.12, 6)
    rod(S, 'metal', (x, 1.66, PORCH), (x, 1.72, PORCH), 0.14, sides=6)

# Battery on the right front post; its cables leave for the pedestals like roots.
BX, BZ = 2.68, 3.06
box(S, 'metal', (BX, 1.45, BZ), (0.56, 0.84, 0.2), bevel=0.03)
box(S, 'screen', (BX, 1.45, BZ + 0.1), (0.42, 0.66, 0.03))
for i in range(4):
    box(S, 'glow' if i < 3 else 'metal', (BX, 1.23 + i * 0.145, BZ + 0.12), (0.3, 0.09, 0.02))
for s, mat in ((-1, 'brick'), (1, 'brass')):
    rod(S, mat, (BX + s * 0.14, 1.85, BZ), (BX + s * 0.14, 1.95, BZ), 0.045, sides=6)
tube(S, 'cable', [(2.3, 2.62, 3.15), (2.4, 2.35, 3.15), (2.5, 2.1, 3.08), (BX - 0.14, 1.92, BZ)], 0.03, 5)
for end, bend in (((1.3, -0.12, 3.2), 0.1), ((2.3, -0.12, 3.25), 0.02), ((3.1, -0.12, 3.2), -0.04)):
    a = Vector((BX + (end[0] - BX) * 0.12, 1.06, BZ))
    tube(S, 'cable', [a, (a.x, 0.55, BZ + 0.03), (a.x + (end[0] - a.x) * 0.3, 0.14 + bend, 3.14),
                      (a.x + (end[0] - a.x) * 0.7, 0.05, 3.2), end], 0.035, 5)

# --- Pedestal: a stump with a socket, plugged into the ground ----------------------------------
P = 'Pedestal'
SIDES = 12
bumps = [1 + rng.uniform(-0.05, 0.04) for _ in range(SIDES)]


def stump(mat, scale, y0, y1, flare=1.0):
    """Slices of the trunk, 1.0 m wide and 0.9 m deep at the top."""
    tmp = bmesh.new()
    rings = [[tmp.verts.new((math.cos(a) * 0.5 * k * b, y, math.sin(a) * 0.45 * k * b))
              for a, b in ((math.tau * i / SIDES, bumps[i]) for i in range(SIDES))]
             for y, k in ((y0, scale * flare), (y0 + (y1 - y0) * 0.3, scale * (1 + (flare - 1) * 0.3)), (y1, scale))]
    for a, b in zip(rings, rings[1:]):
        for k in range(SIDES):
            tmp.faces.new((a[k], a[(k + 1) % SIDES], b[(k + 1) % SIDES], b[k]))
    tmp.faces.new(rings[0])
    tmp.faces.new(rings[-1])
    merge(P, mat, tmp)


stump('bark', 1, -0.35, 0.87, 1.2)
for k, (mat, scale) in enumerate((('wood_light', 0.93), ('wood', 0.66), ('wood_light', 0.58), ('wood', 0.3), ('wood_light', 0.22))):
    stump(mat, scale, 0.8, 0.876 + k * 0.006)
for a in (0.35, 2.5, 3.6, 5.2):  # roots
    d = Vector((math.cos(a), 0, math.sin(a)))
    rod(P, 'bark', d * 0.38 + Vector((0, 0.36, 0)), d * 0.78 + Vector((0, -0.12, 0)), 0.15, 0.05, 6)
box(P, 'metal', (0, 0.6, 0.47), (0.34, 0.24, 0.12), (-0.05, 0, 0), bevel=0.02)
box(P, 'glow', (0, 0.66, 0.53), (0.22, 0.045, 0.02))
rod(P, 'metal', (0, 0.55, 0.5), (0, 0.55, 0.57), 0.05, sides=8)
tube(P, 'cable', [(0, 0.55, 0.54), (0.02, 0.53, 0.63), (0.07, 0.4, 0.66), (0.1, 0.2, 0.63), (0.16, 0.06, 0.7),
                  (0.27, 0.01, 0.82), (0.34, -0.14, 0.9)], 0.034, 6)

# --- VitaLink: a lantern with a beating heart, and its pulse on a screen ------------------------
F = 'Figure_vitalink-medical-campaigns'
rod(F, 'bark', (0, 0, 0), (0, 0.12, 0), 0.4, 0.36, 8)
rod(F, 'wood', (0, 0.12, 0), (0, 0.2, 0), 0.32, 0.3, 8)
for x in (-0.28, 0.28):
    for z in (-0.16, 0.16):
        rod(F, 'wood_light', (x, 0.15, z), (x, 0.95, z), 0.04, 0.035, 5)
box(F, 'wood', (0, 0.95, 0), (0.7, 0.09, 0.46), bevel=0.015)
hull(F, 'roof', [(s * w, y, d * w * 0.68) for y, w in ((0.99, 0.4), (1.17, 0.1)) for s in (-1, 1) for d in (-1, 1)])
ring(F, 'brass', (0, 1.21, 0), 0.06, 0.02, 8, (0, 0, 1), 4)
box(F, 'metal', (0, 0.57, -0.17), (0.56, 0.66, 0.05))
box(F, 'screen', (0, 0.57, -0.14), (0.5, 0.6, 0.03))
PULSE = ((-0.24, 0.3), (-0.12, 0.3), (-0.07, 0.4), (0, 0.235), (0.06, 0.34), (0.1, 0.3), (0.24, 0.3))
tube(F, 'glow', [(x, y + 0.03, -0.115) for x, y in PULSE], 0.014, 4)
for s in (-1, 1):  # electrodes
    tube(F, 'cable', [(s * 0.26, 0.9, 0), (s * 0.24, 0.78, 0.02), (s * 0.12, 0.68, 0.0)], 0.018, 5)
H = mover('Beat_Heart', F, (0, 0.63, 0.02))
HEART = [(0, 0.1), (0.05, 0.16), (0.11, 0.18), (0.17, 0.15), (0.195, 0.08), (0.17, 0.0), (0.1, -0.09), (0, -0.19)]
HEART += [(-x, y) for x, y in HEART[-2:0:-1]]
solid(H, 'brick', HEART, ((-0.07, 0.65), (-0.03, 1), (0.03, 1), (0.08, 0.65)))
box(H, 'glow', (0, 0.01, 0.085), (0.15, 0.045, 0.02))
box(H, 'glow', (0, 0.01, 0.085), (0.045, 0.15, 0.02))

# --- Solar system: an orrery with one arm per planet --------------------------------------------
F = 'Figure_3d-solar-system'
rod(F, 'bark', (0, 0, 0), (0, 0.1, 0), 0.4, 0.36, 10)
rod(F, 'wood', (0, 0.1, 0), (0, 0.34, 0), 0.2, 0.09, 8)
gear(F, 'brass', 0.3, 0.05, 12, Matrix.Translation((0, 0.14, 0)) @ Matrix.Rotation(math.pi / 2, 4, 'X'))
rod(F, 'brass', (0, 0.3, 0), (0, 0.8, 0), 0.03, sides=6)
ball(F, 'warm', (0, 0.9, 0), 0.17)
ring(F, 'brass', (0, 0.9, 0), 0.19, 0.016, 16, (0.25, 1, 0.3), 4)
box(F, 'screen', (0, 0.055, 0.37), (0.24, 0.07, 0.04))
box(F, 'glow', (0, 0.055, 0.392), (0.16, 0.02, 0.01))
# The longest arm is the lowest, so no planet's rod crosses another arm.
for name, reach, arm, angle, mat, r in (('Inner', 0.28, 0.62, 0.5, 'brick', 0.045), ('Middle', 0.41, 0.52, 2.9, 'leaf', 0.06),
                                         ('Outer', 0.59, 0.42, 5.3, 'cream', 0.07)):
    N = mover(f'Spin_{name}Planet', F, (0, arm, 0))
    d = Vector((math.cos(angle), 0, math.sin(angle))) * reach
    top = Vector((d.x, 0.9 - arm, d.z))
    rod(N, 'brass', (0, -0.035, 0), (0, 0.035, 0), 0.055, sides=8)
    rod(N, 'brass', (0, 0, 0), d, 0.016, sides=5)
    rod(N, 'brass', d - Vector((0, 0.016, 0)), top, 0.014, sides=5)
    ball(N, mat, top, r, 2 if r > 0.05 else 1)
    if name == 'Outer':
        ring(N, 'brass', top, 0.092, 0.011, 14, (0.3, 1, 0.2), 4)
    if name == 'Middle':
        ball(N, 'glow', top + Vector((0.02, 0.085, 0)), 0.022, 1)

# --- SGPM: the gate of a motorcycle park ---------------------------------------------------------
F = 'Figure_sgpm-parking-management-system'
box(F, 'bark', (0, 0.04, 0), (1.3, 0.08, 0.84), bevel=0.02)
box(F, 'rubber', (0.3, 0.085, 0), (0.62, 0.03, 0.84))
for z in (-0.3, 0, 0.3):
    box(F, 'chalk', (0.3, 0.1, z), (0.04, 0.01, 0.15))
box(F, 'wood', (-0.4, 0.38, -0.12), (0.42, 0.62, 0.42))
box(F, 'bark', (-0.4, 0.5, 0.1), (0.34, 0.27, 0.03))
box(F, 'screen', (-0.4, 0.5, 0.115), (0.28, 0.21, 0.03))
for y, w in ((0.55, 0.2), (0.49, 0.12)):
    box(F, 'glow', (-0.4, y, 0.132), (w, 0.022, 0.01))
box(F, 'roof', (-0.4, 0.72, -0.12), (0.54, 0.07, 0.54), bevel=0.01)
for x in (-0.48, -0.32):
    rod(F, 'metal', (x, 0.74, -0.12), (x, 0.88, -0.12), 0.015, sides=5)
box(F, 'metal', (-0.4, 1.04, -0.12), (0.4, 0.38, 0.06), bevel=0.015)
box(F, 'screen', (-0.4, 1.04, -0.09), (0.34, 0.32, 0.02))
for at, size in (((-0.47, 1.04), (0.045, 0.24)), ((-0.4, 1.14), (0.15, 0.045)), ((-0.4, 1.03), (0.15, 0.045)), ((-0.335, 1.085), (0.045, 0.14))):
    box(F, 'glow', (*at, -0.077), (*size, 0.012))
box(F, 'metal', (-0.08, 0.28, 0.26), (0.13, 0.42, 0.13), bevel=0.015)  # the motor of the arm
rod(F, 'warm', (-0.08, 0.49, 0.26), (-0.08, 0.55, 0.26), 0.04, sides=6)
tube(F, 'cable', [(-0.13, 0.14, 0.28), (-0.22, 0.1, 0.3), (-0.3, 0.12, 0.22), (-0.3, 0.2, 0.08)], 0.018, 5)
A = mover('Swing_Barrier', F, (-0.08, 0.4, 0.37))
rod(A, 'metal', (0, 0, -0.06), (0, 0, 0.04), 0.045, sides=8)
for i in range(6):
    box(A, 'brick' if i % 2 else 'chalk', (-0.06 + i * 0.125, 0, 0), (0.125, 0.06, 0.04))
box(A, 'metal', (-0.155, 0, 0), (0.08, 0.1, 0.07))
box(A, 'glow', (0.64, 0, 0.022), (0.05, 0.035, 0.012))
# A motorcycle waiting behind the arm; its front is +x here.
M = shift(0.3, 0.1, -0.13, -0.85)
for x in (-0.19, 0.19):
    ring(F, 'rubber', M @ Vector((x, 0.115, 0)), 0.088, 0.03, 10, M.to_3x3() @ Vector((0, 0, 1)), 5)
    rod(F, 'metal', M @ Vector((x, 0.115, -0.03)), M @ Vector((x, 0.115, 0.03)), 0.045, sides=6)
box(F, 'wood_light', (0, 0.18, 0), (0.24, 0.13, 0.09), bevel=0.02, frame=M)
box(F, 'brick', (0.05, 0.28, 0), (0.18, 0.1, 0.1), bevel=0.02, frame=M)
box(F, 'bark', (-0.13, 0.28, 0), (0.22, 0.05, 0.1), bevel=0.015, frame=M)
rod(F, 'metal', M @ Vector((0.19, 0.115, 0)), M @ Vector((0.11, 0.38, 0)), 0.02, sides=5)
rod(F, 'metal', M @ Vector((0.11, 0.38, -0.13)), M @ Vector((0.11, 0.38, 0.13)), 0.015, sides=5)
rod(F, 'warm', M @ Vector((0.13, 0.31, 0)), M @ Vector((0.2, 0.31, 0)), 0.045, sides=7)

# --- First Node REST API: a pulley that lifts packets of data out of a server ----------------------
F = 'Figure_first-node-rest-api'
box(F, 'bark', (0, 0.04, 0), (1.15, 0.08, 0.56), bevel=0.02)
for s in (-1, 1):
    rod(F, 'wood', (s * 0.52, 0.06, 0), (s * 0.42, 1.2, 0), 0.055, 0.045, 6)
    for z in (-1, 1):
        rod(F, 'wood_light', (s * 0.51, 0.06, z * 0.22), (s * 0.475, 0.5, 0), 0.03, sides=5)
box(F, 'wood_light', (0, 1.2, 0), (1.0, 0.1, 0.12), bevel=0.015)
WHEEL, R = Vector((0, 0.88, 0)), 0.23
for z in (-0.08, 0.08):
    box(F, 'metal', (0, 1.02, z), (0.06, 0.36, 0.025))
N = mover('Turn_Pulley', F, WHEEL)
ring(N, 'metal', (0, 0, 0), R - 0.03, 0.035, 18, (0, 0, 1), 5)
rod(N, 'brass', (0, 0, -0.11), (0, 0, 0.11), 0.05, sides=8)
for i in range(5):
    a = math.tau * i / 5
    d = Vector((math.cos(a), math.sin(a), 0))
    rod(N, 'wood_light', d * 0.03, d * (R - 0.03), 0.022, sides=5)
ball(N, 'glow', (0, R - 0.03, 0.035), 0.035, 1)
over = [(math.cos(a) * (R + 0.012), WHEEL.y + math.sin(a) * (R + 0.012), 0) for a in (math.pi * k / 10 for k in range(11))]
tube(F, 'cable', [(R + 0.012, 0.44, 0)] + over + [(-R - 0.012, 0.47, 0)], 0.02, 5)
box(F, 'metal', (0.242, 0.27, 0), (0.36, 0.38, 0.34), bevel=0.02)  # server
box(F, 'screen', (0.242, 0.345, 0.17), (0.28, 0.17, 0.02))
for s in (-1, 1):  # { }
    tube(F, 'glow', [(0.242 + s * x, y, 0.187) for x, y in ((0.045, 0.405), (0.075, 0.385), (0.075, 0.36), (0.1, 0.345),
                                                            (0.075, 0.33), (0.075, 0.305), (0.045, 0.285))], 0.009, 4)
for k in range(3):
    box(F, 'glow', (0.15 + k * 0.06, 0.18, 0.175), (0.035, 0.035, 0.015))
N = mover('Bob_Packet', F, (-R - 0.012, 0.45, 0))
box(N, 'wood_light', (0, 0, 0), (0.24, 0.22, 0.24), bevel=0.015)
for s in (-1, 1):
    box(N, 'bark', (s * 0.085, 0, 0), (0.035, 0.235, 0.255))
box(N, 'glow', (0, 0, 0.12), (0.09, 0.09, 0.02))
box(N, 'bark', (0, 0.12, 0), (0.07, 0.03, 0.07))

# --- ReservasUno: a plane flying round its control tower -------------------------------------------
F = 'Figure_reservasuno-airline-system'
rod(F, 'bark', (0, 0, 0), (0, 0.08, 0), 0.46, 0.44, 12)
box(F, 'rubber', (0, 0.085, 0.3), (0.5, 0.03, 0.15))
for x in (-0.16, 0, 0.16):
    box(F, 'chalk', (x, 0.1, 0.3), (0.09, 0.012, 0.03))
rod(F, 'wood', (0, 0.07, 0), (0, 0.6, 0), 0.13, 0.085, 8)
box(F, 'metal', (0, 0.24, 0.12), (0.11, 0.15, 0.04))
box(F, 'glow', (0, 0.26, 0.143), (0.07, 0.03, 0.01))
tube(F, 'cable', [(0.02, 0.18, 0.13), (0.08, 0.12, 0.17), (0.2, 0.095, 0.15), (0.34, 0.09, 0.05), (0.43, 0.02, 0.0)], 0.018, 5)
rod(F, 'wood_light', (0, 0.57, 0), (0, 0.63, 0), 0.12, 0.17, 8)
rod(F, 'screen', (0, 0.63, 0), (0, 0.77, 0), 0.14, 0.17, 8)
for k in range(8):
    d = Vector((math.cos(math.tau * k / 8), 0, math.sin(math.tau * k / 8)))
    rod(F, 'wood_light', d * 0.142 + Vector((0, 0.62, 0)), d * 0.172 + Vector((0, 0.78, 0)), 0.014, sides=4)
rod(F, 'roof', (0, 0.77, 0), (0, 0.86, 0), 0.2, 0.07, 8)
rod(F, 'metal', (0, 0.85, 0), (0, 1.0, 0), 0.025, sides=6)
N = mover('Spin_Plane', F, (0, 1.02, 0))
rod(N, 'brass', (0, -0.05, 0), (0, 0.05, 0), 0.06, sides=8)
ball(N, 'glow', (0, 0.08, 0), 0.045, 1)
FLY = Vector((0.45, -0.1, 0))
tube(N, 'steel', [(-0.26, 0.03, 0), (0, 0.02, 0), (0.25, 0.03, 0), (0.42, 0.0, 0), FLY + Vector((0, 0.03, 0))], 0.018, 5)
rod(N, 'brass', (-0.34, 0.03, 0), (-0.22, 0.03, 0), 0.06, sides=8)
# Counter-clockwise from above, so its nose points to -z.
rod(N, 'wood_light', FLY + Vector((0, 0, -0.17)), FLY + Vector((0, 0, 0.02)), 0.055, 0.065, 8)
rod(N, 'wood_light', FLY + Vector((0, 0, 0.02)), FLY + Vector((0, 0.02, 0.24)), 0.065, 0.025, 8)
rod(N, 'brick', FLY + Vector((0, 0, -0.22)), FLY + Vector((0, 0, -0.165)), 0.025, 0.056, 8)
box(N, 'wood_light', FLY + Vector((0, 0.01, -0.04)), (0.44, 0.022, 0.12), bevel=0.008)
box(N, 'wood_light', FLY + Vector((0, 0.025, 0.21)), (0.18, 0.018, 0.07))
hull(N, 'brick', [FLY + Vector((s * 0.01, y, z)) for s in (-1, 1) for y, z in ((0.02, 0.14), (0.02, 0.24), (0.13, 0.25), (0.13, 0.2))])
box(N, 'screen', FLY + Vector((0, 0.05, -0.1)), (0.07, 0.045, 0.07), bevel=0.01)
box(N, 'steel', FLY + Vector((0, 0, -0.205)), (0.2, 0.028, 0.012), (0, 0, 0.6))
for s in (-1, 1):
    ball(N, 'glow', FLY + Vector((s * 0.21, 0.01, -0.04)), 0.022, 1)

# --- Miscelánea Ello: a market cart and the drone that delivers ---------------------------------------
F = 'Figure_miscellaneousello-online-store'
box(F, 'wood', (0, 0.3, 0), (0.95, 0.24, 0.46), bevel=0.015)
box(F, 'bark', (0, 0.43, 0.02), (1.02, 0.045, 0.56))
for x in (-0.3, 0.3):
    ring(F, 'bark', (x, 0.16, 0.27), 0.135, 0.028, 12, (0, 0, 1), 4)
    rod(F, 'brass', (x, 0.16, -0.2), (x, 0.16, 0.3), 0.035, sides=6)
    for k in range(3):
        d = Vector((math.cos(k * math.pi / 3), math.sin(k * math.pi / 3), 0)) * 0.13
        rod(F, 'wood_light', Vector((x, 0.16, 0.27)) - d, Vector((x, 0.16, 0.27)) + d, 0.014, sides=4)
    box(F, 'bark', (x, 0.08, -0.16), (0.06, 0.16, 0.06))
for x in (-0.45, 0.45):
    rod(F, 'wood_light', (x, 0.42, -0.2), (x, 0.86, -0.2), 0.022, sides=5)
    rod(F, 'wood_light', (x, 0.42, 0.22), (x, 0.74, 0.22), 0.022, sides=5)
TOLDO = Matrix.Translation((0, 0.8, 0.03)) @ Matrix.Rotation(0.26, 4, 'X')
for i in range(7):  # striped canopy with a scalloped edge
    x, mat = (i - 3) * 0.15, 'cream' if i % 2 else 'brick'
    box(F, mat, (x, 0, 0), (0.15, 0.03, 0.62), frame=TOLDO)
    solid(F, mat, [(-0.075, 0), (-0.055, -0.07), (0, -0.095), (0.055, -0.07), (0.075, 0)], ((-0.012, 1), (0.012, 1)),
          TOLDO @ Matrix.Translation((x, 0.01, 0.31)) @ Matrix.Rotation(-0.26, 4, 'X'))
for x, mat in ((-0.3, 'leaf'), (-0.06, 'brick')):  # goods
    box(F, 'wood_light', (x, 0.49, 0.06), (0.21, 0.09, 0.26))
    for k in range(4):
        ball(F, mat, (x + (0.05 if k % 2 else -0.05), 0.55, 0.0 + (k // 2) * 0.11), 0.05, 1)
box(F, 'metal', (0.27, 0.56, 0.14), (0.28, 0.19, 0.03), (-0.2, 0, 0))  # the online half of the shop
box(F, 'screen', (0.27, 0.56, 0.158), (0.24, 0.15, 0.02), (-0.2, 0, 0))
tube(F, 'glow', [(0.18, 0.6, 0.168), (0.21, 0.6, 0.168), (0.235, 0.535, 0.185), (0.325, 0.535, 0.185), (0.35, 0.585, 0.172), (0.225, 0.585, 0.172)], 0.008, 4)
for x in (0.25, 0.315):
    ball(F, 'glow', (x, 0.51, 0.19), 0.013, 1)
N = mover('Bob_Drone', F, (0.12, 1.17, 0.0))
box(N, 'metal', (0, 0, 0), (0.18, 0.075, 0.2), bevel=0.02)
box(N, 'glow', (0, 0, 0.1), (0.1, 0.03, 0.015))
for sx in (-1, 1):
    for sz in (-1, 1):
        rod(N, 'metal', (0, 0.01, 0), (sx * 0.21, 0.02, sz * 0.15), 0.014, sides=4)
        rod(N, 'metal', (sx * 0.21, 0, sz * 0.15), (sx * 0.21, 0.05, sz * 0.15), 0.02, sides=6)
        rod(N, 'steel', (sx * 0.21, 0.05, sz * 0.15), (sx * 0.21, 0.06, sz * 0.15), 0.1, sides=10)
rod(N, 'metal', (0, -0.02, 0), (0, -0.06, 0), 0.012, sides=4)
box(N, 'wood_light', (0, -0.1, 0), (0.14, 0.1, 0.14))

# --- Projects still without a figure: a gear at work. Narrow, to stand beside the project's screen ------
F = 'Figure_default'
rod(F, 'bark', (0, 0, 0), (0, 0.07, 0), 0.17, 0.15, 8)
rod(F, 'wood', (0, 0.06, -0.06), (0, 0.74, -0.06), 0.06, 0.05, 7)
rod(F, 'wood', (0, 0.55, -0.1), (0, 0.55, 0.0), 0.05, sides=8)
tube(F, 'cable', [(0.02, 0.5, -0.12), (0.07, 0.38, -0.09), (0.03, 0.26, 0.01), (-0.06, 0.16, -0.01), (-0.08, 0.05, -0.02)], 0.016, 5)
leaf(F, 'leaf', (0, 0.73, -0.06), (0.6, 0.8, 0.1), (0, 1, 0), 0.19, 0.11)
leaf(F, 'leaf', (0, 0.73, -0.06), (-0.6, 0.7, 0.2), (0, 1, 0), 0.15, 0.09)
N = mover('Turn_Gear', F, (0, 0.55, 0.05))
gear(N, 'wood_light', 0.24, 0.07, 9)
rod(N, 'brass', (0, 0, -0.045), (0, 0, 0.05), 0.13, sides=12)
rod(N, 'wood_light', (0, 0, -0.05), (0, 0, 0.065), 0.055, sides=6)
for i in range(3):
    a = math.tau * i / 3
    rod(N, 'glow', (math.cos(a) * 0.16, math.sin(a) * 0.16, 0), (math.cos(a) * 0.16, math.sin(a) * 0.16, 0.045), 0.02, sides=6)


# --- Checks ------------------------------------------------------------------------------------
# How far the game moves each part, as poses to test; widths and heights must hold in all of them.
def poses(node):
    kind = node.split('_')[0]
    if kind == 'Spin':
        return [Matrix.Rotation(math.tau * k / 24, 4, 'Y') for k in range(24)]
    if kind == 'Turn':
        return [Matrix.Rotation(-math.tau * k / 24, 4, 'Z') for k in range(24)]
    if kind == 'Swing':
        return [Matrix.Rotation(1.1 * k / 6, 4, 'Z') for k in range(7)]
    if kind == 'Beat':
        return [Matrix.Scale(k, 4) for k in (1, 1.15)]
    return [Matrix.Translation((0, k, 0)) for k in (-0.06, 0, 0.06)]


def reach(root):
    """Limits of a root with its parts in every pose: [(x0, x1), (y0, y1), (z0, z1)]."""
    points = [v.co.copy() for (r, _), bm in parts.items() if r == root for v in bm.verts]
    for node, (figure, pivot) in movers.items():
        if figure == root:
            still = [v.co for (r, _), bm in parts.items() if r == node for v in bm.verts]
            points += [pivot + pose @ p for pose in poses(node) for p in still]
    return [(round(min(p[i] for p in points), 2), round(max(p[i] for p in points), 2)) for i in range(3)]


def tree(root, matrices=(Matrix.Identity(4),)):
    return [BVHTree.FromPolygons([m @ v.co for bm in meshes for v in bm.verts], faces) for m in matrices
            for meshes, faces in [collect(root)]]


def collect(root):
    meshes, faces, start = [bm for (r, _), bm in parts.items() if r == root], [], 0
    for bm in meshes:
        bm.verts.index_update()
        faces += [[start + v.index for v in f.verts] for f in bm.faces]
        start += len(bm.verts)
    return meshes, faces


SIZES = {root: reach(root) for root in dict.fromkeys(r for r, _ in parts) if root not in movers}
for root, ((x0, x1), (y0, y1), (z0, z1)) in SIZES.items():
    if root.startswith('Figure_'):
        assert y0 >= -0.001 and y1 <= 1.32 and max(-x0, x1) <= 0.7 and max(-z0, z1) <= 0.7, (root, SIZES[root])
assert SIZES['Pedestal'][1][1] == 0.9, SIZES['Pedestal']
assert all(-3.35 <= a and b <= 3.35 for a, b in SIZES[S][::2]), SIZES[S]
# What swings or flies must not hit its own figure; the hub and the rope are meant to touch.
for node, free in (('Swing_Barrier', 0.09), ('Spin_Plane', 0.24), ('Bob_Drone', 0)):
    figure, pivot = movers[node]
    still = tree(figure)[0]
    meshes, _ = collect(node)
    for pose in poses(node):
        for bm in meshes:
            for v in bm.verts:
                if v.co.length > free:
                    hit = still.find_nearest(pivot + pose @ v.co)
                    assert hit[3] > 0.008, (node, 'touches its figure', v.co[:], hit)
# Each planet keeps to its own orbit, so the game can give them different speeds.
orbits = []
for name in ('Inner', 'Middle', 'Outer'):
    node = f'Spin_{name}Planet'
    radii = [math.hypot(v.co.x, v.co.z) for (r, _), bm in parts.items() if r == node
             for v in bm.verts if movers[node][1].y + v.co.y > 0.66 and math.hypot(v.co.x, v.co.z) > 0.1]
    orbits.append((min(radii), max(radii)))
assert orbits[0][0] > 0.21 and all(a[1] < b[0] - 0.005 for a, b in zip(orbits, orbits[1:])), orbits
assert {mat for _, mat in parts} <= set(COLORS)
# The game draws single sides: every piece must be closed and face outwards.
for (root, mat), bm in parts.items():
    seen = set()
    for start in bm.faces:
        if start in seen:
            continue
        seen.add(start)
        island, queue = [], [start]
        while queue:
            face = queue.pop()
            island.append(face)
            for edge in face.edges:
                assert len(edge.link_faces) == 2, ('open edge', root, mat, edge.verts[0].co[:])
                for other in edge.link_faces:
                    if other not in seen:
                        seen.add(other)
                        queue.append(other)
        volume = sum(f.verts[0].co.dot(f.verts[i].co.cross(f.verts[i + 1].co)) / 6
                     for f in island for i in range(1, len(f.verts) - 1))
        assert volume > -1e-6, ('inside out', root, mat, volume, start.verts[0].co[:])

# --- Export: turn to Blender axes, one node per root and one per moving part ---------------------
# Moving nodes are empties: the optimiser rewrites the transform of nodes that hold a mesh.
TURN = Matrix.Rotation(math.pi / 2, 4, 'X')
nodes, triangles = {}, {}


def node(name):
    if name not in nodes:
        nodes[name] = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(nodes[name])
        if name in movers:
            figure, pivot = movers[name]
            nodes[name].parent = node(figure)
            nodes[name].location = TURN @ pivot
    return nodes[name]


for (root, mat), bm in parts.items():
    turn = TURN @ Matrix.Rotation(math.pi, 4, 'Y') if root == S else TURN
    bmesh.ops.transform(bm, matrix=turn, verts=bm.verts)
    triangles[root, mat] = sum(len(f.verts) - 2 for f in bm.faces)
    name = f'Mesh_{root}_{mat}'  # the prefix keeps the game from taking a mesh for a moving node
    mesh = bpy.data.meshes.new(mat)
    bm.to_mesh(mesh)
    mesh.materials.append(material(mat))
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = node(root)
    bpy.context.collection.objects.link(obj)

for root, size in SIZES.items():
    print(root, sum(n for (r, _), n in triangles.items() if r == root or movers.get(r, '')[:1] == (root,)), 'triangles', size)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_texcoords=False)
