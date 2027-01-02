# blender -b --factory-startup --python-exit-code 1 --python tools/build_cave_room.py -- out.glb
# The room inside the cave: a developer's den seen whole from its open front. Same conventions
# as build_workshop.py: one object per material under a named root, materials carry only a name.
#
# Everything here is authored in game coordinates (x right, y up); the open side is +z.
#   Room         origin in the middle of the floor (y = 0); inside x -5..5, z -4..4
#   Spin_Fan     a wall fan, turns about z
#   Bob_Robot    the robot above its wheels, which stay on the floor
#   Beat_Shroom  a big glowing mushroom, origin at its foot
# The game hangs its own screens at SCREENS. COLLIDERS are the solids it must know about.
import math
import random
import sys
from contextlib import contextmanager

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

out = sys.argv[sys.argv.index('--') + 1]
rng = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}
movers = {}  # node -> (parent, pivot); its geometry is relative to the pivot
ROOM = 'Room'
SCREENS = ((-1.3, 1.5, -3.5), (0, 1.55, -3.5), (1.3, 1.5, -3.5))
SCREEN_W, SCREEN_H = 1.1, 0.65
# What León walks around: x0, x1, z0, z1.
COLLIDERS = {
    'desk': (-2.2, 2.2, -4, -2.9), 'chair': (0.45, 1.25, -2.9, -2.56),
    'bookcase': (-5, -2.4, -4, -3.4), 'coffee': (-5, -3.75, -3.4, -1.55), 'sofa': (-5, -3.35, -1.55, 1.05),
    'beanbag': (-5, -3.15, 1.05, 2.5), 'pizza': (-5, -3.7, 2.5, 3.9),
    'racks': (2.3, 5, -4, -2.95), 'corner rack': (3.8, 5, -2.95, -2.1), 'old monitors': (3.2, 5, -2.1, 0.3),
    'robot': (3.3, 5, 0.3, 1.7), 'crates': (3.3, 5, 1.7, 3.9),
}

# Preview colours, close to the game's; distinct, or the optimiser would merge materials.
# All are names of propMaterials() in src/toon.ts.
COLORS = {
    'bark': 0x6e4a32, 'wood': 0xa77b52, 'wood_light': 0xc59a68, 'stone_dark': 0x7f897d,
    'metal': 0x6d7675, 'steel': 0xb4bcbc, 'roof': 0x9a4f35, 'roof_dark': 0x7d3d2c, 'cream': 0xe8dcc0,
    'moss': 0x78945b, 'leaf': 0x4f7544, 'leaf_dark': 0x344f38, 'leaf_light': 0x8aa857, 'rubber': 0x2b2f33,
    'brick': 0xb5452f, 'coal': 0x2f3033, 'chalk': 0xe6e2d8, 'earth': 0x4a3526, 'mud': 0x7a5a3a,
    'rockwall': 0x77716a, 'flower': 0xf2b65a, 'screen': 0x223250, 'brass': 0xd9a441, 'cable': 0x2f4a44,
    'glow': 0x9af0e2, 'warm': 0xffc877,
}


def material(name):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        rgb = [((COLORS[name] >> shift) & 255) / 255 for shift in (16, 8, 0)]
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1)
    return mat


# Shapes go to the current root, through the current frame.
state = [(ROOM, Matrix.Identity(4))]


@contextmanager
def place(x, y, z, turn=0.0, scale=1.0, tilt=0.0):
    root, frame = state[-1]
    local = Matrix.LocRotScale(Vector((x, y, z)), Euler((tilt, turn, 0), 'XYZ'), Vector((scale,) * 3))
    state.append((root, frame @ local))
    yield
    state.pop()


@contextmanager
def moving(name):
    """What is drawn inside belongs to a node of its own, pivoting at the current frame's origin."""
    root, frame = state[-1]
    movers[name] = (root, frame.to_translation())
    state.append((name, frame.to_3x3().to_4x4()))
    yield
    state.pop()


def merge(mat, tmp):
    root, frame = state[-1]
    bmesh.ops.transform(tmp, matrix=frame, verts=tmp.verts)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    mesh = bpy.data.meshes.new('tmp')
    tmp.to_mesh(mesh)
    tmp.free()
    parts.setdefault((root, mat), bmesh.new()).from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


# --- Shapes ------------------------------------------------------------------------------
def box(mat, at, size, rot=(0, 0, 0), bevel=0.0):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    if bevel:
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect='EDGES')
    bmesh.ops.transform(tmp, matrix=Matrix.LocRotScale(Vector(at), Euler(rot), None), verts=tmp.verts)
    merge(mat, tmp)


def light(mat, at, size):
    """A little light or a line of text on a front: a pyramid, since unlit it looks the same as a box."""
    (x, y, z), (w, h, d) = at, size
    hull(mat, [(x + s * w / 2, y + t * h / 2, z - d / 2) for s in (-1, 1) for t in (-1, 1)] + [(x, y, z + d / 2)])


def rod(mat, a, b, r1, r2=None, sides=8):
    """A closed cylinder or cone from a to b."""
    a, b = Vector(a), Vector(b)
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=sides, radius1=r1, radius2=r1 if r2 is None else r2,
                          depth=(b - a).length)
    turn = Vector((0, 0, 1)).rotation_difference(b - a).to_matrix().to_4x4()
    bmesh.ops.transform(tmp, matrix=Matrix.Translation((a + b) / 2) @ turn, verts=tmp.verts)
    merge(mat, tmp)


def tube(mat, points, r1, r2=None, sides=5, closed=False):
    """A cable or root through the points, thinning from r1 to r2; closed makes a hoop."""
    points = [Vector(p) for p in points]
    n = len(points)
    tmp = bmesh.new()
    rings, side = [], None
    for i, p in enumerate(points):
        ahead = points[(i + 1) % n] if closed else points[min(i + 1, n - 1)]
        behind = points[i - 1] if closed else points[max(i - 1, 0)]
        along = (ahead - behind).normalized()
        side = along.orthogonal().normalized() if side is None else (side - along * side.dot(along)).normalized()
        other = along.cross(side)
        r = r1 if r2 is None else r1 + (r2 - r1) * i / (n - 1)
        rings.append([tmp.verts.new(p + (side * math.cos(a) + other * math.sin(a)) * r)
                      for a in (math.tau * k / sides for k in range(sides))])
    for a, b in zip(rings, rings[1:] + rings[:1] if closed else rings[1:]):
        for k in range(sides):
            tmp.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    if not closed:
        tmp.faces.new(rings[0])
        tmp.faces.new(rings[-1])
    merge(mat, tmp)


def ring(mat, at, radius, thickness, segments=8, axis=(0, 1, 0), sides=3):
    axis = Vector(axis).normalized()
    side = axis.orthogonal().normalized()
    other = axis.cross(side)
    tube(mat, [Vector(at) + (side * math.cos(a) + other * math.sin(a)) * radius
               for a in (math.tau * i / segments for i in range(segments))], thickness, None, sides, closed=True)


def hull(mat, points):
    tmp = bmesh.new()
    for p in points:
        tmp.verts.new(p)
    result = bmesh.ops.convex_hull(tmp, input=tmp.verts[:])
    spare = {g for g in result['geom_interior'] + result['geom_unused'] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(tmp, geom=list(spare), context='VERTS')
    merge(mat, tmp)


def ball(mat, at, radius, size=(1, 1, 1), subdivisions=2, rot=(0, 0, 0)):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=radius)
    bmesh.ops.transform(tmp, matrix=Matrix.LocRotScale(Vector(at), Euler(rot), Vector(size)), verts=tmp.verts)
    merge(mat, tmp)


def leaf(mat, base, direction, up, length, width):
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
    merge(mat, tmp)


def rock(mat, at, size, points=12):
    """An angular stone; size is its half extent."""
    at, turn, cloud = Vector(at), rng.uniform(0, 6), []
    for i in range(points):
        h = 1 - 2 * (i + 0.5) / points
        r = math.sqrt(1 - h * h)
        d = Vector((math.cos(i * 2.39996 + turn) * r, h, math.sin(i * 2.39996 + turn) * r))
        d /= (abs(d.x) ** 3.5 + abs(d.y) ** 3.5 + abs(d.z) ** 3.5) ** (1 / 3.5)  # blocky, not round
        d *= rng.uniform(0.82, 1.0)
        cloud.append(at + Vector((d.x * size[0], d.y * size[1], d.z * size[2])))
    hull(mat, cloud)


