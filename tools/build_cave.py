# blender -b --factory-startup --python-exit-code 1 --python tools/build_cave.py -- out.glb
# The cave: a mine portal cut into the foot of the mountain. The mountain itself is the game's
# terrain (src/mountain.ts); this is only the earth bank that faces the visitor, its timber,
# its lettering and the things around it. Same conventions as build_plaza.py: one object per
# material under a named root, materials carry only a name.
#
# Everything here is authored in game coordinates (x right, y up, z towards the visitor),
# origin on the ground at the centre of the mouth, and turned to Blender axes on export.
# The game's collision boxes depend on these numbers; the checks at the end guard them.
#   Cave       everything that stays still
#   CaveDoorLeft, CaveDoorRight  the two leaves, closed, each around its own hinge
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

C, FAN, ROBOT, LEFT, RIGHT = 'Cave', 'CaveFan', 'CaveRobot', 'CaveDoorLeft', 'CaveDoorRight'
FAN_AT = Vector((3.5, 2.2, 0.56))
ROBOT_AT = Vector((2.9, 0, 1.3))
ORIGINS = {C: Vector(), FAN: FAN_AT, ROBOT: ROBOT_AT,
           LEFT: Vector((-2, 0, 0.06)), RIGHT: Vector((2, 0, 0.06))}

