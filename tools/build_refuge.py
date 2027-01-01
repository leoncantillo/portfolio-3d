# blender -b --factory-startup --python-exit-code 1 --python tools/build_refuge.py -- out.glb
# The refuge: where León tells who he is. Same conventions as build_workshop.py: one object
# per material under a named root, materials carry only a name.
#
# Everything here is authored in game coordinates (x right, y up), front at +z, origin on the
# ground; what touches the ground goes a little under it, for the slopes.
#   House       a round room grown against a big living tree, with gymnastic rings on a branch
#   Campfire    its flame is the node Beat_Flame, with the origin at its base: the game pulses it
#   Milestone   a trail post with a lit plaque; the game places one per step of the journey
import math
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
rng = random.Random(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}
movers = {}  # node -> (figure, pivot); its geometry is relative to the pivot

# Preview colours, close to the game's; distinct, or the optimiser would merge materials.
# All are names of propMaterials() in src/toon.ts.
COLORS = {
    'bark': 0x6e4a32, 'wood': 0xa77b52, 'wood_light': 0xc59a68, 'stone': 0xa9b2a3, 'stone_dark': 0x7f897d,
    'metal': 0x6d7675, 'steel': 0xb4bcbc, 'roof': 0x9a4f35, 'roof_dark': 0x7d3d2c, 'cream': 0xe8dcc0,
    'moss': 0x78945b, 'leaf': 0x4f7544, 'leaf_dark': 0x344f38, 'leaf_light': 0x8aa857, 'rubber': 0x2b2f33, 'screen': 0x223250, 'brass': 0xd9a441,
    'cable': 0x2f4a44, 'glow': 0x9af0e2, 'warm': 0xffc877, 'brick': 0xb5452f, 'coal': 0x2f3033, 'chalk': 0xe6e2d8,
    'flower': 0xf2b65a,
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


def ball(root, mat, at, radius, subdivisions=2, size=(1, 1, 1)):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=radius)
    bmesh.ops.transform(tmp, matrix=Matrix.LocRotScale(Vector(at), None, Vector(size)), verts=tmp.verts)
    merge(root, mat, tmp)


def loft(root, mat, rings):
    """Closed rings of the same number of points, joined and capped."""
    tmp = bmesh.new()
    rings = [[tmp.verts.new(p) for p in points] for points in rings]
    n = len(rings[0])
    for a, b in zip(rings, rings[1:]):
        for k in range(n):
            tmp.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.triangulate(tmp, faces=[tmp.faces.new(rings[0]), tmp.faces.new(rings[-1])])
    merge(root, mat, tmp)


def limb(root, mat, points, r1, r2, sides=6):
    """A tapered root or branch through the points."""
    points = [Vector(p) for p in points]
    rings, side = [], None
    for i, p in enumerate(points):
        along = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = along.orthogonal().normalized() if side is None else (side - along * side.dot(along)).normalized()
        other = along.cross(side)
        r = r1 + (r2 - r1) * i / (len(points) - 1)
        rings.append([p + (side * math.cos(a) + other * math.sin(a)) * r for a in (math.tau * k / sides for k in range(sides))])
    loft(root, mat, rings)


def blob(root, mat, at, radius, jitter=0.12):
    """A clump of leaves."""
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=2, radius=radius)
    for v in tmp.verts:
        v.co *= 1 + rng.uniform(-jitter, jitter)
    bmesh.ops.transform(tmp, matrix=Matrix.LocRotScale(Vector(at), Euler([rng.random() for _ in range(3)]), Vector((1, 0.8, 1))), verts=tmp.verts)
    merge(root, mat, tmp)


def mover(name, figure, pivot):
    movers[name] = (figure, Vector(pivot))
    return name


# --- House: a round room grown against a thick trunk, under a skirt of wooden shingles ---------
H = 'House'
TREE, ROOM = Vector((-0.5, 0, -0.82)), Vector((-0.5, 0, -0.5))
FLOOR, EAVE, TOP = 0.2, 2.4, 3.85


def around(centre, angle, radius, y):
    """A point at an angle from the front (+z), growing to the right (+x)."""
    return Vector((centre.x + math.sin(angle) * radius, y, centre.z + math.cos(angle) * radius))