def relief(mat, surface, normal, steps, depth, rough):
    """A closed slab whose face is surface(s, t), roughened so that it only dips behind it."""
    normal = Vector(normal)
    nu, nv = steps
    tmp = bmesh.new()
    grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            s = i / nu + (0 if i in (0, nu) else rng.uniform(-0.3, 0.3) / nu)
            t = j / nv + (0 if j in (0, nv) else rng.uniform(-0.3, 0.3) / nv)
            row.append(tmp.verts.new(Vector(surface(s, t)) - normal * rng.uniform(0, rough)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for face in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                tmp.faces.new(face)
    around = grid[0] + [row[-1] for row in grid[1:]] + grid[-1][-2::-1] + [row[0] for row in grid[-2:0:-1]]
    plane = Vector(surface(0, 0)).dot(normal) - depth
    back = [tmp.verts.new(v.co + normal * (plane - v.co.dot(normal))) for v in around]
    for i in range(len(around)):
        k = (i + 1) % len(around)
        tmp.faces.new((around[i], around[k], back[k], back[i]))
    tmp.faces.new(back)
    merge(mat, tmp)


def smooth(points, steps=4):
    points = [Vector(p) for p in points]
    padded = [points[0]] + points + [points[-1]]
    curve = []
    for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:]):
        for i in range(steps):
            t = i / steps
            curve.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return curve + [points[-1]]


def paw(mat, size, depth=0.012):
    """A paw print on the plane z = 0 of the current frame."""
    for x, y, r in ((0, -0.22, 0.34), (-0.42, 0.2, 0.15), (-0.15, 0.42, 0.16), (0.15, 0.42, 0.16), (0.42, 0.2, 0.15)):
        rod(mat, (x * size, y * size, -depth), (x * size, y * size, depth), r * size, sides=7)


def mug(at, r=0.07, h=0.15, mat='chalk', handle=0.0, print_=False):
    x, y, z = at
    with place(x, y, z, handle):
        rod(mat, (0, 0, 0), (0, h, 0), r, r * 1.08, 9)
        rod('bark', (0, h - 0.01, 0), (0, h + 0.004, 0), r * 0.88, sides=9)
        ring(mat, (r * 1.15, h * 0.5, 0), h * 0.27, r * 0.17, 6, (0, 0, 1), 4)
    if print_:
        with place(x, y + h * 0.47, z + r * 0.98):
            paw('coal', r * 1.15, 0.012)


def plant(at, size, pot='brick', count=9, spread=0.75, width=0.3):
    x, y, z = at
    with place(x, y, z):
        rod(pot, (0, 0, 0), (0, size * 0.42, 0), size * 0.2, size * 0.27, 8)
        rod(pot, (0, size * 0.38, 0), (0, size * 0.47, 0), size * 0.3, sides=8)
        rod('earth', (0, size * 0.4, 0), (0, size * 0.48, 0), size * 0.25, sides=8)
        fan_of_leaves((0, size * 0.44, 0), size * 0.72, count, spread, width)


def fan_of_leaves(at, size, count=8, spread=0.75, width=0.3):
    for i in range(count):
        a = i * 2.39996
        out_ = spread * (0.35 + 0.65 * (i + 1) / count)
        leaf(('leaf', 'leaf_light', 'leaf_dark')[i % 3], at, (math.cos(a) * out_, 1 - out_ * 0.45, math.sin(a) * out_), (0, 1, 0),
             size * rng.uniform(0.8, 1.1), size * width)


def mushroom(at, h, lean=(0, 0)):
    x, y, z = at
    top = Vector((x + lean[0], y + h, z + lean[1]))
    rod('cream', (x, y - 0.03, z), top, h * 0.12, h * 0.085, 6)
    rod('glow', top - Vector((0, h * 0.12, 0)), top + Vector((0, h * 0.1, 0)), h * 0.42, h * 0.3, 8)
    rod('glow', top + Vector((0, h * 0.1, 0)), top + Vector((0, h * 0.27, 0)), h * 0.3, h * 0.08, 8)


BOOKS = ('brick', 'leaf', 'cream', 'screen', 'flower', 'roof', 'leaf_light', 'steel', 'roof_dark', 'cable')


def books(x0, x1, y, z, depth=0.22, tall=0.36):
    x = x0
    while x < x1 - 0.05:
        w, h = rng.uniform(0.06, 0.11), tall * rng.uniform(0.68, 1)
        mat = rng.choice(BOOKS)
        box(mat, (x + w / 2, y + h / 2, z), (w - 0.008, h, depth * rng.uniform(0.85, 1)))
        if rng.random() < 0.18:
            box('brass' if mat != 'flower' else 'bark', (x + w / 2, y + h * 0.72, z + depth / 2), (w - 0.004, h * 0.1, 0.015))
        x += w


def crate(w, h, d, lid=True):
    box('wood', (0, h / 2, 0), (w * 0.94, h * 0.96, d * 0.94))
    for s in (-1, 1):
        for y in (0.06, h - 0.06):
            box('wood_light', (0, y, s * d * 0.47), (w, 0.11, 0.05))
            box('wood_light', (s * w * 0.47, y, 0), (0.05, 0.11, d * 0.94))
        box('bark', (s * w * 0.42, h / 2, d * 0.47), (0.08, h - 0.2, 0.04))
    if lid:
        box('wood_light', (0, h + 0.01, 0), (w, 0.04, d))


def crt(w, h, d, body, lines=(), face='screen'):
    """An old monitor standing at the origin, looking at +z."""
    box(body, (0, h / 2, 0), (w, h, d * 0.45), bevel=0.03)
    hull(body, [(sx * w * k, h * (0.5 + sy * m), z) for sx in (-1, 1) for sy in (-1, 1)
                for k, m, z in ((0.44, 0.42, -d * 0.2), (0.27, 0.26, -d * 0.75))])
    front = d * 0.225
    box('rubber', (0, h * 0.56, front), (w * 0.84, h * 0.74, 0.02))
    box(face, (0, h * 0.56, front + 0.01), (w * 0.74, h * 0.64, 0.025), bevel=0.01)
    for k, (start, long_) in enumerate(lines):
        light('glow', (w * (-0.31 + start + long_ / 2), h * (0.78 - k * 0.13), front + 0.024), (w * long_, h * 0.055, 0.012))
    box('warm', (w * 0.36, h * 0.09, front), (0.035, 0.03, 0.03))


# --- Rock and timber -------------------------------------------------------------------------
def wall_top(z):
    """The side walls come down towards the visitor, like a cut model."""
    t = max(0.0, min(1.0, (z + 1) / 5))
    return 4.95 - 1.45 * t * t * (3 - 2 * t)


relief('rockwall', lambda s, t: (-5.5 + 11 * s, -0.2 + 5.2 * t, -4), (0, 0, 1), (12, 6), 0.7, 0.3)
for side in (-1, 1):
    def face(s, t):
        z = -4.6 + 8.6 * s
        return (side * 5, -0.2 + (wall_top(z) + 0.2 + (0.18 * math.sin(s * 23 + side) if t == 1 else 0)) * t, z)
    relief('rockwall', face, (-side, 0, 0), (11, 6), 0.75, 0.3)
    # Stones growing out of the wall, and along its edge.
    for z, y, size in ((-3.2, 4.0, 0.5), (-1.2, 2.9, 0.55), (0.3, 3.7, 0.5), (1.3, 1.5, 0.6), (2.3, 2.5, 0.6), (3.3, 1.1, 0.6), (3.35, 2.6, 0.5)):
        rock('rockwall' if rng.random() < 0.6 else 'stone_dark', (side * (5.12 + rng.uniform(0, 0.05)), y, z),
             (0.34, size * rng.uniform(0.7, 0.95), size))
    for z in (-0.4, 0.7, 1.7, 2.6, 3.4):
        rock('stone_dark' if rng.random() < 0.4 else 'rockwall', (side * 5.4, wall_top(z) + 0.02, z), (0.42, 0.24, 0.55))
    for z in (-2.3, 1.9, 2.95, 3.6):
        rock('stone_dark', (side * 4.98, 0.08, z), (0.3, 0.3, 0.36))
