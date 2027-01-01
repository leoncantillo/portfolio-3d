# blender -b --factory-startup --python-exit-code 1 --python tools/build_cave.py -- out.glb
# The cave: a mound of angular rocks with a walkable developer den inside. Same conventions
# as build_plaza.py: one object per material under a named root, materials carry only a name.
#
# Everything here is authored in game coordinates (x right, y up, z towards the visitor),
# origin on the ground at the centre of the mouth, and turned to Blender axes on export.
# The game's collision boxes depend on these numbers; the checks at the end guard them.
#   Cave       static geometry below CUT
#   CaveRoof   everything above CUT plus the hanging lamp; hidden while León is inside
#   CaveFan    the rotor, around its own hub, axle along z
#   CaveRobot  the robot, around its own origin on the ground
import math
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

out = sys.argv[sys.argv.index('--') + 1]
rng = random.Random(23)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}

CUT = 3.2
C, R, FAN, ROBOT = 'Cave', 'CaveRoof', 'CaveFan', 'CaveRobot'
FAN_AT = Vector((3.5, 2.2, 0.56))
ROBOT_AT = Vector((2.9, 0, 1.3))
ORIGINS = {C: Vector(), R: Vector(), FAN: FAN_AT, ROBOT: ROBOT_AT}

# Preview colours, close to the game's; distinct, or the optimiser would merge materials.
COLORS = {
    'bark': 0x6e4a32, 'wood': 0xa77b52, 'wood_light': 0xc59a68, 'stone': 0xa9b2a3, 'stone_dark': 0x7f897d,
    'metal': 0x6d7675, 'steel': 0xb4bcbc, 'roof': 0x9a4f35, 'roof_dark': 0x7d3d2c, 'cream': 0xe8dcc0,
    'moss': 0x78945b, 'leaf': 0x4f7544, 'leaf_dark': 0x344f38, 'leaf_light': 0x8aa857, 'rubber': 0x2b2f33,
    'flower': 0xf2b65a, 'screen': 0x223250, 'brass': 0xd9a441, 'shroom': 0xe7b0cf, 'cable': 0x2f4a44,
    'glow': 0x9af0e2, 'warm': 0xffc877, 'brick': 0xb5452f, 'coal': 0x2f3033, 'chalk': 0xe6e2d8,
    'soil': 0x9b7a55, 'rockwall': 0x77716a,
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


def span(root, mat, lo, hi, bevel=0.0):
    """A box given by two opposite corners."""
    lo, hi = Vector(lo), Vector(hi)
    box(root, mat, (lo + hi) / 2, hi - lo, bevel=bevel)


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


def hoop(root, mat, at, radius, thickness, segments=16, frame=None):
    """A ring facing z."""
    points = [Vector(at) + Vector((math.cos(a), math.sin(a), 0)) * radius
              for a in (math.tau * i / segments for i in range(segments))]
    tube(root, mat, [frame @ p for p in points] if frame else points, thickness, 4, closed=True)


def hull(root, mat, points):
    tmp = bmesh.new()
    for p in points:
        tmp.verts.new(p)
    result = bmesh.ops.convex_hull(tmp, input=tmp.verts[:])
    spare = {g for g in result['geom_interior'] + result['geom_unused'] if isinstance(g, bmesh.types.BMVert)}
    bmesh.ops.delete(tmp, geom=list(spare), context='VERTS')
    edges = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in tmp.edges]
    if root:
        merge(root, mat, tmp)
    else:
        tmp.free()
    return edges


def rock(mat, at, size, x=(-99, 99), z=(-7, 99), top=99, bottom=-0.1, points=20, root=None):
    """An angular boulder, clamped so it stays out of the room, and shared between the cave
    and its roof when it crosses the cut. Both halves are closed."""
    cloud = []
    turn = rng.uniform(0, math.tau)
    for i in range(points):
        h = 1 - 2 * (i + 0.5) / points
        r = math.sqrt(1 - h * h)
        d = Vector((math.cos(i * 2.39996 + turn) * r, h, math.sin(i * 2.39996 + turn) * r))
        d /= (abs(d.x) ** 3.5 + abs(d.y) ** 3.5 + abs(d.z) ** 3.5) ** (1 / 3.5)  # blocky, not round
        d *= rng.uniform(0.82, 1.06)
        cloud.append(Vector((min(max(at[0] + d.x * size[0], x[0]), x[1]),
                             min(max(at[1] + d.y * size[1], bottom), top),
                             min(max(at[2] + d.z * size[2], z[0]), z[1]))))
    edges = hull(None, mat, cloud)
    cut = [a.lerp(b, (CUT - a.y) / (b.y - a.y)) for a, b in edges if (a.y - CUT) * (b.y - CUT) < 0]
    ends = [p for e in edges for p in e]
    below, above = [p for p in ends if p.y <= CUT], [p for p in ends if p.y >= CUT]
    # Each material is capped at its own height, so the tops do not flicker when the roof hides.
    drop = {'stone': 0, 'stone_dark': 0.003, 'rockwall': 0.006}[mat]
    if len(below) > 3:
        hull(root or C, mat, below + [p - Vector((0, drop, 0)) for p in cut])
    if len(above) > 3:
        hull(root or R, mat, above + cut)