# The trunk: lobes at the foot that fade with height.
SIDES = 13
loft(H, 'bark', [[around(TREE + Vector((lean, 0, 0)), math.tau * k / SIDES,
                         r * (1 + lobe * math.cos(math.tau * k / 3) + lobe * 0.6 * math.sin(math.tau * k * 2 / 5)), y)
                  for k in range(SIDES)]
                 for y, r, lobe, lean in ((-0.35, 1.5, 0.06, 0), (0.3, 1.45, 0.06, 0), (1.2, 1.4, 0.05, 0), (2.4, 1.3, 0.04, 0),
                                          (3.3, 1.08, 0.05, 0.02), (4.1, 0.9, 0.06, 0.1), (4.9, 0.82, 0.06, 0.08), (5.6, 0.5, 0, 0))])
# Roots that hug the room, then two behind.
for points, r1, r2 in (
        (((-1.55, 1.7, -1.75), (-2.48, 0.72, -1.3), (-2.68, 0.3, -0.1), (-2.6, 0.12, 0.9), (-2.72, -0.25, 1.7)), 0.42, 0.14),
        (((0.55, 1.7, -1.75), (1.5, 0.7, -1.3), (1.66, 0.28, -0.1), (1.5, 0.1, 0.75), (1.62, -0.25, 1.4)), 0.4, 0.13),
        (((0.4, 1.0, -1.5), (1.3, 0.5, -1.65), (2.0, 0.15, -1.75), (2.7, -0.25, -1.9)), 0.36, 0.1),
        (((-1.3, 0.9, -1.6), (-2.1, 0.35, -1.85), (-2.75, -0.25, -2.1)), 0.34, 0.12)):
    limb(H, 'bark', points, r1, r2)
for s in (-1, 1):  # buttresses where the room meets the trunk
    limb(H, 'bark', [(TREE.x + s * x, y, z) for x, y, z in ((1.3, -0.3, -1.98), (1.18, 1.3, -1.86), (0.95, 2.5, -1.6), (0.6, 3.6, -1.2))], 0.45, 0.3)

# Round room: plaster between posts, boards below.
WALL, STEP = 1.85, math.radians(40)


def facet(k):
    """Frame of one side of the room: x along it, y up, z outwards."""
    at = around(ROOM, k * STEP, WALL * math.cos(STEP / 2), 0)
    return Matrix.Translation(at) @ Matrix.Rotation(k * STEP, 4, 'Y')


WIDE = 2 * WALL * math.sin(STEP / 2)
for k in range(-3, 4):
    frame = facet(k)
    box(H, 'stone_dark', (0, 0.0, 0), (WIDE + 0.12, 0.6, 0.34), frame=frame)
    box(H, 'cream', (0, 1.45, -0.02), (WIDE, 2.3, 0.14), frame=frame)
    if 0 < abs(k) < 3:
        for i in range(3):
            box(H, 'wood_light' if (i + k) % 3 else 'wood', ((i - 1) * WIDE / 3, 0.62, 0.05), (WIDE / 3 - 0.02, 0.72 + rng.uniform(0, 0.08), 0.1), frame=frame)
        box(H, 'bark', (0, 1.06, 0.07), (WIDE, 0.09, 0.16), frame=frame)
    a = (k + 0.5) * STEP
    if k < 3:
        rod(H, 'bark', around(ROOM, a, WALL, -0.2), around(ROOM, a, WALL, 2.7), 0.13, 0.11, 7)

# Arched door, and a round lit window at each side of it.
DOOR = facet(0)


def arch(mat, half, low, spring, depth):
    hull(H, mat, [DOOR @ Vector((x, y, z)) for z in depth for x, y in
                  [(-half, low), (half, low)] + [(half * math.cos(a), spring + half * 0.8 * math.sin(a)) for a in (math.pi * i / 8 for i in range(9))]])


arch('bark', 0.56, 0.2, 1.6, (0, 0.1))
for i, mat in enumerate(('wood', 'wood_light', 'wood')):  # boards cut by the same arch
    x0, x1 = -0.44 + i * 0.2934, -0.44 + (i + 1) * 0.2934 - 0.015
    edge = [x0 + (x1 - x0) * j / 3 for j in range(4)]
    hull(H, mat, [DOOR @ Vector((x, y, z)) for z in (0.05, 0.16) for x, y in
                  [(x0, 0.22), (x1, 0.22)] + [(x, 1.6 + 0.35 * math.sqrt(max(0, 1 - (x / 0.44) ** 2))) for x in edge]])