for x, y, size in ((-4.55, 3.6, 0.5), (-2.55, 1.2, 0.45), (-2.75, 4.1, 0.5), (2.35, 3.9, 0.55), (4.75, 2.9, 0.5), (0.2, 4.0, 0.6), (-1.4, 3.85, 0.45)):
    rock('stone_dark' if rng.random() < 0.45 else 'rockwall', (x, y, -4.1), (size, size * 0.75, 0.33))

# The ceiling covers the back only; its broken edge looks at the visitor.
relief('rockwall', lambda s, t: (-5.5 + 11 * s, 4.55, -4.6 + 2.35 * t), (0, -1, 0), (11, 3), 0.55, 0.28)
for i in range(13):
    x = -5.2 + i * 10.4 / 12
    rock('stone_dark' if i % 4 == 2 else 'rockwall', (x, 4.85 + rng.uniform(-0.08, 0.12), -2.5), (0.56, 0.32 + rng.uniform(0, 0.12), 0.46))
for x, z, r, h in ((-4.3, -2.9, 0.2, 0.75), (-3.9, -3.3, 0.13, 0.45), (-2.2, -2.8, 0.13, 0.4), (-1.9, -3.1, 0.17, 0.6), (1.5, -2.9, 0.16, 0.5),
                   (1.85, -3.3, 0.11, 0.35), (2.5, -2.7, 0.14, 0.45), (4.5, -3.0, 0.2, 0.7), (4.15, -2.7, 0.12, 0.4)):
    rod('rockwall', (x, 4.72, z), (x + 0.02, 4.58 - h, z), r, 0.015, 6)

# Floor: packed earth with flagstones, flat enough to walk at y = 0.
box('earth', (0, -0.3, 0), (11.2, 0.5, 8.8))
box('mud', (0, -0.05, 0), (11, 0.1, 8.7))
for i in range(-4, 5):
    rock('earth' if i % 2 else 'stone_dark', (i * 1.25 + rng.uniform(-0.2, 0.2), -0.38, 4.32), (0.62, 0.28, 0.22))
for row in range(9):
    for col in range(8):
        x = -4.3 + col * 1.24 + (0.6 if row % 2 else 0) + rng.uniform(-0.12, 0.12)
        z = -3.0 + row * 0.86 + rng.uniform(-0.08, 0.08)
        if abs(x) > 4.75 or rng.random() < 0.14:
            continue
        corners = [(math.tau * (k + rng.uniform(-0.22, 0.22)) / 6, rng.uniform(0.9, 1.1)) for k in range(6)]
        hull('rockwall' if rng.random() < 0.72 else 'stone_dark',
             [(x + math.cos(a) * r * 0.6 * k, y, z + math.sin(a) * r * 0.41 * k) for a, r in corners for y, k in ((-0.03, 1), (0.014, 0.95))])

# Way out: a worn sill and a mat.
box('bark', (0, 0.0, 4.12), (2.9, 0.1, 0.3), bevel=0.02)
for s in (-1, 1):
    box('metal', (s * 1.2, 0.004, 4.12), (0.12, 0.1, 0.32))
    rod('bark', (s * 1.62, -0.2, 4.2), (s * 1.62, 0.05, 4.2), 0.14, 0.12, 7)
    rod('warm', (s * 1.62, 0.05, 4.2), (s * 1.62, 0.11, 4.2), 0.07, 0.05, 6)
box('roof', (0, 0.01, 3.45), (1.5, 0.03, 0.8))
box('cream', (0, 0.013, 3.45), (1.36, 0.03, 0.66))
box('roof_dark', (0, 0.016, 3.45), (1.28, 0.03, 0.58))
with place(0, 0.03, 3.47, 0, 1, -math.pi / 2):
    paw('cream', 0.38, 0.006)

# Two timber frames hold the rock.
for z, high in ((-2.0, 4.42), (-0.5, 4.5)):
    box('bark', (0, high, z), (10.3, 0.3, 0.28), (0.02, 0, 0))
    for s in (-1, 1):
        box('bark', (s * 4.86, high / 2, z), (0.3, high, 0.3), (0, 0.06 * s, 0))
        hull('wood', [Vector((s * x, y, z + d)) for x, y in ((4.85, 2.75), (4.85, 3.1), (3.35, high - 0.1), (3.0, high - 0.1)) for d in (-0.1, 0.1)])
        for y in (high, 2.95):
            rod('metal', (s * 4.72, y, z + 0.13), (s * 4.72, y, z + 0.18), 0.05, sides=6)
for s in (-1, 1):  # the cut ends of the walls
    box('bark', (s * 5.32, 1.75, 3.98), (0.34, 3.6, 0.22), (0, 0, s * -0.03))
    box('bark', (s * 2.6, 4.66, -1.25), (0.2, 0.18, 2.0))

# --- Lamps -----------------------------------------------------------------------------------
# Workshop lamp over the middle.
rod('rubber', (0, 4.4, -0.5), (0, 3.92, -0.5), 0.022, sides=4)
rod('rubber', (0, 4.0, -0.5), (0, 3.86, -0.5), 0.09, 0.12, 8)
rod('metal', (0, 3.88, -0.5), (0, 3.66, -0.5), 0.13, 0.42, 12)
rod('warm', (0, 3.7, -0.5), (0, 3.52, -0.5), 0.14, 0.1, 8)


def lantern(x, top, z, arm=0):
    """Hangs from (x, top, z); arm is the x of the post that holds it."""
    if arm:
        box('bark', ((x + arm) / 2, top + 0.05, z), (abs(x - arm) + 0.16, 0.1, 0.1))
        rod('bark', (arm, top - 0.4, z), ((x + arm) / 2, top, z), 0.04, sides=4)
    rod('metal', (x, top, z), (x, top - 0.16, z), 0.015, sides=4)
    rod('metal', (x, top - 0.14, z), (x, top - 0.26, z), 0.05, 0.15, 8)
    rod('warm', (x, top - 0.26, z), (x, top - 0.52, z), 0.1, 0.11, 8)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        rod('metal', (x + math.cos(a) * 0.125, top - 0.26, z + math.sin(a) * 0.125), (x + math.cos(a) * 0.125, top - 0.54, z + math.sin(a) * 0.125), 0.014, sides=4)
    rod('metal', (x, top - 0.52, z), (x, top - 0.58, z), 0.16, 0.13, 8)


lantern(-4.15, 2.72, -0.5, -4.8)
lantern(4.15, 2.72, -2.0, 4.8)
# Fairy lights along the back beam.
for k in range(4):
    a, b = -4.4 + k * 2.2, -2.2 + k * 2.2
    drop = [Vector((a + (b - a) * t, 4.3 - 0.95 * t * (1 - t), -1.8)) for t in (0, 0.2, 0.4, 0.6, 0.8, 1)]
    tube('rubber', drop, 0.014, sides=3)
    for p in drop[1:5]:
        rod('warm', p, p - Vector((0, 0.11, 0)), 0.045, 0.02, 4)

# --- Desk ------------------------------------------------------------------------------------
TOP = 0.8
for k, (z, d, reach_) in enumerate(((-3.76, 0.34, 4.3), (-3.41, 0.34, 4.38), (-3.08, 0.3, 4.26))):
    box('wood_light' if k == 1 else 'wood', (rng.uniform(-0.01, 0.01), TOP - 0.05, z), (reach_, 0.1, d), bevel=0.015)
for s in (-1, 1):
    for z in (-3.75, -3.1):
        rod('bark', (s * 2.0, 0, z), (s * 1.96, TOP - 0.08, z), 0.09, 0.075, 7)
    rod('bark', (s * 1.98, 0.3, -3.75), (s * 1.98, 0.3, -3.1), 0.045, sides=5)
    rod('bark', (s * 1.95, 0.4, -3.1), (s * 1.6, TOP - 0.1, -3.1), 0.04, sides=5)