def relief(root, mat, origin, u, v, normal, steps, depth, rough, edge=0.0):
    """A closed slab whose face is a faceted surface that only dips behind its plane."""
    origin, u, v, normal = Vector(origin), Vector(u), Vector(v), Vector(normal)
    nu, nv = steps
    tmp = bmesh.new()
    grid = []
    for j in range(nv + 1):
        row = []
        for i in range(nu + 1):
            rim = i in (0, nu) or j in (0, nv)
            s = i / nu + (0 if rim else rng.uniform(-0.3, 0.3) / nu)
            t = j / nv + (0 if rim else rng.uniform(-0.3, 0.3) / nv)
            row.append(tmp.verts.new(origin + u * s + v * t - normal * (rng.uniform(0, rough) + edge * rim)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            for face in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
                tmp.faces.new(face)
    around = (grid[0] + [row[-1] for row in grid[1:]] + grid[-1][-2::-1] + [row[0] for row in grid[-2:0:-1]])
    back = [tmp.verts.new(p.co - normal * ((p.co - origin).dot(normal) + depth)) for p in around]
    for i in range(len(around)):
        k = (i + 1) % len(around)
        tmp.faces.new((around[i], around[k], back[k], back[i]))
    tmp.faces.new(back)
    merge(root, mat, tmp)


def slab(root, mat, x, z, radius, top, thick=0.08, sides=7):
    """A flat irregular paving stone."""
    points = []
    for i in range(sides):
        a = math.tau * i / sides + rng.uniform(-0.25, 0.25)
        r = radius * rng.uniform(0.8, 1.1)
        p = Vector((x + math.cos(a) * r * 1.25, 0, z + math.sin(a) * r * 0.8))
        points += [p + Vector((0, top - thick, 0)),
                   Vector((x, top, z)).lerp(p + Vector((0, top, 0)), 0.9)]
    hull(root, mat, points)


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


def sprig(root, at, normal, size, count=7, lift=0.55):
    """Leaves opening around a point, facing away from the surface."""
    normal = Vector(normal).normalized()
    side = normal.orthogonal().normalized()
    other = normal.cross(side)
    turn = rng.uniform(0, math.tau)
    for i in range(count):
        a = turn + i * 2.39996
        direction = side * math.cos(a) + other * math.sin(a) + normal * lift * rng.uniform(0.4, 1.5)
        mat = rng.choice(('leaf', 'leaf_light', 'leaf_light', 'leaf', 'leaf_dark'))
        leaf(root, mat, at, direction, normal, size * rng.uniform(0.75, 1.15), size * 0.72)


# --- The mound ---------------------------------------------------------------------------
# Plain cores behind the boulders, so no gap between them shows the sky.
for s in (-1, 1):
    a, b = sorted((s * 3.3, s * 4.6))
    span(C, 'stone_dark', (a, 0, -4.9), (b, CUT - 0.009, -0.3))
    a, b = sorted((s * 2.08, s * 5.0))
    span(C, 'stone_dark', (a, 0, -0.58), (b, CUT - 0.009, 0.2))
    a, b = sorted((s * 3.0, s * 4.4))
    span(R, 'stone_dark', (a, CUT, -4.6), (b, 4.1, 0.1))
span(C, 'stone_dark', (-3.4, 0, -5.6), (3.4, CUT - 0.009, -4.8))
span(R, 'stone_dark', (-3.1, 3.55, -5.3), (3.1, 5.3, 0.1))
span(R, 'stone_dark', (-3.1, CUT, -5.3), (3.1, 3.6, -4.55))
span(R, 'stone_dark', (-2.9, 5.2, -3.4), (2.9, 5.95, -0.1))

# Room lining: faceted, and only ever dipping away from the room.
relief(C, 'rockwall', (-3, 0, 0), (0, 0, -4.5), (0, CUT - 0.006, 0), (1, 0, 0), (7, 5), 0.4, 0.22)
relief(C, 'rockwall', (3, 0, 0), (0, 0, -4.5), (0, CUT - 0.006, 0), (-1, 0, 0), (7, 5), 0.4, 0.22)
relief(C, 'rockwall', (-3.38, 0, -4.5), (6.76, 0, 0), (0, CUT - 0.006, 0), (0, 0, 1), (9, 5), 0.4, 0.22)
relief(R, 'rockwall', (-3.1, CUT, -4.6), (6.2, 0, 0), (0, 0, 4.75), (0, -1, 0), (8, 6), 0.4, 0.25)

# Front, either side of the mouth. Left stays behind the notice, right behind the fan.
LEFT, RIGHT, FRONT = (-5.7, -2.34), (2.34, 5.7), (-0.58, 0.42)
rock('stone', (-3.1, 0.75, 0), (0.95, 0.95, 0.5), LEFT, FRONT)
rock('rockwall', (-3.0, 2.3, 0), (0.85, 0.95, 0.5), LEFT, (-0.58, 0.4))
rock('stone', (-4.4, 1.9, 0), (0.95, 1.05, 0.5), LEFT, FRONT)
rock('stone', (-5.0, 0.7, -0.1), (0.75, 0.95, 0.75), LEFT, (-0.58, 0.55))
rock('stone', (-4.2, 3.2, -0.2), (1.1, 0.75, 0.8), LEFT, (-0.58, 0.5))
rock('stone_dark', (3.0, 0.8, 0), (0.85, 0.95, 0.5), RIGHT, FRONT)
rock('stone', (3.3, 2.3, 0), (1.15, 1.0, 0.5), RIGHT, (-0.58, 0.36))
rock('stone', (4.5, 0.9, 0), (1.05, 1.05, 0.65), RIGHT, (-0.58, 0.55))
rock('rockwall', (4.8, 2.3, -0.1), (0.85, 0.95, 0.7), RIGHT, (-0.58, 0.5))
rock('stone', (4.3, 3.35, -0.2), (1.1, 0.75, 0.8), RIGHT, (-0.58, 0.5))
# Sides and back.
for s in (-1, 1):
    wall = (-5.9, -3.35) if s < 0 else (3.35, 5.9)
    rock('stone', (s * 4.75, 1.1, -1.7), (1.1, 1.4, 1.2), wall)
    rock('stone_dark', (s * 4.6, 2.8, -1.5), (1.0, 1.1, 1.2), wall)
    rock('stone_dark', (s * 4.8, 1.0, -3.7), (1.05, 1.3, 1.2), wall)
    rock('stone', (s * 4.5, 2.8, -3.6), (1.05, 1.2, 1.3), wall)
    rock('rockwall', (s * 4.1, 3.5, -4.9), (1.1, 1.1, 1.1), wall, z=(-7, -0.6))
    rock('stone', (s * 4.2, 1.2, -5.5), (1.2, 1.5, 1.1), z=(-7, -4.85))
    rock('stone', (s * 1.5, 1.1, -5.9), (1.6, 1.4, 0.9), z=(-7, -4.95))
    rock('stone_dark', (s * 2.3, 3.0, -5.7), (1.7, 1.2, 0.9), z=(-7, -4.95))
rock('stone', (0, 3.0, -5.8), (1.3, 1.1, 0.8), z=(-7, -4.95))

# The face above the mouth: broad boulders cut to almost the same plane, so the letters read
# but the wall is still rock. The plate behind them fills the joints.
HIGH = {'bottom': CUT, 'root': R}
plate = [(-3.3, 3.9), (-2.7, 3.3), (2.7, 3.3), (3.4, 3.9), (3.35, 5.5), (2.9, 6.1), (-2.6, 6.1), (-3.2, 5.5)]
hull(R, 'rockwall', [(x, y, 0.36) for x, y in plate] + [(x * 1.05, y, -0.3) for x, y in plate])
for x, y, sx, sy, face in ((-2.3, 4.0, 1.5, 0.85, 0.44), (0.3, 4.1, 1.75, 0.95, 0.47), (2.5, 4.1, 1.35, 0.95, 0.43),
                           (-2.2, 5.3, 1.5, 0.95, 0.46), (0.2, 5.45, 1.5, 0.9, 0.43), (2.3, 5.4, 1.45, 0.95, 0.47)):
    rock('rockwall', (x, y, 0.0), (sx, sy, 0.75), z=(-0.4, face), points=26, **HIGH)
rock('stone', (-4.15, 4.5, -0.35), (1.1, 1.0, 1.15), (-5.5, -3.05), **HIGH)
rock('stone', (4.2, 4.5, -0.35), (1.1, 1.0, 1.15), (3.1, 5.5), **HIGH)
rock('stone', (-3.15, 3.55, -0.1), (0.75, 0.42, 0.72), z=(-0.5, 0.6), **HIGH)
rock('stone', (3.2, 3.55, -0.1), (0.75, 0.42, 0.72), z=(-0.5, 0.6), **HIGH)
rock('rockwall', (-3.75, 5.6, -0.6), (0.95, 0.75, 1.1), (-5, -3.0), **HIGH)
rock('stone_dark', (3.85, 5.5, -0.75), (0.95, 0.75, 1.2), (3.05, 5), **HIGH)
# The crown overhangs the lettering a little.
CROWN = {'bottom': 5.98, 'root': R}
rock('stone', (-2.3, 6.25, -0.45), (1.15, 0.62, 1.15), **CROWN)
rock('stone', (-0.7, 6.55, -1.3), (1.4, 0.85, 1.3), **CROWN)
rock('rockwall', (0.35, 6.2, -0.3), (0.72, 0.5, 0.9), **CROWN)
rock('stone', (1.9, 6.35, -0.7), (1.25, 0.72, 1.25), **CROWN)
for x, y, z, sx, sy, sz, mat in (
        (-4.0, 4.3, -2.9, 1.3, 1.2, 1.5, 'stone'), (4.0, 4.3, -2.9, 1.3, 1.2, 1.5, 'stone_dark'),
        (-2.5, 4.9, -4.3, 1.6, 1.3, 1.5, 'stone_dark'), (2.5, 4.9, -4.3, 1.6, 1.3, 1.5, 'stone'),
        (0, 5.2, -4.4, 1.5, 1.3, 1.4, 'stone'), (-2.2, 5.8, -3.0, 1.4, 0.8, 1.2, 'stone'),
        (1.6, 5.9, -3.0, 1.6, 0.8, 1.2, 'stone_dark')):
    rock(mat, (x, y, z), (sx, sy, sz), **HIGH)
# Loose rocks at the foot of the mound.
for x, z, r in ((-5.2, 1.0, 0.42), (-4.75, 1.45, 0.22), (-2.95, 0.85, 0.2), (5.2, 0.95, 0.45), (5.0, 2.1, 0.26)):
    rock('stone', (x, r * 0.35, z), (r * 1.15, r * 0.9, r), points=14)


def surface_tree(roots, mats=('stone', 'stone_dark', 'rockwall')):
    verts, faces = [], []
    for (root, mat), bm in parts.items():
        if root in roots and mat in mats:
            bm.verts.index_update()
            base = len(verts)
            verts += [v.co.copy() + ORIGINS[root] for v in bm.verts]
            faces += [[base + v.index for v in f.verts] for f in bm.faces]
    return BVHTree.FromPolygons(verts, faces)


rocks = surface_tree((C, R))


def front(x, y):
    """Point and normal of the rock face seen from the front."""
    hit, normal, _, _ = rocks.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1)))
    return hit, normal