for y in (0.55, 1.35):
    box(H, 'metal', (-0.1, y, 0.17), (0.62, 0.07, 0.04), frame=DOOR)
ball(H, 'steel', DOOR @ Vector((0.32, 0.98, 0.2)), 0.055, 2)
rod(H, 'warm', DOOR @ Vector((0, 1.62, 0.1)), DOOR @ Vector((0, 1.62, 0.18)), 0.13, sides=8)
ring(H, 'bark', DOOR @ Vector((0, 1.62, 0.17)), 0.14, 0.03, 8, (0, 0, 1), 4)
for k in (-1, 1, 2, -2):
    frame = facet(k)
    out_dir = frame.to_3x3() @ Vector((0, 0, 1))
    at = frame @ Vector((0, 1.68, 0.05))
    rod(H, 'warm', at - out_dir * 0.05, at + out_dir * 0.04, 0.38, sides=10)
    ring(H, 'bark', at + out_dir * 0.04, 0.4, 0.07, 10, out_dir, 3)
    box(H, 'bark', (0, 1.68, 0.11), (0.05, 0.76, 0.05), frame=frame)
    box(H, 'bark', (0, 1.68, 0.11), (0.76, 0.05, 0.05), frame=frame)

# Roof: a skirt from the trunk to the eaves, longer over the porch.
SPAN = math.radians(138)


def roof(a, t, lift=0.0):
    high = around(TREE, a, 0.95, TOP)
    low = around(ROOM, a, 2.36 + 0.42 * max(0, math.cos(a * 1.5)) * (abs(a) < 1.05), EAVE)
    p = high.lerp(low, t)
    p.y = EAVE + (TOP - EAVE) * (1 - t) ** 1.35 + lift
    return p


ROWS = 5
SEGMENTS = 11
for i in range(SEGMENTS):  # the slab under the shingles
    a, b = (-SPAN + 2 * SPAN * (i + d) / SEGMENTS for d in (0, 1))
    slab = [[roof(s, t, lift) for t in [j / ROWS * 0.98 for j in range(ROWS + 1)]] for s in (a, b) for lift in (-0.1, 0)]
    loft(H, 'bark', [side[0] + side[1][::-1] for side in (slab[:2], slab[2:])])
for row in range(ROWS):
    count = (7, 9, 11, 13, 15)[row]
    cuts = [-SPAN] + [-SPAN + 2 * SPAN * (k + (0.5 if row % 2 else 0) + rng.uniform(-0.12, 0.12)) / count
                      for k in range(0 if row % 2 else 1, count)] + [SPAN]
    for a, b in zip(cuts, cuts[1:]):
        t0, t1 = row / ROWS, (row + 1) / ROWS + rng.uniform(0.0, 0.05) * (row < ROWS - 1)
        mat = rng.choice(('wood', 'wood', 'wood', 'wood_light', 'moss'))
        b -= 0.012
        hull(H, mat, [roof(s, t, lift) for s in (a, b) for t, lifts in ((t0, (0.0, 0.05)), (t1, (0.03, 0.14))) for lift in lifts])
ring(H, 'moss', TREE + Vector((0.03, TOP + 0.03, 0)), 1.0, 0.13, 14, sides=5)

# Porch: a deck, two crooked posts with a beam, a lantern and a railing on the left.
box(H, 'stone_dark', (-0.5, -0.08, 1.6), (2.9, 0.4, 1.3))
for i in range(9):
    box(H, 'wood_light' if i % 3 == 1 else 'wood', (-0.5 - 1.5 + (i + 0.5) / 3, FLOOR - 0.04, 1.65), (0.313, 0.1, 1.46 + rng.uniform(0, 0.06)))
box(H, 'bark', (-0.5, -0.08, 2.4), (1.2, 0.34, 0.18))
for s in (-1, 1):
    x = ROOM.x + s * 1.12
    limb(H, 'bark', ((x, -0.2, 1.95), (x + s * 0.05, 0.9, 1.98), (x - s * 0.02, 1.7, 1.93), (x, 2.42, 1.95)), 0.13, 0.1, 7)
    rod(H, 'bark', (x, 1.75, 1.95), (x - s * 0.4, 2.27, 1.95), 0.06, sides=5)