box('bark', (0, 0.62, -3.8), (3.9, 0.2, 0.06))
# Drawers on one side, the computer on the other.
box('wood', (1.55, 0.37, -3.42), (0.56, 0.72, 0.62))
for y in (0.16, 0.38, 0.6):
    box('wood_light', (1.55, y, -3.11), (0.48, 0.19, 0.03))
    box('brass', (1.55, y, -3.09), (0.13, 0.03, 0.03))
box('rubber', (-1.55, 0.35, -3.42), (0.34, 0.66, 0.62), bevel=0.02)
box('glow', (-1.55, 0.35, -3.11), (0.03, 0.5, 0.02))
ring('glow', (-1.43, 0.5, -3.11), 0.055, 0.012, 8, (0, 0, 1), 4)
ring('glow', (-1.43, 0.32, -3.11), 0.055, 0.012, 8, (0, 0, 1), 4)

for x, y, z in SCREENS:  # the picture itself is the game's, at z = -3.5
    w, h, lip = SCREEN_W / 2, SCREEN_H / 2, 0.045
    for s in (-1, 1):
        box('rubber', (x + s * (w + lip / 2), y, z - 0.03), (lip, SCREEN_H + 2 * lip, 0.09))
        box('rubber', (x, y + s * (h + lip / 2), z - 0.03), (SCREEN_W, lip, 0.09))
    box('rubber', (x, y, z - 0.07), (SCREEN_W + 0.02, SCREEN_H + 0.02, 0.05))
    box('metal', (x, y, z - 0.12), (0.5, 0.36, 0.08))
    box('metal', (x, (y + TOP) / 2 - 0.08, z - 0.11), (0.1, y - TOP + 0.1, 0.05))
    box('metal', (x, TOP + 0.015, z - 0.04), (0.42, 0.03, 0.26))
    light('glow', (x + w - 0.03, y - h - lip / 2, z + 0.014), (0.03, 0.014, 0.01))
rod('rubber', (0, 1.915, -3.52), (0, 1.99, -3.52), 0.04, sides=8)  # camera with its cover on
box('flower', (0, 1.955, -3.475), (0.07, 0.06, 0.01), (0, 0, 0.12))
for x, mat, turn in ((-1.72, 'flower', 0.08), (-1.6, 'leaf_light', -0.1), (1.62, 'flower', -0.06)):  # notes to self
    box(mat, (x, 1.1, -3.465), (0.1, 0.1, 0.008), (0.1, 0, turn))

with place(-0.02, TOP, -3.08, 0.03):  # keyboard
    box('rubber', (0, 0.02, 0), (0.78, 0.04, 0.26), (0.06, 0, 0), bevel=0.01)
    for r in range(4):
        for k in range(7):
            accent = (r, k) in ((0, 0), (3, 6), (1, 6))
            if r == 3 and 1 < k < 5:
                continue
            box('brick' if accent else 'cream', (-0.32 + k * 0.1067, 0.045 - (r - 1.5) * 0.003, -0.09 + r * 0.06), (0.092, 0.022, 0.048))
    box('cream', (0.0, 0.041, 0.09), (0.3, 0.022, 0.048))
ball('cream', (0.52, TOP + 0.015, -3.06), 0.06, (0.75, 0.6, 1.15), 1)
mug((-0.72, TOP, -3.1), 0.09, 0.19, handle=2.6, print_=True)
with place(0.4, TOP, -3.33, -0.35):  # the duck that listens
    ball('flower', (0, 0.07, 0), 0.09, (1, 0.8, 1.25), 1)
    ball('flower', (0, 0.18, 0.05), 0.065, subdivisions=1)
    rod('brick', (0, 0.175, 0.1), (0, 0.17, 0.15), 0.032, 0.012, 5)
    for s in (-1, 1):
        box('coal', (s * 0.03, 0.2, 0.103), (0.018, 0.018, 0.018))
plant((-2.05, TOP, -3.2), 0.4, count=10, spread=0.42, width=0.34)
plant((2.05, TOP, -3.3), 0.4, 'cream', 10, 0.42, 0.34)
for k, (mat, turn) in enumerate((('brick', 0.1), ('screen', -0.12), ('leaf', 0.25))):
    box(mat, (-1.35, TOP + 0.03 + k * 0.055, -3.12), (0.34 - k * 0.03, 0.05, 0.24), (0, turn, 0))
box('chalk', (1.25, TOP + 0.01, -3.1), (0.22, 0.012, 0.28), (0, 0.2, 0))
box('chalk', (1.33, TOP + 0.016, -3.08), (0.22, 0.012, 0.28), (0, -0.1, 0))
rod('flower', (1.24, TOP + 0.035, -3.1), (1.42, TOP + 0.035, -3.03), 0.011, sides=5)

with place(0.85, 0, -2.88, math.pi - 0.14):  # chair, half under the desk; its back is at -z here
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        rod('metal', (0, 0.1, 0), (math.cos(a) * 0.23, 0.06, math.sin(a) * 0.23), 0.03, 0.02, 5)
        ball('rubber', (math.cos(a) * 0.23, 0.04, math.sin(a) * 0.23), 0.04, subdivisions=1)
    rod('metal', (0, 0.08, 0), (0, 0.42, 0), 0.035, sides=6)
    box('rubber', (0, 0.46, 0.04), (0.5, 0.1, 0.46), bevel=0.03)
    box('metal', (0, 0.62, -0.24), (0.1, 0.3, 0.03))
    box('rubber', (0, 0.9, -0.24), (0.48, 0.5, 0.07), (-0.06, 0, 0), bevel=0.03)
    box('brick', (0, 0.9, -0.285), (0.3, 0.07, 0.012), (-0.06, 0, 0))

# Shelves over the screens.
for y, x0, x1 in ((2.38, -2.15, 2.15), (3.08, -1.75, 1.75)):
    box('wood_light', ((x0 + x1) / 2, y, -3.84), (x1 - x0, 0.07, 0.46), bevel=0.01)
    for x in (x0 + 0.3, 0, x1 - 0.3):
        hull('bark', [(x + d, *p) for d in (-0.035, 0.035) for p in ((y - 0.03, -4.15), (y - 0.3, -4.15), (y - 0.03, -3.68))])
books(-2.05, -1.1, 2.415, -3.82)
books(0.35, 1.0, 2.415, -3.82)
books(-0.75, 0.0, 3.115, -3.82, tall=0.32)
with place(-0.55, 2.415, -3.8):  # the first computer: a tiny one with its keyboard
    box('cream', (0, 0.16, -0.02), (0.44, 0.32, 0.26), bevel=0.02)
    box('screen', (-0.06, 0.18, 0.115), (0.27, 0.22, 0.02))
    box('glow', (-0.11, 0.24, 0.13), (0.12, 0.025, 0.01))
    box('glow', (-0.08, 0.19, 0.13), (0.18, 0.025, 0.01))
    box('rubber', (0.14, 0.18, 0.115), (0.06, 0.2, 0.02))
for x, y, w, h, mat in ((0.1, 2.415, 0.34, 0.26, 'wood'), (1.35, 2.415, 0.44, 0.3, 'wood'), (-1.3, 3.115, 0.5, 0.3, 'wood'), (1.3, 3.115, 0.42, 0.24, 'bark')):
    box(mat, (x, y + h / 2, -3.83), (w, h, 0.3))
    box('wood_light', (x, y + h - 0.03, -3.83), (w + 0.03, 0.05, 0.33))
    box('cream', (x, y + h * 0.42, -3.675), (w * 0.4, h * 0.28, 0.015))
plant((1.88, 2.415, -3.82), 0.4, count=9, spread=0.95)
with place(0.55, 3.115, -3.82):  # a trophy
    rod('bark', (0, 0, 0), (0, 0.08, 0), 0.1, sides=8)
    rod('brass', (0, 0.08, 0), (0, 0.18, 0), 0.03, sides=6)
    rod('brass', (0, 0.17, 0), (0, 0.36, 0), 0.05, 0.13, 8)
    for s in (-1, 1):
        ring('brass', (s * 0.13, 0.28, 0), 0.055, 0.013, 6, (0, 0, 1))