def summit(x, z):
    return rocks.ray_cast(Vector((x, 12, z)), Vector((0, -1, 0)))[0]


# --- Lettering ---------------------------------------------------------------------------
# Every letter is one unit tall and made of separate stones: outlines given directly, or
# strokes along a line, mitred where they meet.
STROKE = 0.115
STEM = [[(0, 0), (0.23, 0), (0.23, 0.48), (0, 0.48)], [(0, 0.48), (0.23, 0.48), (0.23, 1), (0, 1)]]
LEG_A = [(0, 0), (0.23, 0), (0.42, 0.6), (0.42, 1), (0.31, 1)]
W_OUT = [(0, 1), (0.2, 0), (0.42, 0), (0.23, 1)]
W_IN = [(0.42, 0), (0.55, 0.42), (0.55, 0.8), (0.46, 0.8), (0.33, 0.47)]


def mirror(outline, middle):
    return [(2 * middle - x, y) for x, y in reversed(outline)]


# width, outlines, lines, whether the line closes
LETTERS = {
    'S': (0.74, [], [([(0.69, 0.8), (0.5, 0.885), (0.25, 0.87), (0.12, 0.7), (0.25, 0.55), (0.5, 0.46),
                       (0.62, 0.3), (0.49, 0.13), (0.24, 0.115), (0.04, 0.2)], False)]),
    'O': (0.78, [], [([(0.27, 0.885), (0.51, 0.885), (0.665, 0.7), (0.665, 0.3), (0.51, 0.115), (0.27, 0.115),
                       (0.115, 0.3), (0.115, 0.7)], True)]),
    'F': (0.64, STEM, [([(0.23, 0.885), (0.64, 0.885)], False), ([(0.23, 0.5), (0.56, 0.5)], False)]),
    'T': (0.72, [], [([(0, 0.885), (0.38, 0.885), (0.72, 0.885)], False), ([(0.36, 0.77), (0.36, 0.4), (0.36, 0)], False)]),
    'W': (1.1, [W_OUT, W_IN, mirror(W_IN, 0.55), mirror(W_OUT, 0.55)], []),
    'A': (0.84, [LEG_A, mirror(LEG_A, 0.42), [(0.293, 0.2), (0.547, 0.2), (0.49, 0.38), (0.35, 0.38)]], []),
    'R': (0.74, STEM + [[(0.26, 0.36), (0.5, 0.36), (0.75, 0), (0.48, 0)]],
          [([(0.23, 0.885), (0.49, 0.885), (0.63, 0.77), (0.63, 0.6), (0.49, 0.475), (0.23, 0.475)], False)]),
    'E': (0.66, STEM, [([(0.23, y), (x, y)], False) for x, y in ((0.66, 0.885), (0.58, 0.5), (0.66, 0.115))]),
    'B': (0.78, STEM, [([(0.23, 0.885), (0.47, 0.885), (0.6, 0.79), (0.6, 0.63), (0.49, 0.51), (0.23, 0.51)], False),
                       ([(0.55, 0.47), (0.665, 0.34), (0.665, 0.23), (0.53, 0.115), (0.23, 0.115)], False)]),
}


def strokes(line, closed):
    """Mitred outlines, one per segment of the line."""
    line = [Vector(p) for p in line]
    n = len(line)
    rims = []
    for i, p in enumerate(line):
        into = (p - line[i - 1]).normalized() if i or closed else None
        outof = (line[(i + 1) % n] - p).normalized() if i < n - 1 or closed else None
        into, outof = into or outof, outof or into
        normal = Vector((-into.y - outof.y, into.x + outof.x)).normalized()
        reach = STROKE / normal.dot(Vector((-into.y, into.x)))
        rims.append((p + normal * reach, p - normal * reach))
    for i in range(n if closed else n - 1):
        a, b = rims[i], rims[(i + 1) % n]
        yield [a[1], b[1], b[0], a[0]]


def halves(outline):
    """Splits a long convex outline across, as if the letter were built from two stones."""
    points = [Vector(p) for p in outline]
    low, high = min(p.y for p in points), max(p.y for p in points)
    if high - low < 0.7:
        return [points]
    at, slope = low + (high - low) * rng.uniform(0.42, 0.58), rng.uniform(-0.3, 0.3)
    middle = sum((p.x for p in points)) / len(points)
    offset = [p.y - at - (p.x - middle) * slope for p in points]
    lower, upper = [], []
    for i, p in enumerate(points):
        k = (i + 1) % len(points)
        (lower if offset[i] < 0 else upper).append(p)
        if offset[i] * offset[k] < 0:
            q = p.lerp(points[k], offset[i] / (offset[i] - offset[k]))
            lower.append(q)
            upper.append(q)
    return [lower, upper]