rod(H, 'bark', (ROOM.x - 1.35, 2.3, 1.95), (ROOM.x + 1.35, 2.3, 1.95), 0.09, sides=6)
LX = ROOM.x + 0.72
rod(H, 'metal', (LX, 2.08, 1.95), (LX, 2.25, 1.95), 0.02, sides=4)
rod(H, 'metal', (LX, 1.97, 1.95), (LX, 2.1, 1.95), 0.17, 0.04, 6)
rod(H, 'warm', (LX, 1.73, 1.95), (LX, 1.97, 1.95), 0.1, 0.13, 6)
rod(H, 'metal', (LX, 1.67, 1.95), (LX, 1.73, 1.95), 0.13, sides=6)
# Kettlebell beside the door.
KB = Vector((-1.33, FLOOR, 1.72))
ball(H, 'metal', KB + Vector((0, 0.15, 0)), 0.17, 2)
ring(H, 'metal', KB + Vector((0, 0.34, 0)), 0.1, 0.032, 8, (0, 0, 1), 4)

# Solar panel over the porch, its cable and the battery on the right post.
PANEL = Matrix.Translation(roof(0.2, 0.56) + Vector((0, 0.3, 0.06))) @ Matrix.Rotation(0.2, 4, 'Y') @ Matrix.Rotation(0.62, 4, 'X')
for x in (-0.5, 0.5):
    for z in (-0.3, 0.3):
        rod(H, 'metal', PANEL @ Vector((x, 0, z)), PANEL @ Vector((x, -0.42, z)), 0.03, sides=4)
box(H, 'steel', (0, 0, 0), (1.62, 0.08, 1.02), frame=PANEL)
box(H, 'screen', (0, 0.035, 0), (1.5, 0.05, 0.9), frame=PANEL)
for x in (-0.375, 0, 0.375):
    box(H, 'steel', (x, 0.06, 0), (0.03, 0.02, 0.9), frame=PANEL)
box(H, 'steel', (0, 0.06, 0), (1.5, 0.02, 0.03), frame=PANEL)
BX = ROOM.x + 1.14
box(H, 'metal', (BX, 1.2, 2.12), (0.34, 0.5, 0.16), bevel=0.02)
for i in range(3):
    box(H, 'glow', (BX, 1.06 + i * 0.13, 2.205), (0.2, 0.08, 0.02))
EDGE = roof(0.42, 1)
tube(H, 'cable', [PANEL @ Vector((0.7, -0.03, 0.4)), roof(0.42, 0.85, 0.2), EDGE + Vector((0, 0.14, 0.05)), EDGE + Vector((0.02, -0.15, 0.03)),
                  (BX + 0.05, 1.8, 2.12), (BX, 1.44, 2.12)], 0.03, 5)
tube(H, 'cable', [(BX, 0.96, 2.12), (BX + 0.06, 0.6, 2.18), (BX + 0.12, 0.2, 2.2), (BX + 0.3, 0.02, 2.24), (BX + 0.45, -0.2, 2.26)], 0.035, 5)
# Stove pipe.
PIPE = roof(-0.95, 0.5)
rod(H, 'metal', PIPE - Vector((0, 0.1, 0)), PIPE + Vector((0, 0.95, 0)), 0.12, sides=8)
rod(H, 'metal', PIPE + Vector((0, 0.98, 0)), PIPE + Vector((0, 1.14, 0)), 0.22, 0.04, 8)
rod(H, 'metal', PIPE + Vector((0, 0.9, 0)), PIPE + Vector((0, 1.0, 0)), 0.09, sides=6)