# --- Racks, on the right -----------------------------------------------------------------------
def rack(w, h, d, seed):
    pick = random.Random(seed)
    box('coal', (0, h / 2, -0.02), (w, h, d - 0.04), bevel=0.02)
    for s in (-1, 1):
        box('metal', (s * (w / 2 - 0.035), h / 2, d / 2 - 0.03), (0.07, h, 0.06))
    box('metal', (0, h - 0.04, d / 2 - 0.03), (w, 0.08, 0.06))
    box('glow', (0, h - 0.17, d / 2 - 0.025), (w * 0.66, 0.06, 0.03))
    y, units = 0.1, int((h - 0.42) / 0.2)
    for k in range(units):
        kind = pick.choice(('disks', 'lights', 'lights', 'vents'))
        box('metal' if kind == 'vents' else 'rubber', (0, y + 0.09, d / 2 - 0.03), (w - 0.15, 0.165, 0.05))
        front = d / 2
        if kind == 'disks':
            for i in range(5):
                box('metal', (-w * 0.3 + i * w * 0.15, y + 0.1, front), (w * 0.11, 0.1, 0.025))
                light('glow' if pick.random() < 0.6 else 'warm', (-w * 0.3 + i * w * 0.15, y + 0.03, front), (0.03, 0.018, 0.02))
        elif kind == 'vents':
            for i in range(3):
                box('coal', (-0.06, y + 0.045 + i * 0.045, front - 0.005), (w * 0.5, 0.02, 0.02))
            light('glow', (w * 0.3, y + 0.09, front), (0.04, 0.04, 0.02))
        else:
            light('glow', (-w * 0.31, y + 0.09, front), (0.045, 0.045, 0.02))
            for i in range(pick.randint(3, 6)):
                light('brick' if pick.random() < 0.08 else 'glow', (-w * 0.16 + i * 0.07, y + 0.09 + pick.choice((-0.03, 0, 0.03)), front), (0.045, 0.02, 0.02))
        y += 0.2
    for s in (-1, 1):
        box('rubber', (s * w * 0.38, 0.02, d * 0.3), (0.09, 0.05, 0.09))


with place(2.76, 0, -3.5):
    rack(0.78, 1.85, 0.8, 3)
with place(3.62, 0, -3.48, -0.1):
    rack(0.84, 2.4, 0.84, 8)
with place(4.42, 0, -2.78, -0.62):
    rack(0.8, 2.1, 0.76, 5)
# On top of the racks: a box, a router with antennas and a plant.
with place(2.72, 1.85, -3.5, 0.15):
    box('wood', (0, 0.14, 0), (0.46, 0.28, 0.4))
    box('wood_light', (0, 0.15, 0.202), (0.1, 0.28, 0.01))
with place(3.62, 2.4, -3.4):
    box('rubber', (0, 0.05, 0), (0.44, 0.08, 0.26), bevel=0.015)
    for x in (-0.17, 0, 0.17):
        rod('rubber', (x, 0.05, -0.1), (x * 1.5, 0.34, -0.12), 0.018, 0.012, 5)
        light('glow', (x * 0.7, 0.05, 0.132), (0.04, 0.02, 0.01))
with place(4.42, 2.1, -2.85):
    plant((0, 0, 0), 0.5, 'roof', 11, 1.1, 0.24)

# Fan on the back wall, over the racks.
FX, FY, FZ = 3.3, 3.36, -3.78
with place(FX, FY, FZ):
    box('coal', (0, 0, -0.17), (1.0, 1.0, 0.16))
    for s in (-1, 1):
        box('metal', (s * 0.51, 0, -0.06), (0.1, 1.12, 0.36))
        box('metal', (0, s * 0.51, -0.06), (0.92, 0.1, 0.36))
        for t in (-1, 1):
            hull('metal', [(s * x, t * y, z) for x, y in ((0.47, 0.47), (0.47, 0.22), (0.22, 0.47)) for z in (0.02, 0.1)])
            rod('steel', (s * 0.5, t * 0.5, 0.11), (s * 0.5, t * 0.5, 0.14), 0.035, sides=6)
    ring('metal', (0, 0, 0.08), 0.45, 0.025, 14, (0, 0, 1), 4)
    for a in (0.4, 0.4 + math.pi / 2):
        rod('metal', (math.cos(a) * 0.45, math.sin(a) * 0.45, 0.1), (-math.cos(a) * 0.45, -math.sin(a) * 0.45, 0.1), 0.012, sides=4)
    with moving('Spin_Fan'):
        rod('steel', (0, 0, -0.05), (0, 0, 0.06), 0.09, 0.07, 8)
        for k in range(5):
            a = math.tau * k / 5
            blade = Matrix.Rotation(a, 4, 'Z') @ Matrix.Rotation(0.38, 4, 'X')
            hull('steel', [blade @ Vector(p) for z in (-0.008, 0.008) for p in ((0.06, -0.05, z), (0.06, 0.05, z), (0.3, 0.12, z), (0.39, 0.06, z), (0.39, -0.1, z), (0.28, -0.12, z))])

# --- Old monitors: every generation that still turns on ---------------------------------------
with place(4.0, 0, -1.1, -0.55):
    with place(-0.28, 0, 0, 0.06):
        crate(0.78, 0.55, 0.7)
    with place(0.52, 0, -0.1, -0.1):
        crate(0.72, 0.68, 0.66)
    with place(-0.28, 0.58, 0.02, 0.1):
        crt(0.78, 0.62, 0.62, 'cream', ((0, 0.3), (0.06, 0.44), (0.06, 0.24), (0, 0.16)))
    with place(0.52, 0.71, -0.06, -0.16):
        crt(0.66, 0.54, 0.56, 'bark', ((0.05, 0.5), (0, 0.24)), 'leaf_dark')
        for s in (-1, 1):  # rabbit ears
            rod('steel', (0, 0.52, -0.08), (s * 0.25, 0.92, -0.12), 0.012, sides=4)
    with place(-0.25, 1.2, -0.02, -0.22):
        crt(0.52, 0.42, 0.5, 'metal', ((0.1, 0.2), (0, 0.5), (0, 0.34)))
with place(3.52, 0, -0.18, -0.35):  # a keyboard left on the floor, and a tower used as a stand
    box('cream', (0, 0.07, 0), (0.3, 0.14, 0.34), bevel=0.015)
    box('rubber', (0.02, 0.08, 0.17), (0.2, 0.03, 0.015))

# --- Robot on its charger ---------------------------------------------------------------------
with place(3.92, 0, 1.08, -0.5, 1.25):
    rod('metal', (0, 0, 0), (0, 0.02, 0), 0.47, 0.44, 12)
    ring('glow', (0, 0.018, 0), 0.4, 0.014, 14, sides=3)
    for s in (-1, 1):
        for z in (-0.15, 0.15):
            rod('rubber', (s * 0.18, 0.15, z), (s * 0.3, 0.15, z), 0.13, sides=10)
            rod('steel', (s * 0.3, 0.15, z), (s * 0.312, 0.15, z), 0.055, sides=6)
    rod('metal', (-0.2, 0.15, -0.15), (0.2, 0.15, -0.15), 0.03, sides=5)
    rod('metal', (-0.2, 0.15, 0.15), (0.2, 0.15, 0.15), 0.03, sides=5)
    box('metal', (0, 0.18, 0), (0.24, 0.1, 0.34))
    with place(0, 0.2, 0):
        with moving('Bob_Robot'):
            box('cream', (0, 0.16, 0), (0.36, 0.24, 0.36), bevel=0.04)
            box('metal', (0, 0.17, 0.18), (0.16, 0.07, 0.03), bevel=0.01)
            box('metal', (0, 0.3, 0), (0.14, 0.1, 0.14))
            box('cream', (0, 0.5, 0), (0.46, 0.34, 0.34), bevel=0.06)
            box('screen', (0, 0.5, 0.165), (0.37, 0.25, 0.03), bevel=0.012)
            for s in (-1, 1):
                box('glow', (s * 0.08, 0.535, 0.184), (0.05, 0.08, 0.012))
                box('glow', (s * 0.045, 0.445, 0.184), (0.055, 0.022, 0.012), (0, 0, s * 0.5))
                rod('metal', (s * 0.22, 0.5, 0), (s * 0.27, 0.5, 0), 0.08, 0.065, 8)
                rod('metal', (s * 0.18, 0.2, 0.02), (s * 0.25, 0.1, 0.2), 0.03, sides=5)
                ball('rubber', (s * 0.25, 0.1, 0.21), 0.042, subdivisions=1)
            rod('metal', (0.12, 0.66, 0), (0.12, 0.8, 0), 0.01, sides=4)
            box('glow', (0.12, 0.815, 0), (0.05, 0.05, 0.05), (0.6, 0, 0.6))