# Preview colours, close to the game's; distinct, or the optimiser would merge materials.
COLORS = {
    'bark': 0x6e4a32, 'wood': 0xa77b52, 'wood_light': 0xc59a68, 'stone': 0xa9b2a3, 'stone_dark': 0x7f897d,
    'metal': 0x6d7675, 'steel': 0xb4bcbc, 'roof': 0x9a4f35, 'roof_dark': 0x7d3d2c, 'cream': 0xe8dcc0,
    'moss': 0x78945b, 'leaf': 0x4f7544, 'leaf_dark': 0x344f38, 'leaf_light': 0x8aa857, 'rubber': 0x2b2f33,
    'flower': 0xf2b65a, 'screen': 0x223250, 'brass': 0xd9a441, 'shroom': 0xe7b0cf, 'cable': 0x2f4a44,
    'glow': 0x9af0e2, 'warm': 0xffc877, 'brick': 0xb5452f, 'coal': 0x2f3033, 'chalk': 0xe6e2d8,
    'soil': 0x9b7a55, 'rockwall': 0x77716a, 'earth': 0x4a3526, 'mud': 0x7a5a3a,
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
    merge(root, mat, tmp)


def rock(mat, at, size, turn=0.0, points=18):
    """An angular stone."""
    at, cloud = Vector(at), []
    for i in range(points):
        h = 1 - 2 * (i + 0.5) / points
        r = math.sqrt(1 - h * h)
        d = Vector((math.cos(i * 2.39996 + turn) * r, h, math.sin(i * 2.39996 + turn) * r))
        d /= (abs(d.x) ** 3.5 + abs(d.y) ** 3.5 + abs(d.z) ** 3.5) ** (1 / 3.5)  # blocky, not round
        d *= rng.uniform(0.82, 1.06)
        cloud.append(at + Vector((d.x * size[0], d.y * size[1], d.z * size[2])))
    hull(C, mat, cloud)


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


# --- The earth bank ----------------------------------------------------------------------
def step(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def slope(x, z):
    """Height of the game's mountain here: massif() of src/mountain.ts, in local coordinates."""
    turn = math.atan2(25, 20)
    wx = -25 + x * math.cos(turn) + z * math.sin(turn)
    wz = -20 - x * math.sin(turn) + z * math.cos(turn)
    distance = math.hypot(wx + 35.2, wz + 28.1)
    if distance >= 22:
        return 0.0
    near = mix(step(2.3, 4, -z), step(-6, 3, -z), step(5.5, 10, abs(x)))
    tall = 20 * (1 - step(2, 22, distance)) * near
    terrace = tall / 3.2
    tall = mix(tall, 3.2 * (math.floor(terrace) + step(0.3, 1, terrace % 1)), 0.55)
    lumps = math.sin(wx * 0.9 + math.sin(wz * 0.7) * 2) * 0.55 + math.sin(wz * 1.3 - wx * 0.4) * 0.35
    return max(0.0, tall + lumps * step(0.5, 4, tall))


def face_of_slope(x, y):
    """Just inside the mountain at this height, coming from the front."""
    z = 3.0
    while z > -14 and slope(x, z) < max(y, 0) + 0.7:
        z -= 0.05
    return z


def wobble(a, b):
    """Smooth noise around zero, about one unit tall."""
    return (math.sin(a * 1.1 + math.sin(b * 0.9) * 1.3) + math.sin(b * 1.7 - a * 0.6 + 2)) / 2


def brow(x):
    """Height where the cut ends and the slope begins: level over the letters, uneven beside them."""
    return 6.25 + 0.12 * math.sin(x * 1.9) - 0.62 * max(0, -x - 3.3) - 0.38 * max(0, x - 3.9)


def merging(x, y):
    """0 on the cut face, 1 where it has sunk back into the mountain."""
    side = (x - 4.7) / 4.4 if x > 0 else (-x - 4.5) / 4.2
    top = (y - brow(x)) / (3.6 + 0.5 * math.sin(x * 0.9 + 1))
    if max(side, top) <= 0:
        return 0.0
    return step(0, 1, math.hypot(max(side, 0), max(top, 0)) + 0.2 * wobble(x * 1.3, y * 1.2) * step(0, 0.3, max(side, top)))


def bank(x, y):
    """Depth of the earth face."""
    written = step(3.9, 3.2, abs(x)) * step(3.1, 3.5, y) * step(6.5, 6.1, y)
    notice = step(4.9, 4.4, -x) * step(2.3, 2.9, -x) * step(3.4, 3.1, y)
    fan = step(4.6, 4.2, x) * step(2.3, 2.6, x) * step(1.1, 1.5, y) * step(3.3, 3.0, y)
    # Harder layers stand out; softer ones are washed back. The foot spreads into a talus.
    ledge = 0.16 * math.sin(y * 3.3 + 0.35 * math.sin(x * 0.8))
    rough = 0.2 + ledge + 0.28 * wobble(x * 1.5, y * 1.1) + 0.45 * step(0.9, -0.2, y) * step(2.6, 4.4, abs(x))
    z = mix(rough, 0.4, written)
    z = mix(z, 0.27, max(notice, fan) * 0.85)
    return mix(z, face_of_slope(x, y) - 0.2, merging(x, y))


def layer(x, y, up, sunk):
    """Colour of a patch: turf where it is flat enough, otherwise strata of earth."""
    if y > 1 and up > 0.58 + 0.2 * wobble(x * 1.7 + 1, y * 1.3) + rng.uniform(-0.05, 0.05):
        return 'moss'
    calm = step(3.3, 4.3, abs(x))  # the bands stay level behind the letters
    level = y + calm * (0.3 * math.sin(x * 0.9) + 0.07 * x)
    if level > 6.15 or sunk > 0.45:
        return 'earth' if up < 0.38 else 'mud'
    for top, mat in ((0.7, 'earth'), (1.65, 'mud'), (2.15, 'soil'), (3.3, 'mud'), (4.87, 'earth'), (6.15, 'soil')):
        if level < top:
            break
    return {'mud': 'earth', 'earth': 'mud', 'soil': 'mud'}[mat] if calm and rng.random() < 0.16 else mat


# One faceted sheet with a hole for the mouth. It is the only open surface: its edges are
# buried in the mountain, and only its front can be seen.
HALF = (0, 0.7, 1.4, 2.38, 2.75, 3.1, 3.6, 4.15, 4.7, 5.25, 5.8, 6.4, 7.0, 7.6, 8.2, 8.9, 9.7)
COLUMNS = [-x for x in HALF[:0:-1]] + list(HALF)
ROWS = (-0.5, 0.0, 0.5, 1.05, 1.6, 2.15, 2.7, 3.27, 3.75, 4.3, 4.87, 5.45, 6.1, 6.6, 7.15, 7.75, 8.4, 9.1, 9.9, 10.8)
sheet = {}
grid = []
for j, y in enumerate(ROWS):
    grid.append([])
    for x in COLUMNS:
        fixed = abs(x) < 3.3 and (y < 3.3 or 4.8 < y < 6.2) or y < 0.1
        px = x + (0 if fixed else rng.uniform(-0.16, 0.16))
        py = y + (0 if fixed else rng.uniform(-0.15, 0.15))
        grid[-1].append(Vector((px, py, bank(px, py))))
for j in range(len(ROWS) - 1):
    for i in range(len(COLUMNS) - 1):
        if abs(COLUMNS[i] + COLUMNS[i + 1]) < 4.7 and ROWS[j + 1] < 3.3:
            continue
        a, b, c, d = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
        for corners in ((a, b, c), (a, c, d)) if (i + j) % 2 else ((a, b, d), (b, c, d)):
            normal = (corners[1] - corners[0]).cross(corners[2] - corners[0]).normalized()
            middle = sum(corners, Vector()) / 3
            sheet.setdefault(layer(middle.x, middle.y, normal.y, merging(middle.x, middle.y)), []).append([p.copy() for p in corners])
# The mountain must cover every outer edge of the sheet.
for j, row in enumerate(grid):
    for i, p in enumerate(row):
        if j == len(grid) - 1 or (i in (0, len(row) - 1) and p.y > 0):
            assert slope(p.x, p.z) > p.y + 0.3, ('edge in the open', p[:], slope(p.x, p.z))
skin = BVHTree.FromPolygons([p for faces in sheet.values() for f in faces for p in f],
                            [(k, k + 1, k + 2) for k in range(0, 3 * sum(map(len, sheet.values())), 3)])


def front(x, y):
    """Point and normal of the bank seen from the front."""
    hit, normal, _, _ = skin.ray_cast(Vector((x, y, 9)), Vector((0, 0, -1)))
    return hit, normal


def summit(x, z):
    return skin.ray_cast(Vector((x, 14, z)), Vector((0, -1, 0)))[0]


# A few stones caught in the earth, and some that have rolled to its foot.
for x, y, w, mat in ((-5.3, 1.0, 0.5, 'rockwall'), (-4.75, 3.9, 0.36, 'rockwall'), (-6.3, 2.9, 0.5, 'stone_dark'), (-3.75, 5.9, 0.3, 'mud'),
                     (5.2, 1.1, 0.52, 'rockwall'), (6.3, 2.2, 0.55, 'mud'), (5.15, 4.6, 0.42, 'rockwall'), (5.9, 5.6, 0.36, 'stone_dark'),
                     (-5.7, 5.3, 0.4, 'mud'), (1.2, 6.75, 0.34, 'rockwall'), (-2.2, 7.1, 0.42, 'stone_dark'), (3.3, 3.75, 0.24, 'rockwall'),
                     (4.3, 7.6, 0.4, 'rockwall'), (-4.9, 2.0, 0.24, 'mud')):
    hit, normal = front(x, y)
    rock(mat, hit - normal * w * 0.3, (w, w * 0.62, w * 0.6), rng.uniform(0, 6))
for x, z, w, mat in ((-5.5, 0.95, 0.36, 'rockwall'), (-5.0, 1.35, 0.18, 'mud'), (-2.95, 0.85, 0.17, 'rockwall'), (5.45, 0.95, 0.38, 'rockwall'),
                     (5.35, 1.7, 0.2, 'mud'), (-6.5, 0.9, 0.45, 'mud'), (6.7, 1.1, 0.4, 'stone_dark')):
    rock(mat, (x, w * 0.3, z), (w * 1.1, w * 0.75, w), rng.uniform(0, 6), 14)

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
    merge(C, mat, tmp)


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

# --- Mouth: miner's frame and the door ------------------------------------------------------
# The front posts stand clear of the leaves, which swing out between them.
for s in (-1, 1):
    box(C, 'wood', (s * 2.36, 1.58, 0.38), (0.28, 3.2, 0.34), bevel=0.03)
    box(C, 'bark', (s * 2.36, 0.1, 0.38), (0.29, 0.24, 0.4), bevel=0.03)
    for y in (0.55, 2.75):
        box(C, 'metal', (s * 2.36, y, 0.38), (0.295, 0.09, 0.37))
    box(C, 'bark', (s * 2.26, 1.6, -0.17), (0.52, 3.2, 0.28), bevel=0.02)
    a, b = Vector((s * 2.0, 2.3, -0.22)), Vector((s * 1.25, 3.2, -0.22))
    box(C, 'bark', (a + b) / 2, ((b - a).length + 0.15, 0.17, 0.16), rot=(0, 0, math.atan2(b.y - a.y, b.x - a.x)), bevel=0.02)
box(C, 'wood', (0, 3.37, 0.42), (5.7, 0.32, 0.42), bevel=0.035)
for x in (-2.36, 2.36):
    box(C, 'metal', (x, 3.37, 0.42), (0.1, 0.33, 0.45))
for x in (-1.3, 0, 1.3):
    box(C, 'bark', (x, 3.36, 0.1), (0.2, 0.22, 0.7), bevel=0.02)
# Two leaves, modelled closed. The game swings each around its hinge, towards the visitor.
for leaf_root, s in ((LEFT, 1), (RIGHT, -1)):
    for i in range(6):
        box(leaf_root, 'wood' if i % 2 else 'wood_light', (s * (0.18 + i * 0.329), 1.625 - 0.012 * (i % 3), 0), (0.318, 3.07, 0.08), bevel=0.012)
    for y in (0.5, 1.72, 2.82):
        box(leaf_root, 'rubber', (s * 0.83, y, 0.05), (1.62, 0.17, 0.03))
        hull(leaf_root, 'rubber', [(s * x, y + h, z) for z in (0.035, 0.065) for x, h in ((1.63, -0.085), (1.63, 0.085), (1.86, 0))])
        for x in (0.18, 0.67, 1.17, 1.6):
            box(leaf_root, 'steel', (s * x, y, 0.07), (0.055, 0.055, 0.02), rot=(0, 0, math.pi / 4))
        box(leaf_root, 'bark', (s * 1.0, y, -0.06), (1.8, 0.17, 0.05))
    a, b = Vector((s * 0.2, 0.55, -0.06)), Vector((s * 1.8, 2.78, -0.06))
    box(leaf_root, 'bark', (a + b) / 2, ((b - a).length, 0.15, 0.04), rot=(0, 0, math.atan2(b.y - a.y, b.x - a.x)))
    box(leaf_root, 'rubber', (s * 1.8, 1.36, 0.05), (0.13, 0.26, 0.025))
    hoop(leaf_root, 'metal', (s * 1.8, 1.27, 0.08), 0.1, 0.018, 10)
# An electronic lock on old wood.
box(RIGHT, 'metal', (-1.42, 1.36, 0.055), (0.22, 0.32, 0.04), bevel=0.012)
box(RIGHT, 'screen', (-1.42, 1.44, 0.078), (0.16, 0.09, 0.012))
for i in range(3):
    box(RIGHT, 'glow' if i < 2 else 'warm', (-1.47 + i * 0.05, 1.3, 0.078), (0.03, 0.03, 0.012))

# Trodden earth in front of the door.
slab(C, 'soil', 0, 0.9, 1.85, 0.03, 0.15, sides=11)

# --- Vestibule: only a hint of what is behind --------------------------------------------------
# The mountain starts right behind it, so it ends at z = -1.5.
span(C, 'soil', (-2.3, -0.1, -1.6), (2.3, 0.02, 0.55))
relief(C, 'earth', (-2.02, 0, -0.06), (0, 0, -1.5), (0, 3.25, 0), (1, 0, 0), (4, 5), 0.25, 0.14)
relief(C, 'earth', (2.02, 0, -0.06), (0, 0, -1.5), (0, 3.25, 0), (-1, 0, 0), (4, 5), 0.25, 0.14)
relief(C, 'earth', (-2.3, 0, -1.42), (4.6, 0, 0), (0, 3.4, 0), (0, 0, 1), (7, 6), 0.2, 0.1)
relief(C, 'earth', (-2.3, 3.2, -1.65), (4.6, 0, 0), (0, 0, 1.95), (0, -1, 0), (7, 4), 0.2, 0.12)
# The gallery goes on in the dark, behind a second frame.
span(C, 'coal', (-0.95, 0, -1.5), (0.95, 2.35, -1.4))
for s in (-1, 1):
    box(C, 'bark', (s * 1.0, 1.2, -1.34), (0.2, 2.4, 0.2), bevel=0.02)
    box(C, 'bark', (s * 1.86, 1.6, -0.55), (0.2, 3.2, 0.2), bevel=0.02)
box(C, 'bark', (0, 2.45, -1.34), (2.5, 0.2, 0.22), bevel=0.02)
box(C, 'bark', (0, 3.1, -0.55), (3.9, 0.2, 0.22), bevel=0.02)
for x, z, r in ((-0.9, -0.5, 0.45), (0.5, -0.3, 0.48), (1.3, -0.85, 0.34), (-0.1, -1.05, 0.36)):
    slab(C, rng.choice(('stone_dark', 'rockwall')), x, z, r, 0.035)
LAMP = Vector((0.1, 0, -0.55))
rod(C, 'rubber', LAMP + Vector((0, 2.66, 0)), LAMP + Vector((0, 3.05, 0)), 0.014, sides=5)
rod(C, 'metal', LAMP + Vector((0, 2.5, 0)), LAMP + Vector((0, 2.68, 0)), 0.25, 0.05, 10)
rod(C, 'warm', LAMP + Vector((0, 2.36, 0)), LAMP + Vector((0, 2.51, 0)), 0.075, 0.1, 8)
box(C, 'metal', (1.5, 1.55, -1.34), (0.36, 0.5, 0.14), bevel=0.02)
for i in range(3):
    box(C, 'glow' if i else 'warm', (1.4 + i * 0.1, 1.68, -1.265), (0.05, 0.05, 0.015))
tube(C, 'cable', [(1.5, 1.8, -1.32), (1.55, 2.5, -1.3), (1.3, 2.95, -0.9), (0.7, 2.82, -0.42), (0.1, 3.0, -0.4), (-0.8, 2.78, -0.42), (-1.7, 3.05, -0.4)], 0.03)
tube(C, 'rubber', [(1.42, 1.32, -1.3), (1.35, 0.6, -1.28), (1.15, 0.04, -1.1), (0.5, 0.05, -1.25), (0.2, 0.05, -1.5)], 0.03)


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
box(C, 'metal', (2.56, 2.3, 0.5), (0.3, 0.05, 0.05))
lantern(2.68, 2.3, 0.57)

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

# Antenna, higher up on the turf.
base = summit(5.0, -1.5)
ax, ay, az = base.x, base.y - 0.25, base.z
mast = [Vector((ax + math.cos(a) * 0.15, 0, az + math.sin(a) * 0.15)) for a in (0.5, 0.5 + math.tau / 3, 0.5 + 2 * math.tau / 3)]
for i, leg in enumerate(mast):
    rod(C, 'metal', leg + Vector((0, ay, 0)), Vector((ax, ay + 2.0, az)).lerp(leg + Vector((0, ay + 2.0, 0)), 0.45), 0.028, sides=5)
    for k in range(4):
        y = ay + 0.35 + k * 0.42
        f = 1 - 0.55 * (y - ay) / 2
        follow = mast[(i + 1) % 3]
        centre = Vector((ax, 0, az))
        rod(C, 'metal', centre.lerp(leg, f) + Vector((0, y, 0)), centre.lerp(follow, f - 0.1) + Vector((0, y + 0.38, 0)), 0.014, sides=4)
rod(C, 'metal', (ax, ay + 1.95, az), (ax, ay + 2.3, az), 0.04, sides=6)
rod(C, 'rubber', (ax, ay + 2.28, az), (ax, ay + 2.33, az), 0.08, sides=8)
rod(C, 'warm', (ax, ay + 2.33, az), (ax, ay + 2.52, az), 0.07, 0.04, 8)
aim = Vector((0.62, 0.25, 0.74)).normalized()
neck = Vector((ax, ay + 1.6, az))
rod(C, 'metal', neck, neck + aim * 0.24, 0.04, sides=6)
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
merge(C, 'steel', dish)
rod(C, 'metal', neck + aim * 0.24, neck + aim * 0.52, 0.016, sides=4)
rod(C, 'brass', neck + aim * 0.5, neck + aim * 0.58, 0.04, sides=6)


# Cables and roots creep over the earth.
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
    trail = creep([(4.9 + d, 7.3), (4.6 + d, 6.6), (4.2 + d, 5.9), (4.35 + d, 5.1), (4.1 + d * 1.3, 4.2), (4.35 + d, 3.3), (4.65 + d * 0.8, 2.5),
                   (4.5 + d, 1.6), (4.75 + d * 0.9, 0.8), (4.6 + d * 2, 0.15)], radius)
    tube(C, mat, [Vector((ax, ay + 0.5, az))] + trail + [Vector((4.62 + d * 2, 0.03, 0.95 + d)), Vector((4.9 + d * 3, -0.05, 1.9 + d))], radius)
    # Loop from the fan box back to the bundle.
    tube(C, 'cable' if k else 'rubber', smooth([(4.02, 1.85 + k * 0.08, 0.5), (4.3, 1.5 - k * 0.1, 0.72), (4.62, 1.75 - k * 0.06, 0.6),
                                                (4.66 + d, 2.3, front(4.66 + d, 2.3)[0].z - 0.08)]), 0.03)
for route, radius in ((((-3.5, 6.5), (-3.65, 5.6), (-3.5, 4.7), (-3.8, 3.9)), 0.05), (((-4.3, 6.4), (-4.45, 5.3), (-4.95, 4.3), (-4.8, 3.3)), 0.065),
                      (((-4.45, 5.3), (-4.1, 4.6), (-4.25, 4.0)), 0.035), (((-5.9, 5.9), (-5.7, 4.6), (-6.0, 3.5), (-5.6, 2.3)), 0.055),
                      (((3.6, 6.6), (3.75, 5.5), (3.55, 4.6), (3.7, 3.8)), 0.05), (((5.6, 6.3), (5.5, 5.0), (5.8, 3.8), (5.5, 2.6)), 0.06),
                      (((5.5, 5.0), (5.15, 3.9), (5.3, 3.2)), 0.035)):
    trail = creep(route, radius, 0.02)
    last = trail[-1]
    tube(C, 'bark', trail + [last + Vector((0.05, -0.2, 0.1))], radius, 5)
# One slack line over the lintel.
tube(C, 'cable', smooth([(-2.5, 3.6, 0.6), (-1.2, 3.3, 0.68), (0.1, 3.52, 0.66), (1.4, 3.28, 0.68), (2.6, 3.6, 0.6)], 3), 0.028)

# --- Plants ----------------------------------------------------------------------------------
# Places that must stay clean: lettering, notice, fan, frame and door (x0, x1, y0, y1).
CLEAR = ((-3.05, 3.1, 3.62, 6.0), (-4.35, -2.85, 0.75, 2.95), (2.35, 4.15, 1.55, 2.9), (-2.6, 2.6, 0, 3.7))


def free(x, y, margin=0.12):
    return not any(a - margin < x < b + margin and c - margin < y < d + margin for a, b, c, d in CLEAR)


def ivy(route, count, size, spread=0.16):
    """Leaves scattered along a route over the front of the bank."""
    line = smooth([(x, y, 0) for x, y in route])
    for i in range(count):
        p = line[int(i * (len(line) - 1) / max(count - 1, 1))]
        x, y = p.x + rng.uniform(-spread, spread), p.y + rng.uniform(-spread, spread)
        if not free(x, y):
            continue
        hit, normal = front(x, y)
        if hit:
            sprig(C, hit, normal + Vector((0, 0.25, 0.25)), size, 6, 0.45)


def grass(at, up, size, count=5):
    """A tuft of narrow blades."""
    up = Vector(up).normalized()
    side = up.orthogonal().normalized()
    other = up.cross(side)
    turn = rng.uniform(0, math.tau)
    for i in range(count):
        a = turn + math.tau * i / count
        direction = up + (side * math.cos(a) + other * math.sin(a)) * rng.uniform(0.35, 0.8)
        leaf(C, rng.choice(('leaf', 'leaf_light', 'moss')), at, direction, up, size * rng.uniform(0.7, 1.2), size * 0.24)


ivy([(-3.5, 6.6), (-3.75, 5.5), (-4.2, 4.6), (-4.6, 3.6), (-5.0, 2.6)], 15, 0.27, 0.22)
ivy([(-5.6, 6.4), (-6.0, 5.0), (-6.3, 3.9), (-6.2, 2.4)], 12, 0.28, 0.25)
ivy([(3.5, 6.5), (3.75, 5.6), (3.65, 4.7)], 8, 0.25)
ivy([(5.6, 6.6), (5.5, 5.4), (5.9, 4.2), (5.9, 2.8), (6.0, 1.6)], 16, 0.28, 0.25)
for x, y in ((-1.5, 3.56), (-1.25, 3.5), (-1.05, 3.57), (1.0, 3.57), (1.25, 3.52), (2.4, 3.56)):
    sprig(C, (x, y, 0.63), (0, -0.2, 1), 0.19, 6, 0.4)
# Turf along the brow: blades stand on top and hang over the cut.
for i in range(34):
    x = -5.6 + i * 0.34 + rng.uniform(-0.12, 0.12)
    hit, normal = front(x, brow(x) + rng.uniform(0.05, 0.4))
    grass(hit, (0, 1, 0.5), rng.uniform(0.3, 0.45), 5)
    if i % 2:
        grass(hit + Vector((0, -0.05, 0.02)), (0, -0.75, 0.7), 0.3, 4)
# Bushes and grass up the slope, thinning out where the bank becomes the mountain.
for x, y, size in ((-4.6, 7.0, 0.42), (-2.9, 7.5, 0.4), (-0.9, 7.2, 0.42), (0.7, 8.0, 0.45), (2.4, 7.3, 0.42), (3.7, 8.3, 0.45), (-3.9, 8.4, 0.45),
                   (-1.9, 8.7, 0.42), (6.2, 7.0, 0.45), (-6.4, 6.3, 0.45), (6.9, 4.9, 0.42), (-6.9, 4.4, 0.42), (6.9, 3.1, 0.42), (-6.9, 2.6, 0.42)):
    hit, normal = front(x, y)
    for _ in range(2):
        sprig(C, hit + Vector((rng.uniform(-0.25, 0.25), 0, 0.05)), normal + Vector((0, 0.9, 0.2)), size, 9, 1.0)
for _ in range(40):
    x, y = rng.uniform(-7.2, 7.2), rng.uniform(1.2, 9)
    if free(x, y, 0.3) and merging(x, y) > 0.12:
        hit, normal = front(x, y)
        grass(hit, normal + Vector((0, 1, 0)), 0.34)
# At the foot.
for x, z, size in ((-3.05, 1.0, 0.24), (-4.3, 0.95, 0.28), (-5.9, 1.0, 0.42), (-6.9, 0.7, 0.42), (5.9, 0.95, 0.42), (6.9, 0.8, 0.42),
                   (4.65, 0.95, 0.3), (3.35, 0.75, 0.26)):
    sprig(C, (x, 0, z), (0, 1, 0.15), size * 1.25, 10, 1.1)
for _ in range(26):
    x, z = rng.choice((-1, 1)) * rng.uniform(2.8, 7.4), rng.uniform(0.75, 2.2)
    grass((x, 0, z), (0, 1, 0), 0.24)


# --- Checks ------------------------------------------------------------------------------------
def crossing(lo, hi, frame=Matrix.Identity(4), skip=(LEFT, RIGHT)):
    """Materials with geometry crossing a volume the game needs free."""
    lo, hi = Vector(lo), Vector(hi)
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.transform(tmp, matrix=frame @ Matrix.LocRotScale((lo + hi) / 2, None, hi - lo), verts=tmp.verts)
    volume = BVHTree.FromBMesh(tmp)
    tmp.free()
    found = []
    for (root, mat), bm in parts.items():
        if root in skip:
            continue
        bm.verts.index_update()
        points = [v.co + ORIGINS[root] for v in bm.verts]
        tree = BVHTree.FromPolygons(points, [[v.index for v in f.verts] for f in bm.faces])
        if volume.overlap(tree) or any(all(lo[i] < p[i] < hi[i] for i in range(3)) for p in (frame.inverted() @ q for q in points)):
            found.append((root, mat))
    return found


def extent(root, axis):
    values = [v.co[axis] + ORIGINS[root][axis] for (r, _), bm in parts.items() if r == root for v in bm.verts]
    return min(values), max(values)


problems = {
    'mouth': crossing((-1.99, 0.06, -0.12), (1.99, 3.19, 0.7)),
    'notice': crossing((-4.24, 0.88, 0.601), (-2.96, 1.82, 1.4)),
}
for root, s in ((LEFT, 1), (RIGHT, -1)):  # the whole swing, up to 100 degrees
    lo, hi = sorted((s * 0.02, s * 1.98))
    for angle in range(0, 101, 5):
        swing = Matrix.Translation(ORIGINS[root]) @ Matrix.Rotation(math.radians(-s * angle), 4, 'Y')
        problems[root, angle] = crossing((lo, 0.085, -0.085), (hi, 3.17, 0.1), swing)
    # The leaf itself has to be inside the volume just checked (its handle stands a little proud).
    sizes = [extent(root, axis) for axis in range(3)]
    print(root, [tuple(round(v, 3) for v in size) for size in sizes])
problems = {place: found for place, found in problems.items() if found}
assert not problems, problems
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

SIZES = {root: [tuple(round(v, 2) for v in extent(root, axis)) for axis in range(3)] for root in ORIGINS}

# --- Export: turn to Blender axes, one node per root --------------------------------------------
TURN = Matrix.Rotation(math.pi / 2, 4, 'X')
roots, triangles = {}, {}
for mat in sheet:
    part(C, mat)
for (root, mat), bm in parts.items():
    if root not in roots:
        roots[root] = bpy.data.objects.new(root, None)
        roots[root].location = TURN @ ORIGINS[root]
        bpy.context.collection.objects.link(roots[root])
    bmesh.ops.transform(bm, matrix=TURN, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for corners in sheet.get(mat, ()) if root == C else ():
        bm.faces.new([bm.verts.new(TURN @ p) for p in corners])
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