def carved(mat, outline, x, y, scale, proud=0.2):
    """One stone: sunk into the wall, chipped along the rim and rough on its face."""
    outline = [Vector((x + p[0] * scale, y + p[1] * scale)) for p in outline]
    middle = sum(outline, Vector((0, 0))) / len(outline)
    dense = []  # a point halfway along every side gives the rim more chips
    for p, q in zip(outline, outline[1:] + outline[:1]):
        dense += [p, p.lerp(q, rng.uniform(0.4, 0.6))] if (q - p).length > 0.3 else [p]

    def inset(p, by):
        away = p - middle
        return p - away.normalized() * min(by, away.length * 0.5)

    tmp = bmesh.new()
    rings = []
    for by, depth in ((0.012, 0.25), (0.012, 0.42 + proud * 0.6), (0.045, 0.42 + proud)):
        rings.append([])
        for p in dense:
            q = inset(p, by + rng.uniform(0, 0.014))
            rings[-1].append(tmp.verts.new((q.x, q.y, depth + (rng.uniform(-0.014, 0.01) if depth > 0.3 else 0))))
    n = len(dense)
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            tmp.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    tmp.faces.new(rings[0])
    top = tmp.verts.new((middle.x, middle.y, 0.42 + proud + rng.uniform(0.0, 0.02)))
    for i in range(n):
        tmp.faces.new((rings[-1][i], rings[-1][(i + 1) % n], top))
    merge(R, mat, tmp)


def word(text, mat, x, y, scale, gap=0.08, heart=False):
    """Writes the word from x to the right and returns where it ends."""
    for letter in text:
        width, outlines, lines = LETTERS[letter]
        if letter == 'A' and heart:
            outlines = outlines[:2]
            carved('brick', [(0.275, 0), (0.565, 0), (0.42, 0.42)], x, y, scale, proud=0.2)
        for outline in outlines:
            for piece in halves(outline):
                carved(mat, piece, x, y, scale)
        for line, closed in lines:
            for piece in strokes(line, closed):
                carved(mat, piece, x, y, scale)
        x += (width + gap) * scale
    return x - gap * scale


end = word('SOFT', 'coal', -2.92, 5.17, 0.78)
word('WARE', 'brick', end + 0.12, 4.94, 1.0)
word('BEARS', 'chalk', -2.33, 3.72, 1.1, gap=0.1, heart=True)
x = -2.85
for length in (0.16, 0.12, 0.36, 0.26, 0.5, 0.14, 0.3, 0.16):  # red dashes under SOFT
    y = 4.98 + (x + 3) * 0.035
    carved('brick', [(0, 0), (length, 0.02), (length - 0.03, 0.1), (0.04, 0.085)], x, y, 1, proud=0.12)
    x += length + 0.045

# --- Mouth: miner's frame and open door ----------------------------------------------------
for s in (-1, 1):
    box(C, 'wood', (s * 2.17, 1.58, 0.38), (0.28, 3.2, 0.34), bevel=0.03)
    box(C, 'bark', (s * 2.17, 0.1, 0.38), (0.29, 0.24, 0.4), bevel=0.03)
    for y in (0.55, 2.75):
        box(C, 'metal', (s * 2.17, y, 0.38), (0.295, 0.09, 0.37))
    # Braces lean outwards: the opening has to stay free.
    a, b = Vector((s * 2.3, 2.35, 0.46)), Vector((s * 2.82, 3.08, 0.46))
    box(C, 'bark', (a + b) / 2, ((b - a).length, 0.17, 0.16), rot=(0, 0, math.atan2(b.y - a.y, b.x - a.x)), bevel=0.02)
box(R, 'wood', (0, 3.37, 0.42), (6.1, 0.32, 0.42), bevel=0.035)
for x in (-2.17, 2.17):
    box(R, 'metal', (x, 3.37, 0.42), (0.1, 0.33, 0.45))
for x in (-1.3, 0, 1.3):
    box(R, 'bark', (x, 3.36, 0.1), (0.2, 0.22, 0.7), bevel=0.02)
for z in (-1.3, -3.2):
    box(R, 'bark', (0, 3.34, z), (6.0, 0.24, 0.24), bevel=0.02)

# Hinged on the left post and swung out; local x runs along the door, -z faces the path.
door = Matrix.Translation((-1.99, 0, 0.62)) @ Matrix.Rotation(math.radians(240), 4, 'Y')
for i in range(5):
    height = (2.86, 2.9, 2.9, 2.82, 2.66)[i]
    box(C, 'wood' if i % 2 else 'wood_light', (0.11 + i * 0.208, 0.08 + height / 2, 0), (0.198, height, 0.07), bevel=0.012, frame=door)
for y in (0.55, 2.35):
    box(C, 'rubber', (0.5, y, -0.04), (0.94, 0.15, 0.03), frame=door)
    box(C, 'wood', (0.53, y, 0.045), (0.96, 0.15, 0.04), frame=door)
    for x in (0.12, 0.5, 0.86):
        box(C, 'steel', (x, y, -0.058), (0.05, 0.05, 0.02), rot=(0, 0, 0.78), frame=door)
box(C, 'rubber', (0.88, 1.52, -0.045), (0.1, 0.16, 0.03), frame=door)
hoop(C, 'rubber', (0.88, 1.4, -0.065), 0.1, 0.018, 10, frame=door)

# --- Inside -------------------------------------------------------------------------------
span(C, 'soil', (-3.05, -0.1, -4.55), (3.05, 0.02, 0.55))
for x, z, r in ((-0.9, -0.5, 0.5), (0.5, -0.3, 0.48), (-0.2, -1.35, 0.6), (1.25, -1.15, 0.45), (-1.7, -1.5, 0.45),
                (0.8, -2.2, 0.52), (-0.9, -2.35, 0.5), (-2.3, -2.5, 0.36), (1.5, -3.1, 0.4), (0.2, -3.05, 0.42), (-1.6, -3.2, 0.42)):
    slab(C, rng.choice(('stone_dark', 'rockwall')), x, z, r, 0.035)

slab(C, 'soil', 0, 0.75, 1.75, 0.014, sides=11)

# Desk.
span(C, 'wood_light', (-1.8, 0.82, -4.5), (1.8, 0.9, -3.7), bevel=0.015)
for x in (-1.68, 1.68):
    for z in (-4.38, -3.82):
        box(C, 'bark', (x, 0.42, z), (0.13, 0.82, 0.13))