# --- Crates, barrel and the page that was never found -------------------------------------------
with place(4.45, 0, 2.05):
    rod('wood', (0, 0, 0), (0, 0.4, 0), 0.27, 0.34, 10)
    rod('wood', (0, 0.4, 0), (0, 0.82, 0), 0.34, 0.27, 10)
    for y, r in ((0.14, 0.31), (0.66, 0.315)):
        rod('metal', (0, y - 0.03, 0), (0, y + 0.03, 0), r, sides=10)
    rod('bark', (0, 0.8, 0), (0, 0.825, 0), 0.24, sides=10)
    for k, (x, z) in enumerate(((-0.06, 0.04), (0.08, -0.05), (0.02, 0.1))):  # rolled blueprints
        rod(('cream', 'chalk', 'screen')[k], (x, 0.8, z), (x * 2.2, 1.24 - k * 0.07, z * 2.0), 0.04, sides=6)
with place(4.5, 0, 3.05, 0.12):
    crate(0.66, 0.5, 0.6, lid=False)
    for k, (mat, x) in enumerate((('cable', -0.13), ('rubber', 0.14), ('brick', 0.0))):  # spare cables
        ring(mat, (x, 0.5 + k * 0.025, (-0.05, 0.06, 0.02)[k]), 0.15, 0.03, 8, (0.2 * k - 0.2, 1, 0.2), 4)
with place(3.9, 0, 3.0, -0.3):  # the 404 stone
    hull('stone_dark', [(x, y, z) for x, y in ((-0.34, -0.05), (0.34, -0.05), (0.32, 0.4), (-0.31, 0.38), (0.2, 0.55), (-0.17, 0.56)) for z in (-0.1, 0.1)])
    for at in (-0.19, 0, 0.19):
        strokes = ((-0.045, 0.06, 0.03, 0.12), (0.045, 0, 0.03, 0.24), (0, 0, 0.11, 0.03)) if at else \
            ((-0.045, 0, 0.03, 0.24), (0.045, 0, 0.03, 0.24), (0, 0.105, 0.11, 0.03), (0, -0.105, 0.11, 0.03))
        for x, y, w, h in strokes:
            box('chalk', (at + x, 0.29 + y, 0.1), (w, h, 0.025))
    fan_of_leaves((-0.3, 0, 0.12), 0.26, 5)
    rock('stone_dark', (0.4, 0.04, 0.05), (0.13, 0.1, 0.13), 10)

# --- Bookcase, on the left of the desk --------------------------------------------------------
with place(-3.55, 0, -3.72):
    W, H = 2.05, 2.75
    box('bark', (0, H / 2, -0.17), (W, H, 0.06))
    for s in (-1, 1):
        box('wood', (s * W / 2, H / 2 + 0.03, 0), (0.1, H + 0.06, 0.42))
    for k, y in enumerate((0.12, 0.78, 1.38, 2.0, H)):
        box('wood_light', (0, y, 0), (W - 0.06, 0.07, 0.42))
    # bottom: boxes; then books; then a flat monitor of the early days; then more books
    for x, w, h, mat in ((-0.66, 0.56, 0.42, 'wood'), (0.02, 0.6, 0.5, 'bark'), (0.66, 0.54, 0.38, 'wood')):
        box(mat, (x, 0.155 + h / 2, 0.02), (w, h, 0.34))
        box('cream', (x, 0.155 + h * 0.5, 0.195), (w * 0.35, h * 0.3, 0.015))
        box('wood_light', (x, 0.155 + h - 0.04, 0.02), (w + 0.03, 0.06, 0.36))
    books(-0.93, 0.05, 0.815, 0.03, 0.26, 0.46)
    books(0.5, 0.94, 0.815, 0.03, 0.26, 0.42)
    with place(0.27, 0.815, 0.05):  # bear made of brass
        ball('brass', (0, 0.1, 0), 0.1, (1, 1.05, 0.9), 1)
        ball('brass', (0, 0.25, 0.02), 0.08, subdivisions=1)
        for s in (-1, 1):
            ball('brass', (s * 0.06, 0.32, 0.01), 0.032, subdivisions=1)
    with place(-0.55, 1.415, 0.02, 0.1):
        crt(0.56, 0.48, 0.3, 'cream', ((0, 0.4), (0.05, 0.3), (0, 0.5)))
    books(-0.12, 0.45, 1.415, 0.03, 0.26, 0.44)
    plant((0.72, 1.415, 0.02), 0.48, 'cream', 9, 0.9)
    books(-0.93, -0.35, 2.035, 0.03, 0.26, 0.48)
    mushroom((-0.1, 2.04, 0.04), 0.3)  # a mushroom in a jar lid
    mushroom((0.06, 2.04, 0.08), 0.19, (0.02, 0.02))
    rod('steel', (-0.03, 2.03, 0.05), (-0.03, 2.07, 0.05), 0.2, sides=10)
    books(0.3, 0.93, 2.035, 0.03, 0.26, 0.46)
    box('wood', (-0.5, H + 0.2, 0), (0.62, 0.34, 0.36))
    box('wood_light', (-0.5, H + 0.35, 0), (0.66, 0.06, 0.4))
    with place(0.45, H + 0.03, 0.02):  # a globe
        rod('bark', (0, 0, 0), (0, 0.05, 0), 0.12, sides=8)
        ball('cable', (0, 0.25, 0), 0.17)
        ring('brass', (0, 0.25, 0), 0.195, 0.014, 12, (0.3, 0, 1), 4)

# --- Coffee -----------------------------------------------------------------------------------
with place(-4.46, 0, -2.45, 0.5):
    box('wood', (0, 0.44, 0), (1.1, 0.84, 0.62))
    for x in (-0.27, 0.27):
        box('wood_light', (x, 0.42, 0.315), (0.48, 0.68, 0.03))
        box('brass', (x * 0.3, 0.52, 0.34), (0.03, 0.13, 0.03))
    box('bark', (0, 0.9, 0.0), (1.2, 0.08, 0.72), bevel=0.015)
    with place(-0.24, 0.94, -0.03):  # the machine
        box('brick', (0, 0.31, -0.13), (0.5, 0.6, 0.26), bevel=0.03)
        box('brick', (0, 0.53, 0.04), (0.5, 0.2, 0.4), bevel=0.03)
        box('steel', (0, 0.03, 0.05), (0.5, 0.06, 0.42))
        box('steel', (0, 0.645, 0.0), (0.42, 0.03, 0.34))
        rod('steel', (0, 0.44, 0.1), (0, 0.36, 0.1), 0.06, 0.045, 8)
        rod('rubber', (0, 0.4, 0.14), (0, 0.38, 0.3), 0.024, sides=5)
        rod('chalk', (0.14, 0.55, 0.235), (0.14, 0.55, 0.25), 0.05, sides=8)
        for x in (-0.15, -0.07):
            box('warm' if x < -0.1 else 'glow', (x, 0.55, 0.243), (0.045, 0.045, 0.02))
        mug((0, 0.06, 0.1), 0.065, 0.13, 'cream', 0.5)
    x, y = 0.3, 0.94
    for k in range(7):  # every cup of the week
        rod(('chalk', 'cream', 'flower', 'chalk', 'leaf_light', 'cream', 'chalk')[k], (x, y, 0.1), (x + rng.uniform(-0.01, 0.012), y + 0.115, 0.1), 0.062, 0.082, 8)
        x, y = x + (0.02, -0.03, 0.03, 0.025, -0.04, 0.03, 0)[k], y + 0.1
    mug((0.46, 0.94, 0.2), 0.065, 0.13, 'brick', 1.0)
    hull('cream', [(0.44 + x, 0.94 + y, -0.14 + z) for x in (-0.12, 0.12) for z in (-0.09, 0.09) for y in (0, 0.2)] + [(0.44 + x, 1.27, -0.14) for x in (-0.07, 0.07)])
    with place(0.44, 1.05, -0.045):
        paw('bark', 0.1)