# The branch on the right, with the gymnastic rings.
BRANCH = [Vector(p) for p in ((-0.1, 3.95, -0.6), (0.9, 4.25, -0.3), (1.75, 4.25, 0.1), (2.5, 4.3, 0.5), (3.2, 4.65, 0.8))]
limb(H, 'bark', BRANCH, 0.36, 0.12, 7)
for x in (2.27, 2.78):
    a, b = next((a, b) for a, b in zip(BRANCH, BRANCH[1:]) if a.x <= x <= b.x)
    hold = a.lerp(b, (x - a.x) / (b.x - a.x))
    ring(H, 'cream', hold, 0.45 - x * 0.1, 0.03, 8, b - a, 4)
    box(H, 'cream', (x, (hold.y + 2.3) / 2, hold.z), (0.06, hold.y - 2.3, 0.025))
    ring(H, 'wood_light', (x, 2.16, hold.z), 0.16, 0.035, 10, (0, 0, 1), 4)

# Branches into the canopy, and the canopy pushed up and back.
for end in ((-2.2, 5.3, -0.9), (1.4, 5.5, -1.2), (-0.7, 5.6, 0.7)):
    limb(H, 'bark', ((-0.42, 4.3, -0.8), Vector((-0.42, 4.6, -0.8)).lerp(Vector(end), 0.5), end), 0.4, 0.15, 6)
for x, y, z, r in ((-2.5, 5.35, -0.8, 1.0), (-1.9, 5.3, 0.55, 0.85), (-0.5, 5.45, 1.0, 0.95), (1.0, 5.4, 0.6, 0.95), (1.9, 5.5, -0.6, 1.0),
                   (1.1, 5.3, -2.0, 0.95), (-0.5, 5.35, -2.4, 1.0), (-2.0, 5.3, -2.0, 0.95), (-1.5, 5.95, -0.3, 0.95), (0.5, 5.9, -0.4, 1.0),
                   (-0.5, 5.9, -1.3, 1.05), (-0.4, 6.0, 0.1, 0.9), (3.0, 5.0, 0.65, 0.65)):
    blob(H, 'leaf_light' if y > 5.8 else 'leaf', (x, y, z), r)
for x, y, z, r in ((-1.8, 4.85, -0.9, 0.75), (0.9, 4.95, -1.1, 0.8), (-0.5, 4.95, -1.9, 0.8)):
    blob(H, 'leaf_dark', (x, y, z), r)

# --- Campfire --------------------------------------------------------------------------------
C = 'Campfire'
CENTRE = Vector()
for i in range(9):
    a = math.tau * (i + 0.5) / 9
    p = around(CENTRE, a, 0.68, 0.07)
    box(C, 'stone_dark' if i % 3 == 0 else 'stone', p, (0.36 + rng.uniform(-0.03, 0.05), 0.36 + rng.uniform(-0.05, 0.08), 0.28),
        (rng.uniform(-0.1, 0.1), a, rng.uniform(-0.1, 0.1)), bevel=0.07)
rod(C, 'coal', (0, -0.2, 0), (0, 0.14, 0), 0.6, sides=12)
for i in range(5):
    a = math.tau * i / 5 + 0.3
    foot, tip = around(CENTRE, a, 0.5, 0.08), around(CENTRE, a + 2.7, 0.1, 0.5)
    rod(C, 'bark', foot, tip, 0.085, 0.07, 7)
    along = (tip - foot).normalized()
    rod(C, 'wood_light', foot - along * 0.015, foot + along * 0.03, 0.066, sides=7)
# Three log seats; the front stays open.
for a in (math.radians(85), math.pi, math.radians(-85)):
    at, along = around(CENTRE, a, 1.5, 0.25), Vector((math.cos(a), 0, -math.sin(a)))
    rod(C, 'bark', at - along * 0.55, at + along * 0.55, 0.22, sides=8)
    for s in (-1, 1):
        rod(C, 'wood_light', at + along * s * 0.5, at + along * s * 0.57, 0.175, sides=8)
        foot = at + along * s * 0.32
        box(C, 'stone_dark', (foot.x, 0.0, foot.z), (0.2, 0.3, 0.44), (0, a, 0))
F = mover('Beat_Flame', C, (0, 0.12, 0))


def tongue(mat, x, z, height, radius, bend):
    """A leaning drop of fire: wide near the foot, a point on top."""
    rings = [[Vector((x + bend[0] * k * k + math.cos(a) * radius * w, height * k, z + bend[1] * k * k + math.sin(a) * radius * w))
              for a in (math.tau * i / 6 for i in range(6))] for k, w in ((0, 0.6), (0.22, 1), (0.55, 0.62), (1, 0.03))]
    loft(F, mat, rings)