for x in (-1.2, 1.2):
    span(C, 'wood', (x - 0.28, 0.06, -4.4), (x + 0.28, 0.82, -3.8))
    for y in (0.25, 0.48, 0.7):
        box(C, 'wood_light', (x, y, -3.79), (0.48, 0.19, 0.03))
        box(C, 'metal', (x, y, -3.765), (0.14, 0.03, 0.03))
for x in (-1.2, 0, 1.2):
    box(C, 'rubber', (x, 1.45, -4.165), (1.02, 0.67, 0.1), bevel=0.015)
    box(C, 'screen', (x, 1.45, -4.125), (0.95, 0.6, 0.05))
    box(C, 'rubber', (x, 1.03, -4.22), (0.08, 0.3, 0.06))
    box(C, 'rubber', (x, 0.91, -4.2), (0.34, 0.03, 0.2))
box(C, 'rubber', (0, 0.915, -3.88), (0.56, 0.03, 0.2))
for row in range(3):
    box(C, 'cream', (0, 0.935, -3.94 + row * 0.06), (0.5, 0.015, 0.04))
box(C, 'cream', (0.42, 0.915, -3.87), (0.07, 0.035, 0.1))
rod(C, 'brick', (-0.52, 0.9, -3.86), (-0.52, 1.02, -3.86), 0.05)
for i in range(3):
    box(C, ('roof', 'cream', 'moss')[i], (0.95, 0.92 + i * 0.04, -3.88), (0.28, 0.038, 0.2), rot=(0, 0.15 * i, 0))
for x in (-1.64, 1.64):  # pot plants, lower than the screens
    rod(C, 'roof', (x, 0.9, -3.84), (x, 1.01, -3.84), 0.06, 0.085)
    sprig(C, (x, 1.0, -3.84), (0, 1, 0), 0.12, 7, 1.0)

# Chair, tucked in, with its back just under the screens.
for i in range(5):
    a = math.tau * i / 5 + 0.3
    end = Vector((math.cos(a) * 0.24, 0.07, -3.68 + math.sin(a) * 0.24))
    rod(C, 'metal', (0, 0.12, -3.68), end, 0.025, sides=5)
    rod(C, 'rubber', end - Vector((0.02, 0.02, 0)), end + Vector((0.02, -0.02, 0)), 0.035, sides=6)
rod(C, 'metal', (0, 0.1, -3.68), (0, 0.46, -3.68), 0.035, sides=6)
box(C, 'rubber', (0, 0.5, -3.7), (0.5, 0.09, 0.46), bevel=0.03)
box(C, 'metal', (0, 0.6, -3.47), (0.08, 0.28, 0.04))
box(C, 'rubber', (0, 0.86, -3.46), (0.48, 0.5, 0.08), rot=(0.06, 0, 0), bevel=0.03)
for s in (-1, 1):
    box(C, 'metal', (s * 0.27, 0.6, -3.66), (0.04, 0.2, 0.04))
    box(C, 'rubber', (s * 0.27, 0.72, -3.66), (0.07, 0.04, 0.28))


def shelf(frame, length, contents):
    """A plank with brackets and things on it; local x along the wall, z out of it."""
    box(C, 'wood', (0, -0.025, 0.14), (length, 0.05, 0.28), frame=frame)
    for s in (-1, 1):
        box(C, 'bark', (s * length * 0.38, -0.12, 0.08), (0.06, 0.16, 0.14), frame=frame)
    x = -length / 2 + 0.08
    while x < length / 2 - 0.3:
        if rng.random() < contents:
            for _ in range(rng.randint(3, 5)):
                w, h = rng.uniform(0.045, 0.07), rng.uniform(0.2, 0.3)
                if x + w > length / 2 - 0.05:
                    break
                box(C, rng.choice(('roof', 'moss', 'cream', 'screen', 'brass', 'roof_dark')), (x + w / 2, h / 2, 0.13), (w, h, 0.18), frame=frame)
                x += w + 0.006
        else:
            w, h = rng.uniform(0.2, 0.28), rng.uniform(0.14, 0.22)
            box(C, rng.choice(('wood_light', 'metal', 'cream')), (x + w / 2, h / 2, 0.14), (w, h, 0.2), frame=frame)
            box(C, 'bark', (x + w / 2, h / 2, 0.245), (w * 0.4, 0.04, 0.02), frame=frame)
            x += w
        x += rng.uniform(0.06, 0.14)


for x, y, length in ((-1.75, 2.05, 1.7), (0.15, 2.05, 1.7), (-1.4, 2.6, 2.2), (1.15, 2.6, 1.9), (2.1, 2.05, 1.5)):
    shelf(Matrix.Translation((x, y, -4.5)), length, 0.6)