# --- Cosy corner --------------------------------------------------------------------------------
for k, (mat, r) in enumerate((('roof_dark', 1.3), ('cream', 1.16), ('roof', 1.06), ('flower', 0.52), ('roof_dark', 0.44))):
    rod(mat, (-3.3, -0.02, 0.55), (-3.3, 0.02 + k * 0.004, 0.55), r, sides=18)

with place(-4.25, 0, -0.35, 1.12):  # sofa, looking at the room and a little at the visitor
    box('bark', (0, 0.14, 0), (1.66, 0.14, 0.76), bevel=0.02)
    for x in (-0.7, 0.7):
        for z in (-0.28, 0.28):
            rod('bark', (x, 0, z), (x, 0.12, z), 0.05, sides=6)
    for s in (-1, 1):
        box('leaf', (s * 0.345, 0.34, 0.06), (0.68, 0.28, 0.68), bevel=0.06)
        box('leaf', (s * 0.345, 0.7, -0.27), (0.68, 0.56, 0.24), (-0.14, 0, 0), bevel=0.07)
        box('leaf_dark', (s * 0.79, 0.4, 0.02), (0.22, 0.52, 0.8), bevel=0.06)
    box('flower', (-0.48, 0.62, 0.0), (0.36, 0.36, 0.13), (-0.4, 0.2, 0.25), bevel=0.05)
    # blanket thrown over the arm
    box('cream', (0.79, 0.67, 0.08), (0.27, 0.05, 0.5), bevel=0.015)
    box('cream', (0.915, 0.47, 0.08), (0.05, 0.42, 0.5), bevel=0.015)
    for z in (-0.06, 0.22):
        box('brick', (0.79, 0.675, z), (0.275, 0.05, 0.07))
        box('brick', (0.92, 0.47, z), (0.05, 0.425, 0.07))

with place(-3.95, 0, 1.78, 0.45):  # beanbag, and the one who sleeps in it
    ball('brick', (0, 0.22, 0), 0.56, (1, 0.72, 0.96))
    ball('brick', (0, 0.46, -0.24), 0.36, (1.15, 0.95, 0.75))
    with place(0, 0.5, 0.1, 0, 1, -0.5):
        ball('wood', (0, 0.12, 0), 0.24, (1, 1.05, 0.9))
        ball('wood_light', (0, 0.12, 0.09), 0.16, (1, 1.05, 0.9), 1)
        for s in (-1, 1):
            ball('wood', (s * 0.17, -0.06, 0.2), 0.1, (0.9, 0.9, 1.4), 1)
            ball('wood_light', (s * 0.18, -0.05, 0.325), 0.06, (1, 1, 0.5), 1)
            ball('wood', (s * 0.24, 0.13, 0.08), 0.085, (0.8, 1.5, 0.9), 1, (0.3, 0, s * 0.5))
        with place(0.03, 0.46, 0.04, 0.12, 1, 0.35):
            ball('wood', (0, 0, 0), 0.21, (1.08, 0.95, 0.95))
            ball('cream', (0, -0.05, 0.17), 0.095, (1.1, 0.8, 0.8), 1)
            ball('coal', (0, -0.015, 0.245), 0.032, (1.2, 0.8, 0.7), 1)
            for s in (-1, 1):
                ball('wood', (s * 0.17, 0.16, 0), 0.075, (1, 1, 0.6), 1)
                ball('wood_light', (s * 0.17, 0.16, 0.035), 0.045, (1, 1, 0.5), 1)
                tube('coal', [(s * 0.09 + dx, 0.035 - dy, 0.192) for dx, dy in ((-0.045, 0), (-0.02, 0.022), (0.02, 0.022), (0.045, 0))], 0.011, sides=4)

with place(-4.3, 0, 3.0, 0.15):  # dinner, for several days
    crate(0.72, 0.42, 0.62)
    for k, turn in enumerate((0.1, -0.12, 0.3)):
        box('cream' if k % 2 else 'wood_light', (-0.03, 0.48 + k * 0.065, 0), (0.48, 0.06, 0.48), (0, turn, 0))
    with place(-0.03, 0.676, 0, 0.3):
        rod('brick', (0, -0.005, 0), (0, 0.006, 0), 0.15, sides=10)
    rod('brick', (0.28, 0.45, 0.18), (0.28, 0.62, 0.18), 0.05, sides=8)
    rod('steel', (0.28, 0.62, 0.18), (0.28, 0.635, 0.18), 0.042, sides=8)
fan_of_leaves((-4.72, 0, 3.45), 0.55, 9, 0.9)

# --- Cables, like roots, and roots, like cables -------------------------------------------------
def wall_cable(mat, points, r):
    tube(mat, smooth(points, 2), r, sides=4)


for k, mat in enumerate(('rubber', 'cable', 'screen')):  # from the racks, over the shelves, down to the desk
    d = k * 0.08
    wall_cable(mat, [(3.0 - d, 1.9, -3.95), (2.75 - d, 2.35, -3.95), (2.42 - d, 2.15 - d, -3.95), (2.36 - d, 1.4, -3.95), (2.3 - d, 0.85, -3.97), (1.95, 0.35 + d, -3.97)], 0.035)
    wall_cable(mat, [(3.35 + d, 2.3, -3.9), (3.0 + d, 2.9, -3.93), (2.9 + d, 3.6, -3.93), (2.6 + d, 4.2, -3.9), (1.4, 4.1 - d, -3.85), (0.1, 3.75 + d, -3.85),
                     (-1.3, 4.05 - d, -3.85), (-2.3, 3.5 + d, -3.85), (-2.38 - d, 2.4, -3.93), (-2.3 - d * 0.5, 1.2, -3.93), (-2.0 + d, 0.5, -3.93)], 0.032)
    # across the floor to the old monitors and the robot
    wall_cable(mat, [(4.2 - d, 0.03, -2.55), (3.55 - d, 0.01, -2.3 + d), (3.3 + d, 0.0, -1.6), (3.12 + d, 0.0, -0.8 - d), (3.3 + d, 0.0, -0.1), (3.2 + d, 0.0, 0.6), (3.6, 0.01, 1.0 + d)], 0.034)
# Slack lines between the frames and along the right wall.
for a, sag, b, mat in (((-3.3, 4.35, -0.5), (-3.0, 3.75, -1.3), (-2.4, 4.3, -2.0), 'rubber'), ((1.2, 4.35, -0.5), (1.9, 3.85, -1.2), (2.7, 4.3, -2.0), 'cable'),
                       ((4.75, 4.1, -2.0), (4.72, 3.3, -1.25), (4.75, 4.2, -0.5), 'rubber')):
    wall_cable(mat, [a, sag, b], 0.032)
wall_cable('rubber', [(0, 4.3, -0.42), (0.7, 4.2, -0.42), (1.6, 4.28, -0.42), (2.6, 4.2, -0.42), (4.6, 4.3, -0.42)], 0.024)