tongue('flower', 0, 0, 1.15, 0.27, (0.1, 0))
tongue('flower', -0.2, 0.06, 0.8, 0.17, (-0.12, 0.02))
tongue('brick', 0.23, -0.04, 0.72, 0.17, (0.14, -0.04))
tongue('brick', -0.08, -0.23, 0.78, 0.17, (-0.1, -0.1))
tongue('warm', 0.04, 0.2, 0.55, 0.14, (-0.02, 0.05))

# --- Milestone: a trail post with a lit plaque ----------------------------------------------------
M = 'Milestone'
loft(M, 'bark', [[Vector((math.cos(a) * r + lean, y + tilt * math.sin(a) * r, math.sin(a) * r)) for a in (math.tau * k / 8 for k in range(8))]
                 for y, r, lean, tilt in ((-0.35, 0.17, 0, 0), (0.1, 0.15, 0, 0), (0.7, 0.125, 0.015, 0), (1.14, 0.13, 0, -0.35))])
loft(M, 'wood_light', [[Vector((math.cos(a) * 0.1, y - 0.35 * math.sin(a) * 0.1, math.sin(a) * 0.1)) for a in (math.tau * k / 8 for k in range(8))]
                       for y in (1.1, 1.155)])
box(M, 'metal', (0, 0.82, 0.15), (0.38, 0.42, 0.1), bevel=0.025)
box(M, 'screen', (0, 0.82, 0.195), (0.31, 0.35, 0.03))
box(M, 'glow', (0, 0.86, 0.212), (0.115, 0.115, 0.025), (0, 0, math.pi / 4))  # a point on the map and the road under it
box(M, 'glow', (0, 0.71, 0.212), (0.22, 0.035, 0.025))
for y in (0.45, 0.52):
    ring(M, 'metal', (0.008, y, 0), 0.138, 0.018, 8, sides=4)
tube(M, 'cable', [(0.08, 0.63, 0.15), (0.1, 0.52, 0.21), (0.0, 0.36, 0.2), (-0.06, 0.2, 0.19), (0.02, 0.06, 0.24), (0.14, 0.01, 0.33), (0.24, -0.15, 0.4)], 0.026, 6)
for a, size in ((2.2, 0.2), (3.6, 0.24), (5.0, 0.18)):
    p = around(CENTRE, a, 0.2, 0.0)
    box(M, 'stone', p, (size, size, size), (0.2, a, 0.1), bevel=0.05)
leaf(M, 'leaf', (0.06, 1.1, 0), (0.8, 0.55, 0.1), (0, 1, 0), 0.24, 0.14)
leaf(M, 'leaf', (-0.08, 0.02, 0.1), (-0.7, 0.7, 0.3), (0, 1, 0), 0.24, 0.12)
leaf(M, 'leaf', (-0.1, 0.02, 0.06), (-0.5, 0.9, -0.1), (0, 1, 0), 0.3, 0.12)

# --- Checks ------------------------------------------------------------------------------------
def points_of(root, size=1.0):
    """Every vertex of a root, its moving parts scaled by size."""
    points = [v.co.copy() for (r, _), bm in parts.items() if r == root for v in bm.verts]
    for name, (owner, pivot) in movers.items():
        if owner == root:
            points += [pivot + v.co * size for (r, _), bm in parts.items() if r == name for v in bm.verts]
    return points


SIZES = {root: [(round(min(p[i] for p in points), 2), round(max(p[i] for p in points), 2)) for i in range(3)]
         for root in (H, C, M) for points in [points_of(root, 1.1)]}
low = [p for p in points_of(H) if p.y < 2.5]
assert max(abs(p.x) for p in low) <= 3 and max(abs(p.z) for p in low) <= 2.5, (max(abs(p.x) for p in low), max(abs(p.z) for p in low))
assert 6 <= SIZES[H][1][1] <= 7, SIZES[H]
assert max(math.hypot(p.x, p.z) for p in points_of(C, 1.1)) <= 2
assert 1.1 <= SIZES[M][1][1] <= 1.3, SIZES[M]
assert all(v.co.z > 0 for v in parts[M, 'glow'].verts)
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
    bmesh.ops.transform(bm, matrix=TURN, verts=bm.verts)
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