for y, z, length in ((1.45, -2.6, 2.4), (2.05, -2.4, 2.8), (2.65, -2.7, 2.0)):
    shelf(Matrix.Translation((-3, y, z)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'), length, 0.55)

# Server racks along the right wall: lights towards the room and towards the mouth.
for z0, z1, top in ((-3.2, -2.24, 1.8), (-2.18, -1.22, 2.15)):
    span(C, 'rubber', (2.26, 0.02, z0), (3.0, top, z1), bevel=0.02)
    span(C, 'metal', (2.23, 0.08, z0 + 0.03), (2.27, top - 0.06, z1 - 0.03))
    box(C, 'glow', (2.222, top - 0.16, (z0 + z1) / 2), (0.016, 0.05, 0.6))
    y = 0.16
    while y < top - 0.4:
        box(C, 'rubber', (2.222, y + 0.08, (z0 + z1) / 2), (0.03, 0.15, 0.82))
        for i in range(rng.randint(2, 5)):
            box(C, 'glow' if rng.random() < 0.85 else 'warm', (2.206, y + 0.08, z0 + 0.16 + i * 0.09), (0.012, 0.035, 0.05))
        y += 0.19
for i in range(7):
    box(C, 'metal', (2.63, 0.3 + i * 0.22, -1.215), (0.6, 0.15, 0.02))
    for k in range(rng.randint(2, 4)):
        box(C, 'glow', (2.42 + k * 0.1, 0.3 + i * 0.22, -1.207), (0.05, 0.035, 0.012))
box(C, 'glow', (2.63, 1.96, -1.214), (0.5, 0.05, 0.02))

# Hanging lamp: part of the roof although it hangs below the cut.
LAMP = Vector((0, 0, -2.1))
rod(R, 'rubber', LAMP + Vector((0, 2.78, 0)), LAMP + Vector((0, 3.5, 0)), 0.014, sides=5)
rod(R, 'metal', LAMP + Vector((0, 2.6, 0)), LAMP + Vector((0, 2.8, 0)), 0.3, 0.05, 10)
rod(R, 'warm', LAMP + Vector((0, 2.46, 0)), LAMP + Vector((0, 2.61, 0)), 0.07, 0.1, 8)


# --- Outside -------------------------------------------------------------------------------
def lantern(x, top, z):
    """A miner's lantern hanging from top, half a metre tall."""
    hoop(C, 'metal', (x, top - 0.05, z), 0.05, 0.01, 8)
    rod(C, 'metal', (x, top - 0.22, z), (x, top - 0.1, z), 0.15, 0.04, 6)
    rod(C, 'warm', (x, top - 0.46, z), (x, top - 0.22, z), 0.09, 0.1, 6)
    rod(C, 'metal', (x, top - 0.52, z), (x, top - 0.46, z), 0.14, 0.12, 6)
    for i in range(3):
        a = math.tau * i / 3 + 0.5
        d = Vector((math.cos(a) * 0.115, 0, math.sin(a) * 0.115))
        rod(C, 'metal', Vector((x, top - 0.47, z)) + d, Vector((x, top - 0.2, z)) + d, 0.01, sides=4)


# Notice. The board ends at z = 0.6 and nothing may pass it: the game writes on it.
box(C, 'bark', (-4.05, 1.45, 0.47), (0.2, 3.0, 0.12), bevel=0.02)
box(C, 'bark', (-3.15, 0.7, 0.48), (0.14, 1.5, 0.1), bevel=0.02)
for i, (width, shift) in enumerate(((1.3, 0), (1.27, 0.015), (1.3, 0), (1.26, -0.02))):
    box(C, 'wood_light', (-3.6 + shift, 0.994 + i * 0.2375, 0.565), (width, 0.228, 0.07), bevel=0.01)
box(C, 'bark', (-3.68, 2.82, 0.56), (1.0, 0.14, 0.14), bevel=0.02)
box(C, 'bark', (-3.86, 2.62, 0.52), (0.42, 0.09, 0.09), rot=(0, 0, 0.8))
lantern(-3.35, 2.76, 0.62)
box(C, 'metal', (2.42, 2.3, 0.5), (0.3, 0.05, 0.05))
lantern(2.55, 2.3, 0.56)

# Fan: an open metal box, so the rotor turns inside a real cavity.
fx, fy = FAN_AT.x, FAN_AT.y
for s in (-1, 1):
    box(C, 'metal', (fx + s * 0.5, fy, 0.48), (0.14, 1.14, 0.4), bevel=0.02)
    box(C, 'metal', (fx, fy + s * 0.5, 0.48), (0.88, 0.14, 0.4), bevel=0.02)
    for k in (-1, 1):
        box(C, 'metal', (fx + s * 0.38, fy + k * 0.38, 0.6), (0.3, 0.1, 0.1), rot=(0, 0, -s * k * math.pi / 4))
        rod(C, 'steel', (fx + s * 0.5, fy + k * 0.5, 0.66), (fx + s * 0.5, fy + k * 0.5, 0.7), 0.035, sides=6)
box(C, 'rubber', (fx, fy, 0.36), (0.92, 0.92, 0.08))
hoop(C, 'steel', (fx, fy, 0.66), 0.43, 0.025, 20)
for a in (0.0, math.pi / 2):
    box(C, 'steel', (fx, fy, 0.68), (0.86, 0.02, 0.02), rot=(0, 0, a + 0.4))
rod(FAN, 'steel', (0, 0, -0.09), (0, 0, 0.08), 0.085, 0.065, 10)
for i in range(5):
    blade = Matrix.Rotation(math.tau * i / 5, 4, 'Z') @ Matrix.Translation((0.22, 0, 0)) @ Matrix.Rotation(0.45, 4, 'X')
    tmp = bmesh.new()
    rim = [(-0.16, -0.045), (0.16, -0.12), (0.18, 0.08), (-0.16, 0.045)]
    rings = [[tmp.verts.new(blade @ Vector((px, py, pz))) for px, py in rim] for pz in (-0.008, 0.008)]
    tmp.faces.new(rings[0])
    tmp.faces.new(rings[1])
    for k in range(4):
        tmp.faces.new((rings[0][k], rings[0][(k + 1) % 4], rings[1][(k + 1) % 4], rings[1][k]))
    merge(FAN, 'metal', tmp)

# Robot, facing the visitor.
B = ROBOT
box(B, 'cream', (0, 0.3, 0), (0.36, 0.24, 0.36), bevel=0.04)
box(B, 'metal', (0, 0.3, 0.18), (0.16, 0.07, 0.03), bevel=0.01)
box(B, 'metal', (0, 0.45, 0), (0.14, 0.08, 0.14))
box(B, 'cream', (0, 0.64, 0), (0.46, 0.34, 0.34), bevel=0.06)
box(B, 'screen', (0, 0.64, 0.165), (0.37, 0.25, 0.03), bevel=0.012)
for s in (-1, 1):
    box(B, 'glow', (s * 0.08, 0.675, 0.184), (0.045, 0.075, 0.012))
    box(B, 'glow', (s * 0.045, 0.585, 0.184), (0.05, 0.02, 0.012), rot=(0, 0, s * 0.5))
    rod(B, 'metal', (s * 0.22, 0.64, 0), (s * 0.27, 0.64, 0), 0.08, 0.065, 8)
    for z in (-0.14, 0.14):
        rod(B, 'rubber', (s * 0.18, 0.13, z), (s * 0.3, 0.13, z), 0.13, sides=10)
        rod(B, 'steel', (s * 0.3, 0.13, z), (s * 0.312, 0.13, z), 0.055, sides=6)
rod(B, 'metal', (0.12, 0.8, 0), (0.12, 0.94, 0), 0.01, sides=4)
box(B, 'glow', (0.12, 0.955, 0), (0.045, 0.045, 0.045), rot=(0.6, 0, 0.6))

# Crate with the mug.
cx, cz = 4.0, 1.15
box(C, 'wood', (cx, 0.34, cz), (0.72, 0.64, 0.66))
for s in (-1, 1):
    for y in (0.07, 0.63):
        box(C, 'wood_light', (cx, y, cz + s * 0.33), (0.8, 0.13, 0.06))
        box(C, 'wood_light', (cx + s * 0.36, y, cz), (0.06, 0.13, 0.66))
    for k in (-1, 1):
        box(C, 'bark', (cx + s * 0.34, 0.35, cz + k * 0.33), (0.1, 0.43, 0.05))
for dx in (-0.12, 0.12):
    box(C, 'bark', (cx + dx, 0.35, cz + 0.33), (0.018, 0.43, 0.012))
box(C, 'wood_light', (cx, 0.69, cz), (0.8, 0.05, 0.74), bevel=0.01)
rod(C, 'chalk', (cx - 0.05, 0.715, cz + 0.05), (cx - 0.05, 0.98, cz + 0.05), 0.12, 0.13, 10)
rod(C, 'bark', (cx - 0.05, 0.975, cz + 0.05), (cx - 0.05, 0.984, cz + 0.05), 0.105, sides=10)
hoop(C, 'chalk', (cx + 0.11, 0.85, cz + 0.05), 0.07, 0.02, 8)
for dx, dy, r in ((0, -0.025, 0.035), (-0.045, 0.025, 0.016), (-0.015, 0.045, 0.016), (0.018, 0.045, 0.016), (0.047, 0.025, 0.016)):
    rod(C, 'coal', (cx - 0.05 + dx, 0.845 + dy, cz + 0.15), (cx - 0.05 + dx, 0.845 + dy, cz + 0.181), r, sides=6)

# Stepping stones out to the path.
for x, z, r in ((-0.55, 0.95, 0.42), (0.6, 0.8, 0.36), (1.45, 1.1, 0.26), (0.15, 1.6, 0.44), (-0.95, 1.8, 0.28),
                (1.05, 1.95, 0.32), (-0.3, 2.45, 0.38), (0.6, 2.85, 0.3)):
    slab(C, 'stone' if rng.random() < 0.7 else 'stone_dark', x, z, r, 0.05)

for x, z, h in ((-4.75, 0.95, 0.5), (-4.45, 1.15, 0.28), (-4.95, 1.25, 0.2), (4.75, 1.45, 0.42), (4.55, 1.75, 0.27), (5.0, 1.65, 0.2)):
    rod(C, 'cream', (x, 0, z), (x, h, z), h * 0.1, h * 0.075, 6)
    rod(C, 'shroom', (x, h * 0.88, z), (x, h * 1.1, z), h * 0.4, h * 0.26, 8)
    rod(C, 'shroom', (x, h * 1.1, z), (x, h * 1.26, z), h * 0.26, h * 0.06, 8)

# Antenna on the right shoulder.
base = summit(3.75, -1.3)
ax, ay, az = base.x, base.y - 0.25, base.z
mast = [Vector((ax + math.cos(a) * 0.15, 0, az + math.sin(a) * 0.15)) for a in (0.5, 0.5 + math.tau / 3, 0.5 + 2 * math.tau / 3)]
for i, leg in enumerate(mast):
    rod(R, 'metal', leg + Vector((0, ay, 0)), Vector((ax, ay + 2.0, az)).lerp(leg + Vector((0, ay + 2.0, 0)), 0.45), 0.028, sides=5)
    for k in range(4):
        y = ay + 0.35 + k * 0.42
        f = 1 - 0.55 * (y - ay) / 2
        follow = mast[(i + 1) % 3]
        centre = Vector((ax, 0, az))
        rod(R, 'metal', centre.lerp(leg, f) + Vector((0, y, 0)), centre.lerp(follow, f - 0.1) + Vector((0, y + 0.38, 0)), 0.014, sides=4)
rod(R, 'metal', (ax, ay + 1.95, az), (ax, ay + 2.3, az), 0.04, sides=6)
rod(R, 'rubber', (ax, ay + 2.28, az), (ax, ay + 2.33, az), 0.08, sides=8)
rod(R, 'warm', (ax, ay + 2.33, az), (ax, ay + 2.52, az), 0.07, 0.04, 8)
aim = Vector((0.62, 0.25, 0.74)).normalized()
neck = Vector((ax, ay + 1.6, az))
rod(R, 'metal', neck, neck + aim * 0.24, 0.04, sides=6)
dish = bmesh.new()  # a shallow closed bowl
side, other = aim.orthogonal().normalized(), aim.cross(aim.orthogonal().normalized())
bowl = [[dish.verts.new(neck + aim * depth + (side * math.cos(a) + other * math.sin(a)) * r)
         for a in (math.tau * k / 12 for k in range(12))]
        for r, depth in ((0.1, 0.2), (0.32, 0.27), (0.44, 0.4), (0.42, 0.41), (0.3, 0.3), (0.08, 0.24))]
for a, b in zip(bowl, bowl[1:]):
    for k in range(12):
        dish.faces.new((a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]))
dish.faces.new(bowl[0])
dish.faces.new(bowl[-1])
merge(R, 'steel', dish)
rod(R, 'metal', neck + aim * 0.24, neck + aim * 0.52, 0.016, sides=4)
rod(R, 'brass', neck + aim * 0.5, neck + aim * 0.58, 0.04, sides=6)


# Cables: they creep over the rock like roots. Where they cross the cut, they are split.
def smooth(points, steps=4):
    points = [Vector(p) for p in points]
    padded = [points[0]] + points + [points[-1]]
    curve = []
    for a, b, c, d in zip(padded, padded[1:], padded[2:], padded[3:]):
        for i in range(steps):
            t = i / steps
            curve.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return curve + [points[-1]]


def creep(route, radius, lift=0.04):
    """A cable along the front of the rock through (x, y) points."""
    trail = []
    for p in smooth([(x, y, 0) for x, y in route]):
        hit, _ = front(p.x, p.y)
        trail.append(Vector((p.x, p.y, (hit.z if hit else trail[-1].z if trail else 0) + lift)))
    return trail


for k, (radius, mat) in enumerate(((0.055, 'cable'), (0.04, 'rubber'), (0.035, 'cable'))):
    d = k * 0.13
    upper = creep([(3.75 + d, 5.9 - d), (4.1 + d, 5.1), (4.05 + d * 1.3, 4.2), (4.3 + d, 3.6), (4.35 + d, CUT)], radius)
    tube(R, mat, upper, radius)
    join = upper[-1]
    lower = creep([(4.35 + d, CUT - radius), (4.6 + d * 0.8, 2.5), (4.45 + d, 1.6), (4.75 + d * 0.9, 0.8), (4.6 + d * 2, 0.15)], radius)
    tube(C, mat, [join] + lower[1:] + [Vector((4.62 + d * 2, 0.03, 0.9 + d)), Vector((4.9 + d * 3, -0.05, 1.9 + d))], radius)
    # Loop from the fan box back to the bundle.
    tube(C, 'cable' if k else 'rubber', smooth([(4.02, 1.85 + k * 0.08, 0.5), (4.3, 1.5 - k * 0.1, 0.72), (4.62, 1.75 - k * 0.06, 0.68),
                                                (4.66 + d, 2.3, front(4.66 + d, 2.3)[0].z - 0.08)]), 0.03)
# The tilted cable ends are trimmed flat at the cut.
for mat in ('cable', 'rubber'):
    for v in part(C, mat).verts:
        v.co.y = min(v.co.y, CUT)
    for v in part(R, mat).verts:
        if v.co.x > 3:  # not the lamp's cord
            v.co.y = max(v.co.y, CUT)
# One slack line over the lintel.
tube(R, 'cable', smooth([(-2.5, 3.6, 0.6), (-1.2, 3.3, 0.68), (0.1, 3.52, 0.66), (1.4, 3.28, 0.68), (2.6, 3.6, 0.6)], 3), 0.028)

# --- Plants ----------------------------------------------------------------------------------
# Places that must stay clean: lettering, notice, fan, frame and door (x0, x1, y0, y1).
CLEAR = ((-3.05, 3.1, 3.62, 6.0), (-4.35, -2.85, 0.75, 2.95), (2.35, 4.15, 1.55, 2.9), (-2.6, 2.4, 0, 3.7))


def free(x, y, margin=0.12):
    return not any(a - margin < x < b + margin and c - margin < y < d + margin for a, b, c, d in CLEAR)


def ivy(route, count, size, spread=0.16):
    """Leaves scattered along a route over the front of the rock."""
    line = smooth([(x, y, 0) for x, y in route])
    for i in range(count):
        p = line[int(i * (len(line) - 1) / max(count - 1, 1))]
        x, y = p.x + rng.uniform(-spread, spread), p.y + rng.uniform(-spread, spread)
        if not free(x, y) or abs(y - CUT) < size:
            continue
        hit, normal = front(x, y)
        if hit:
            sprig(R if y > CUT else C, hit, normal + Vector((0, 0.25, 0.25)), size, 6, 0.45)


ivy([(-3.5, 6.3), (-3.75, 5.5), (-3.9, 4.6), (-4.5, 3.9), (-4.7, 3.0), (-4.75, 2.0), (-4.9, 1.1)], 30, 0.27)
ivy([(-5.3, 4.6), (-5.2, 3.2), (-5.3, 2.2)], 9, 0.25)
ivy([(3.5, 6.1), (3.75, 5.2), (3.7, 4.3), (3.9, 3.6)], 13, 0.25)
ivy([(4.9, 4.9), (5.1, 3.9), (5.1, 2.8), (5.2, 1.8)], 16, 0.27)
for x, y in ((-1.5, 3.56), (-1.25, 3.5), (-1.05, 3.57), (1.0, 3.57), (1.25, 3.52), (2.7, 3.62), (2.95, 3.5), (-2.8, 3.55)):
    sprig(R, (x, y, 0.63), (0, -0.2, 1), 0.19, 6, 0.4)
for x, z, size in ((-3.2, 0.15, 0.36), (-1.25, 0.25, 0.36), (-0.3, 0.1, 0.34), (1.0, 0.25, 0.34), (2.9, 0.1, 0.38), (3.0, -1.9, 0.4),
                   (-3.3, -2.0, 0.4), (-4.3, -1.2, 0.4), (4.5, -1.9, 0.4), (-4.4, -3.3, 0.4), (4.4, -3.6, 0.4), (-1.0, -3.6, 0.42),
                   (0.6, -4.9, 0.42), (-2.6, -5.0, 0.42), (2.7, -5.1, 0.42), (1.3, -1.8, 0.34)):
    for _ in range(2):
        hit = summit(x + rng.uniform(-0.2, 0.2), z + rng.uniform(-0.2, 0.2))
        sprig(R, hit - Vector((0, 0.02, 0)), (0, 1, 0.25), size * 1.15, 9, 1.0)
# Bushes at the foot, at the sides and behind too: the mound can be walked around.
for x, z, size in ((-2.85, 1.05, 0.3), (-4.3, 0.85, 0.3), (-5.4, 0.55, 0.42), (5.55, 0.5, 0.42), (4.65, 0.75, 0.3), (3.3, 0.75, 0.26),
                   (-5.9, -2.6, 0.45), (5.9, -2.7, 0.45), (-3.0, -6.9, 0.45), (0.1, -6.9, 0.4), (3.1, -6.9, 0.45)):
    sprig(C, (x, 0, z), (0, 1, 0.15), size * 1.25, 10, 1.1)
# Small pines on the crown.
for x, z, h in ((-2.3, -3.0, 1.9), (0.5, -3.1, 2.3), (2.6, -3.7, 1.6)):
    foot = summit(x, z)
    rod(R, 'bark', foot - Vector((0, 0.3, 0)), foot + Vector((0, h * 0.35, 0)), 0.11, 0.07, 6)
    for i, (low, high, r) in enumerate(((0.2, 0.58, 0.33), (0.42, 0.78, 0.25), (0.64, 1.0, 0.16))):
        rod(R, 'leaf' if i % 2 else 'leaf_dark', foot + Vector((0, h * low, 0)), foot + Vector((0, h * high, 0)), h * r, 0.02, 7)


# --- Checks ------------------------------------------------------------------------------------
def crossing(lo, hi, roots=(C, FAN, ROBOT)):
    """Materials with geometry crossing a volume the game needs free."""
    lo, hi = Vector(lo), Vector(hi)
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.transform(tmp, matrix=Matrix.LocRotScale((lo + hi) / 2, None, hi - lo), verts=tmp.verts)
    volume = BVHTree.FromBMesh(tmp)
    tmp.free()
    found = []
    for root, mat in parts:
        if root in roots:
            tree = surface_tree((root,), (mat,))
            inside = any(all(lo[i] < c[i] < hi[i] for i in range(3))
                         for c in (v.co + ORIGINS[root] for v in parts[root, mat].verts))
            if inside or volume.overlap(tree):
                found.append((root, mat))
    return found


def extent(root, axis):
    values = [v.co[axis] + ORIGINS[root][axis] for (r, _), bm in parts.items() if r == root for v in bm.verts]
    return min(values), max(values)


everything = (C, R, FAN, ROBOT)
problems = {
    'mouth': crossing((-1.995, 0.06, -0.6), (1.995, 3.195, 0.45), everything),
    'room': crossing((-2.7, 0.06, -3.4), (2.19, 2.4, -0.61), everything),
    'by the racks': crossing((2.2, 0.06, -1.19), (2.99, 3.19, -0.61)),
    'notice': crossing((-4.24, 0.88, 0.601), (-2.96, 1.82, 1.4), everything),
    **{f'screen {x}': crossing((x - 0.47, 1.16, -4.099), (x + 0.47, 1.74, -3.4), everything) for x in (-1.2, 0, 1.2)},
}
assert not any(problems.values()), problems
assert extent(C, 1)[1] <= CUT + 1e-4, extent(C, 1)
for (root, mat), bm in parts.items():
    if root == R:
        low = [v.co for v in bm.verts if v.co.y < CUT - 1e-4 and (Vector((v.co.x, 0, v.co.z)) - LAMP).length > 0.35]
        assert not low, (mat, low[:3])

SIZES = {root: [tuple(round(v, 2) for v in extent(root, axis)) for axis in range(3)] for root in ORIGINS}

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

# --- Export: turn to Blender axes, one node per root --------------------------------------------
TURN = Matrix.Rotation(math.pi / 2, 4, 'X')
roots, triangles = {}, {}
for (root, mat), bm in parts.items():
    if root not in roots:
        roots[root] = bpy.data.objects.new(root, None)
        roots[root].location = TURN @ ORIGINS[root]
        bpy.context.collection.objects.link(roots[root])
    bmesh.ops.transform(bm, matrix=TURN, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    triangles[root, mat] = sum(len(f.verts) - 2 for f in bm.faces)
    mesh = bpy.data.meshes.new(f'{root}_{mat}')
    bm.to_mesh(mesh)
    mesh.materials.append(material(mat))
    obj = bpy.data.objects.new(f'{root}_{mat}', mesh)
    obj.parent = roots[root]
    bpy.context.collection.objects.link(obj)

for root in roots:
    print(root, sum(n for (r, _), n in triangles.items() if r == root), 'triangles', SIZES[root])
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_texcoords=False)