for route, r in (
        (((-5.0, 4.7, -3.5), (-4.75, 3.9, -3.85), (-4.85, 3.2, -3.85), (-4.72, 2.4, -3.3), (-4.9, 1.6, -3.1), (-4.8, 0.9, -3.0)), 0.13),
        (((-4.8, 3.6, -3.85), (-4.2, 3.35, -3.9), (-3.7, 3.55, -3.88), (-3.1, 3.3, -3.92)), 0.07),
        (((-5.3, 4.1, 1.0), (-4.92, 3.6, 0.7), (-4.9, 2.9, 1.1), (-4.86, 2.1, 0.9), (-4.92, 1.3, 1.25), (-4.85, 0.3, 1.2), (-4.7, -0.1, 1.3)), 0.12),
        (((-4.88, 3.2, 0.95), (-4.84, 2.6, 1.6), (-4.9, 1.9, 1.9), (-5.15, 1.3, 2.4)), 0.065),
        (((5.3, 4.05, 1.2), (4.92, 3.5, 1.0), (4.9, 2.7, 1.5), (4.84, 1.9, 1.3), (4.9, 1.1, 1.7), (4.84, 0.2, 1.5)), 0.13),
        (((4.88, 2.8, 1.45), (4.84, 2.2, 2.1), (4.9, 1.5, 2.3), (5.15, 0.8, 2.7)), 0.07),
        (((5.0, 4.5, -3.6), (4.8, 3.8, -3.8), (4.5, 3.0, -3.88), (4.6, 2.2, -3.8)), 0.1),
        (((-0.9, 4.7, -3.6), (-1.0, 4.1, -3.85), (-0.5, 3.75, -3.9), (-0.35, 3.45, -3.88)), 0.07)):
    tube('bark', smooth(route, 2), r, r * 0.35, 5)
# Roots hanging from the edge of the ceiling, with leaves that found a way in.
for x, y in ((-3.6, 0.55), (-1.1, 0.35), (1.0, 0.45), (3.1, 0.5)):
    tube('bark', [(x, 4.7, -2.25), (x + 0.06, 4.45 - y * 0.4, -2.2), (x - 0.04, 4.45 - y, -2.24)], 0.045, 0.012, 5)
for x, y, z in ((-4.95, 4.0, 1.0), (4.95, 3.95, 1.2), (-4.95, 3.75, 2.6), (4.95, 3.7, 2.9), (-3.2, 4.95, -2.15), (0.9, 4.95, -2.15), (2.9, 4.95, -2.15)):
    for k in range(8):
        a = k * 2.39996
        inward = Vector((-math.copysign(0.7, x) if abs(x) > 4 else 0, 0, 0.0 if abs(x) > 4 else 0.7))
        leaf(('leaf', 'leaf_light', 'leaf_dark')[k % 3], (x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.18, 0.1), z + rng.uniform(-0.3, 0.3) * (abs(x) > 4)),
             inward + Vector((math.cos(a) * 0.6, math.sin(a) * 0.6 - 0.2, math.sin(a * 1.7) * 0.5)), (0, 1, 0), rng.uniform(0.26, 0.4), 0.2)

# --- Mushrooms --------------------------------------------------------------------------------
for x, z, h in ((4.72, -0.15, 0.5), (4.45, 1.42, 0.3), (4.72, 2.5, 0.42), (4.15, 2.45, 0.2), (4.05, 2.58, 0.13),
                (-4.75, 1.25, 0.34), (-4.72, 2.45, 0.44), (-4.5, 2.58, 0.24), (-4.78, 1.0, 0.2)):
    mushroom((x, 0, z), h, (rng.uniform(-0.03, 0.03), rng.uniform(-0.02, 0.04)))
# Shelf mushrooms on the walls.
for s, y, z, r in ((1, 2.3, 0.35, 0.3), (1, 1.98, 0.62, 0.2), (1, 2.62, 0.72, 0.18), (-1, 2.2, 2.35, 0.24), (-1, 1.92, 2.6, 0.17), (1, 2.0, 3.0, 0.22)):
    for mat, layers in (('glow', ((0, 0.8), (0.05, 1), (0.14, 0.55))), ('cream', ((-0.08, 0.3), (0.01, 0.72)))):
        hull(mat, [(s * (5.4 if i in (-1, 7) else 5.03 - math.cos(a) * r * k), y + h, z + math.sin(a) * r * k)
                   for i in range(-1, 8) for a in (math.pi * min(max(i, 0), 6) / 6 - math.pi / 2,) for h, k in layers])
with place(4.6, 0, 0.18):
    with moving('Beat_Shroom'):
        mushroom((0, 0, 0), 0.74, (-0.05, 0.03))


# --- Checks ------------------------------------------------------------------------------------
def poses(node):
    """How far the game moves each part (src/cave-room.ts)."""
    if node.startswith('Spin_'):
        return [Matrix.Rotation(math.tau * k / 30, 4, 'Z') for k in range(30)]
    if node.startswith('Beat_'):
        return [Matrix.Scale(k, 4) for k in (0.94, 1.06)]
    return [Matrix.Translation((0, k, 0)) for k in (-0.03, 0.03)]


def world_faces(pick=lambda root: True):
    """Every polygon in the room's coordinates, the moving ones in all their poses."""
    for (root, mat), bm in parts.items():
        if pick(root):
            for pose in poses(root) if root in movers else (Matrix.Identity(4),):
                matrix = Matrix.Translation(movers[root][1]) @ pose if root in movers else pose
                for f in bm.faces:
                    yield root, mat, [matrix @ v.co for v in f.verts]


def tree(pick=lambda root: True):
    verts, polygons = [], []
    for _, _, points in world_faces(pick):
        polygons.append(list(range(len(verts), len(verts) + len(points))))
        verts += points
    return BVHTree.FromPolygons(verts, polygons)


assert {mat for _, mat in parts} <= set(COLORS)
everything = [(root, mat, p) for root, mat, points in world_faces() for p in points]
for root, mat, p in everything:
    assert not (abs(p.x) < 3 and -2.2 < p.z < 4 and 0.055 < p.y < 2.6), ('in the way', root, mat, p[:])
    assert not (p.z > 4.01 and abs(p.x) < 5.1 and p.y > 0.12), ('over the front edge', root, mat, p[:])
    if 0.06 < p.y < 1.8 and abs(p.x) < 4.6 and -3.65 < p.z < 3.9:
        assert any(x0 - 0.01 <= p.x <= x1 + 0.01 and z0 - 0.01 <= p.z <= z1 + 0.01 for x0, x1, z0, z1 in COLLIDERS.values()), ('no collider', root, mat, p[:])
# The screens are free from every place the game puts the camera (45 degrees of field, as in main.ts).
scene = tree()
for aspect in (390 / 844, 1, 1.6, 2.2):
    slope = math.tan(math.radians(45) / 2)
    distance = max(5.3 / (slope * aspect), 3 / slope) + 4
    for yaw in (-0.35, 0, 0.35):
        eye = Vector((math.sin(yaw) * distance, 1.6 + distance * 0.34, math.cos(yaw) * distance))
        for x, y, z in SCREENS:
            for i in range(13):
                for j in range(9):
                    # a hair inside the frame, whose lip stands 1.5 cm proud
                    target = Vector((x + (i / 12 - 0.5) * (SCREEN_W - 0.03), y + (j / 8 - 0.5) * (SCREEN_H - 0.03), z + 0.001))
                    away = target - eye
                    hit = scene.ray_cast(eye, away.normalized(), away.length - 0.001)
                    assert hit[0] is None, ('screen covered', aspect, yaw, target[:], hit[0][:])
still = tree(lambda root: root == ROOM)
for (root, mat), bm in parts.items():
    if root == 'Spin_Fan':
        for pose in poses(root):
            for v in bm.verts:
                hit = still.find_nearest(movers[root][1] + pose @ v.co)
                assert hit[3] > 0.008, ('the fan touches its box', v.co[:], hit)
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
            parent, pivot = movers[name]
            nodes[name].parent = node(parent)
            nodes[name].location = TURN @ pivot
    return nodes[name]


for (root, mat), bm in parts.items():
    bmesh.ops.transform(bm, matrix=TURN, verts=bm.verts)
    triangles[root, mat] = sum(len(f.verts) - 2 for f in bm.faces)
    mesh = bpy.data.meshes.new(mat)
    bm.to_mesh(mesh)
    mesh.materials.append(material(mat))
    obj = bpy.data.objects.new(f'Mesh_{root}_{mat}', mesh)  # the prefix keeps the game from taking a mesh for a moving node
    obj.parent = node(root)
    bpy.context.collection.objects.link(obj)

print(sum(triangles.values()), 'triangles', sorted(((n, *k) for k, n in triangles.items()), reverse=True)[:8])
for name, rect in COLLIDERS.items():
    print('collider', name, rect)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_texcoords=False)
