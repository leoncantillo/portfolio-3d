# blender -b --factory-startup --python-exit-code 1 --python tools/build_dock.py -- out.glb
# The dock: the contact point of the village, where boats arrive, looking out to open sea.
# Same conventions as build_cave.py: one object per material under a named root, materials
# carry only a name.
#
# Everything here is authored in game coordinates (x right, y up, z out to sea), origin on the
# shore where the planks start, and turned to Blender axes on export. The water is at
# y = -0.45 and the sea bed about y = -1.6.
#   Dock  everything that stays still, the mooring rope included
#   Boat  around its own origin at its waterline; the game bobs it
import math
import random
import sys

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

out = sys.argv[sys.argv.index('--') + 1]
rng = random.Random(31)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}

D, B = 'Dock', 'Boat'
WATER, TOP, DEEP = -0.45, 0.03, -1.9
ORIGINS = {D: Vector(), B: Vector((-5, WATER, 15))}

# Preview colours, close to the game's; distinct, or the optimiser would merge materials.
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


def sag(a, b, drop, steps=6):
    """Points of a rope hanging between a and b."""
    a, b = Vector(a), Vector(b)
    return [a.lerp(b, t) - Vector((0, drop * 4 * t * (1 - t), 0)) for t in (i / steps for i in range(steps + 1))]


# --- Deck ----------------------------------------------------------------------------------
def planks(z0, z1, half, count, joints=(0,)):
    """Boards across the deck. Tops stay level: the game walks on them; only the ends are uneven."""
    pitch = (z1 - z0) / count
    for i in range(count):
        # The first and last boards reach the exact limits of the deck.
        near = z0 + i * pitch + (0.012 if i else 0)
        far = z0 + (i + 1) * pitch - (0.012 if i < count - 1 else 0)
        joint = joints[i % len(joints)]
        ends = [-half + (rng.uniform(0, 0.07) if i % 3 else 0), half - (rng.uniform(0, 0.07) if i % 3 else 0)]
        for lo, hi in ((ends[0], joint - 0.01), (joint + 0.01, ends[1])) if joint else (ends,):
            box(D, rng.choice(('wood', 'wood', 'wood_light')), ((lo + hi) / 2, TOP - 0.04, (near + far) / 2),
                (hi - lo, 0.08, far - near))


planks(0, 13.3, 1.4, 42)
planks(13.3, 17.7, 3.2, 14, (-1.1, 1.1))
for x in (-1.1, 1.1):
    box(D, 'bark', (x, -0.15, 8.8), (0.16, 0.2, 17.6))
for x in (-3.05, 3.05):
    box(D, 'bark', (x, -0.15, 15.5), (0.16, 0.2, 4.3))


# --- Piles ---------------------------------------------------------------------------------
def pile(x, z, top, r=0.13, wraps=2):
    lean = Vector((rng.uniform(-0.03, 0.03), 0, rng.uniform(-0.03, 0.03)))
    rod(D, 'bark', Vector((x, DEEP, z)) + lean, (x, top, z), r * 1.08, r * 0.94, 8)
    rod(D, 'wood_light', (x, top - 0.01, z), (x, top + 0.025, z), r * 0.82, r * 0.7, 8)  # sawn end
    rod(D, 'moss', (x, WATER - 0.12, z), (x, WATER + 0.06 + rng.uniform(0, 0.06), z), r * 1.22, r * 1.08, 7)
    for i in range(wraps):
        ring(D, 'cream', (x, top - 0.16 - i * 0.055, z), r + 0.012, 0.03, 8,
             (rng.uniform(-0.08, 0.08), 1, rng.uniform(-0.08, 0.08)))


SIDE = 1.53
ROWS = (0.5, 3.15, 5.8, 8.45, 11.1)
for s in (-1, 1):
    heights = [rng.uniform(0.72, 0.98) for _ in ROWS]
    for z, top in zip(ROWS, heights):
        pile(s * SIDE, z, top)
    for i in range(len(ROWS) - 1):  # the handrail is a slack rope
        tube(D, 'cream', sag((s * SIDE, heights[i] - 0.21, ROWS[i]), (s * SIDE, heights[i + 1] - 0.21, ROWS[i + 1]), 0.2),
             0.022, 3)
    pile(s * 1.62, 17.8, 0.5)
    pile(s * 3.28, 17.55, 0.85, 0.15, 3)
    pile(s * 3.3, 15.45, TOP - 0.06, 0.14, 0)
for z in ROWS:
    box(D, 'bark', (0, -0.32, z), (3.3, 0.15, 0.15))
for z in (13.6, 15.45, 17.5):
    box(D, 'bark', (0, -0.32, z), (6.7, 0.15, 0.15))

# Old tyres keep the boat off the platform.
for z in (14.45, 16.5):
    ring(D, 'rubber', (-3.28, -0.2, z), 0.19, 0.075, 9, (1, 0, 0), 5)
    tube(D, 'cream', [(-3.25, -0.02, z), (-3.17, 0.05, z), (-3.0, 0.045, z)], 0.018, 4)


# --- Lamps: the two tall piles at the landward corners of the platform -------------------------
LAMP_X, LAMP_Z = 3.0, 13.62


def lantern(x, top, z):
    ring(D, 'metal', (x, top - 0.05, z), 0.05, 0.012, 6, (0, 0, 1))
    rod(D, 'metal', (x, top - 0.27, z), (x, top - 0.1, z), 0.21, 0.05, 6)
    rod(D, 'warm', (x, top - 0.58, z), (x, top - 0.27, z), 0.12, 0.14, 6)
    rod(D, 'metal', (x, top - 0.65, z), (x, top - 0.58, z), 0.18, 0.16, 6)
    for i in range(3):
        d = Vector((math.cos(math.tau * i / 3 + 0.5) * 0.155, 0, math.sin(math.tau * i / 3 + 0.5) * 0.155))
        rod(D, 'metal', Vector((x, top - 0.6, z)) + d, Vector((x, top - 0.25, z)) + d, 0.013, sides=4)


for s in (-1, 1):
    x = s * LAMP_X
    pile(x, LAMP_Z, 2.95, 0.12, 0)
    box(D, 'wood', (x - s * 0.3, 2.68, LAMP_Z), (0.85, 0.1, 0.1))
    rod(D, 'wood', (x, 2.25, LAMP_Z), (x - s * 0.42, 2.66, LAMP_Z), 0.04, sides=5)
    for i in range(3):
        ring(D, 'cream', (x, 2.6 + i * 0.07, LAMP_Z), 0.135, 0.03, 8)
    lantern(x - s * 0.58, 2.65, LAMP_Z)
    # Electric cable, curled around the post like a vine.
    tube(D, 'cable', [(x + math.cos(a) * 0.14, -0.28 + a * 0.145, LAMP_Z + math.sin(a) * 0.14)
                      for a in (i * math.tau / 8 for i in range(26))], 0.022, 3)
tube(D, 'cable', [(-LAMP_X, -0.28, LAMP_Z - 0.14), (-1.5, -0.3, 13.26), (0, -0.34, 13.24), (1.5, -0.3, 13.26),
                  (LAMP_X, -0.28, LAMP_Z - 0.14)], 0.02, 4)

# Solar panel on the right post, turned up and to whoever arrives, and the battery it charges.
SUN = Matrix.Translation((LAMP_X, 3.2, LAMP_Z)) @ Euler((math.radians(-52), 0, 0)).to_matrix().to_4x4()
rod(D, 'metal', (LAMP_X, 2.9, LAMP_Z), (LAMP_X, 3.2, LAMP_Z), 0.04, sides=6)
box(D, 'steel', (0, 0.05, 0), (1.06, 0.05, 0.7), frame=SUN)
box(D, 'screen', (0, 0.075, 0), (0.98, 0.03, 0.62), frame=SUN)
for x in (-0.245, 0, 0.245):
    box(D, 'steel', (x, 0.09, 0), (0.014, 0.01, 0.62), frame=SUN)
box(D, 'steel', (0, 0.09, 0), (0.98, 0.01, 0.014), frame=SUN)
box(D, 'metal', (LAMP_X, 1.25, LAMP_Z - 0.2), (0.34, 0.46, 0.2), bevel=0.02)
box(D, 'screen', (LAMP_X, 1.22, LAMP_Z - 0.305), (0.24, 0.3, 0.02))
for i in range(4):
    box(D, 'glow' if i < 3 else 'metal', (LAMP_X, 1.12 + i * 0.065, LAMP_Z - 0.318), (0.16, 0.04, 0.012))
for s, mat in ((-1, 'brick'), (1, 'brass')):
    rod(D, mat, (LAMP_X + s * 0.09, 1.47, LAMP_Z - 0.2), (LAMP_X + s * 0.09, 1.54, LAMP_Z - 0.2), 0.03, sides=6)

# Lifebuoy on the left post.
for i in range(8):
    a = [math.tau * (i + k / 2) / 8 for k in range(3)]
    tube(D, 'brick' if i % 2 else 'chalk',
         [(-LAMP_X + math.cos(t) * 0.25, 1.35 + math.sin(t) * 0.25, LAMP_Z - 0.2) for t in a], 0.07, 5)
rod(D, 'metal', (-LAMP_X, 1.53, LAMP_Z), (-LAMP_X, 1.53, LAMP_Z - 0.24), 0.02, sides=5)

# --- Signal mast: the village's link to the outside world ---------------------------------------
MX, MZ = 2.85, 15.0
rod(D, 'metal', (MX, TOP, MZ), (MX, TOP + 0.08, MZ), 0.22, 0.18, 8)
rod(D, 'bark', (MX, TOP, MZ), (MX, 2.75, MZ), 0.085, 0.07, 7)
rod(D, 'steel', (MX, 2.2, MZ + 0.09), (MX, 4.7, MZ + 0.09), 0.035, 0.022, 6)
for y in (2.3, 2.6):
    ring(D, 'brass', (MX, y, MZ + 0.045), 0.125, 0.022, 8)
for i, y in enumerate((3.75, 4.0, 4.25)):
    rod(D, 'steel', (MX - 0.42 + i * 0.09, y, MZ + 0.09), (MX + 0.42 - i * 0.09, y, MZ + 0.09), 0.014, sides=4)
rod(D, 'metal', (MX, 4.66, MZ + 0.09), (MX, 4.73, MZ + 0.09), 0.08, sides=8)
rod(D, 'glow', (MX, 4.73, MZ + 0.09), (MX, 4.83, MZ + 0.09), 0.065, 0.075, 8)
rod(D, 'glow', (MX, 4.83, MZ + 0.09), (MX, 4.89, MZ + 0.09), 0.075, 0.03, 8)
# The dish looks over the sea.
neck, aim = Vector((MX, 3.2, MZ + 0.16)), Vector((-0.45, 0.45, 0.8)).normalized()
side = aim.orthogonal().normalized()
other = aim.cross(side)
dish = bmesh.new()  # a shallow closed bowl
bowl = [[dish.verts.new(neck + aim * depth + (side * math.cos(a) + other * math.sin(a)) * r)
         for a in (math.tau * k / 12 for k in range(12))]
        for depth, r in ((0.02, 0.08), (0.08, 0.28), (0.2, 0.46), (0.215, 0.44), (0.11, 0.26), (0.06, 0.07))]
for a, b in zip(bowl, bowl[1:]):
    for k in range(12):
        dish.faces.new((a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]))
dish.faces.new(bowl[0])
dish.faces.new(bowl[-1])
merge(D, 'cream', dish)
rod(D, 'metal', neck - aim * 0.1, neck + aim * 0.07, 0.07, sides=6)
rod(D, 'metal', neck + aim * 0.05, neck + aim * 0.42, 0.014, sides=4)
rod(D, 'glow', neck + aim * 0.4, neck + aim * 0.48, 0.04, sides=6)
# Radio box, facing the walkway.
box(D, 'cream', (MX - 0.17, 1.35, MZ), (0.2, 0.5, 0.36), bevel=0.025)
box(D, 'screen', (MX - 0.275, 1.45, MZ), (0.02, 0.18, 0.26))
for i, h in enumerate((0.04, 0.1, 0.07, 0.13)):  # signal bars
    box(D, 'glow', (MX - 0.288, 1.38 + h / 2, MZ + 0.08 - i * 0.055), (0.01, h, 0.03))
for dz, mat in ((-0.08, 'brass'), (0.06, 'brick')):
    rod(D, mat, (MX - 0.26, 1.22, MZ + dz), (MX - 0.31, 1.22, MZ + dz), 0.035, sides=7)
tube(D, 'cable', [(MX + math.cos(a) * 0.1, 0.05 + a * 0.17, MZ + math.sin(a) * 0.1)
                  for a in (i * math.tau / 7 for i in range(18))] + [(MX, 2.95, MZ + 0.05), neck - aim * 0.08], 0.02, 3)
for i in range(9):  # and a real vine beside it
    a, y = i * 2.4, 0.15 + i * 0.22
    d = Vector((math.cos(a), 0.5, math.sin(a)))
    leaf(D, 'leaf' if i % 3 else 'moss', (MX + d.x * 0.07, y, MZ + d.z * 0.07), d, (0, 1, 0), 0.2, 0.14)

# --- Mailbox for electronic mail: wooden, with a screen for a door -------------------------------
MAIL = Matrix.Translation((2.05, 0, 14.15)) @ Euler((0, math.pi + 0.4, 0)).to_matrix().to_4x4()  # its front is +z


def mail(mat, at, size, rot=(0, 0, 0), bevel=0.0):
    box(D, mat, at, size, rot, bevel, MAIL)


mail('bark', (0, 0.55, 0), (0.13, 1.06, 0.13))
mail('metal', (0, TOP + 0.03, 0), (0.3, 0.06, 0.3))
mail('bark', (0, 1.04, 0), (0.42, 0.07, 0.5))
mail('wood', (0, 1.24, 0), (0.5, 0.36, 0.6))
lid = []  # arched roof
for z in (-0.35, 0.37):
    lid += [MAIL @ Vector((math.cos(a) * 0.29, 1.41 + math.sin(a) * 0.23, z)) for a in (math.pi * k / 6 for k in range(7))]
hull(D, 'roof', lid)
mail('metal', (0, 1.25, 0.3), (0.44, 0.31, 0.03), bevel=0.01)
mail('screen', (0, 1.25, 0.315), (0.38, 0.25, 0.02))
for y in (1.17, 1.33):  # an envelope drawn in light
    mail('glow', (0, y, 0.328), (0.24, 0.015, 0.01))
for s in (-1, 1):
    mail('glow', (s * 0.1125, 1.25, 0.328), (0.015, 0.16, 0.01))
    mail('glow', (s * 0.056, 1.288, 0.328), (0.13, 0.015, 0.01), (0, 0, s * 0.6))
mail('brass', (0, 1.49, 0.375), (0.22, 0.05, 0.02))  # slot for the other kind of letters
mail('coal', (0, 1.49, 0.386), (0.17, 0.018, 0.01))
mail('brick', (0.285, 1.42, -0.02), (0.03, 0.34, 0.05))  # flag up: there is mail
mail('brick', (0.285, 1.55, 0.06), (0.03, 0.1, 0.2))
rod(D, 'steel', MAIL @ Vector((-0.14, 1.55, -0.2)), MAIL @ Vector((-0.2, 2.0, -0.24)), 0.012, sides=4)
rod(D, 'glow', MAIL @ Vector((-0.2, 1.98, -0.24)), MAIL @ Vector((-0.207, 2.05, -0.245)), 0.032, sides=6)
tube(D, 'cable', [MAIL @ Vector(p) for p in ((0, 1.12, -0.28), (0, 0.98, -0.34), (0.02, 0.75, -0.14),
                                              (0.06, 0.4, -0.085), (0.02, 0.1, -0.09), (0, -0.02, -0.1))], 0.018, 4)

# --- Mooring ------------------------------------------------------------------------------------
BOLLARD = Vector((-2.8, TOP, 15.6))
rod(D, 'metal', BOLLARD, BOLLARD + Vector((0, 0.05, 0)), 0.22, 0.2, 10)
rod(D, 'metal', BOLLARD + Vector((0, 0.05, 0)), BOLLARD + Vector((0, 0.36, 0)), 0.12, 0.1, 10)
rod(D, 'metal', BOLLARD + Vector((0, 0.34, 0)), BOLLARD + Vector((0, 0.45, 0)), 0.17, 0.13, 10)
for i in range(4):
    ring(D, 'cream', BOLLARD + Vector((0, 0.1 + i * 0.05, 0)), 0.14, 0.031, 8, (0.06 * (-1) ** i, 1, 0))

coil = []
for i in range(32):
    a, turn = math.tau * i / 8, i / 8
    coil.append((-2.25 + math.cos(a) * (0.34 - 0.03 * turn), TOP + 0.035 + 0.045 * turn, 16.35 + math.sin(a) * (0.34 - 0.03 * turn)))
tube(D, 'cream', coil + [(-1.95, TOP + 0.1, 16.1), (-1.85, TOP + 0.035, 15.9), (-1.95, TOP + 0.03, 15.65)], 0.034, 4)


# --- Cargo --------------------------------------------------------------------------------------
def crate(x, z, size, turn, label=False):
    frame = Matrix.Translation((x, TOP, z)) @ Euler((0, turn, 0)).to_matrix().to_4x4()
    h = size / 2
    box(D, 'wood', (0, h, 0), (size * 0.92, size * 0.96, size * 0.92), frame=frame)
    for s in (-1, 1):
        for y in (0.07, size - 0.07):
            box(D, 'wood_light', (0, y, s * h * 0.94), (size, 0.1, 0.05), frame=frame)
            box(D, 'wood_light', (s * h * 0.94, y, 0), (0.05, 0.1, size * 0.9), frame=frame)
        for t in (-1, 1):
            box(D, 'wood_light', (s * (h - 0.05), h, t * h * 0.93), (0.08, size * 0.8, 0.04), frame=frame)
    if label:  # a chip stamped on the side: parts from overseas
        box(D, 'screen', (0, h, -h * 0.94), (0.2, 0.2, 0.03), frame=frame)
        box(D, 'brass', (0, h, -h * 0.97), (0.1, 0.1, 0.03), frame=frame)
        for i in (-1, 0, 1):
            box(D, 'brass', (i * 0.06, h, -h * 0.94), (0.02, 0.27, 0.02), frame=frame)
            box(D, 'brass', (0, h + i * 0.06, -h * 0.94), (0.27, 0.02, 0.02), frame=frame)
    return frame


crate(-2.7, 17.1, 0.64, 0.12, True)
frame = crate(-1.98, 17.28, 0.4, -0.25)
for i in range(11):  # a crate of seedlings
    a = i * 2.4
    d = Vector((math.cos(a), 0.9 + 0.5 * (i % 3), math.sin(a)))
    leaf(D, 'leaf' if i % 3 else 'moss', frame @ Vector((d.x * 0.08, 0.38, d.z * 0.08)), d, (0, 1, 0), 0.32, 0.17)

bx, bz = -2.72, 14.5
rod(D, 'wood', (bx, TOP, bz), (bx, 0.43, bz), 0.25, 0.31, 10)
rod(D, 'wood', (bx, 0.43, bz), (bx, 0.83, bz), 0.31, 0.25, 10)
rod(D, 'wood_light', (bx, 0.8, bz), (bx, 0.845, bz), 0.215, sides=10)
for y, r in ((0.13, 0.27), (0.33, 0.3), (0.53, 0.3), (0.73, 0.27)):
    rod(D, 'metal', (bx, y - 0.025, bz), (bx, y + 0.025, bz), r + 0.012, sides=10)


# --- Boat: in its own coordinates, y = 0 at the waterline, bow out to sea -------------------------
def beam(t):
    """Half width at t, from the transom (0) to the stem (1)."""
    return 0.03 + 0.75 * (1 - max(0, (t - 0.42) / 0.58) ** 2.2) * (1 - 0.35 * max(0, (0.42 - t) / 0.42) ** 2)


def sheer(t):
    return 0.42 + 0.34 * max(0, (t - 0.35) / 0.65) ** 2 + 0.07 * max(0, 0.35 - t)


def along(t):
    return -1.85 + 3.9 * t


FLOOR = 0.1  # above the water, or the sea would show inside
stations = [i / 10 for i in range(11)]
shell = bmesh.new()
rings = []
for t in stations:
    b, top, z = beam(t), sheer(t), along(t)
    keel = -0.3 + 0.2 * max(0, (t - 0.6) / 0.4) ** 2
    inner = max(b - 0.06, 0.008)
    half = [(b, top), (b * 0.97, 0.12), (b * 0.68, keel * 0.6)]
    inside = [(inner * 0.8, FLOOR), (inner * 0.97, 0.2), (inner, top)]
    outline = half + [(0, keel)] + [(-x, y) for x, y in half[::-1]]
    outline += [(-x, y) for x, y in inside[::-1]] + inside
    rings.append([shell.verts.new((x, y, z)) for x, y in outline])
n = len(rings[0])
for a, b in zip(rings, rings[1:]):
    for k in range(n):
        shell.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
caps = [shell.faces.new(rings[0]), shell.faces.new(rings[-1])]
bmesh.ops.triangulate(shell, faces=caps)
merge(B, 'roof', shell)
t0 = beam(0)
hull(B, 'wood', [(s * x, y, z) for s in (-1, 1) for z in (-1.9, -1.82)
                 for x, y in ((t0, sheer(0) + 0.03), (t0 * 0.97, 0.12), (t0 * 0.68, -0.18), (0, -0.3))])
for s in (-1, 1):
    tube(B, 'wood_light', [(s * (beam(t) - 0.02), sheer(t) + 0.01, along(t)) for t in stations], 0.05, 5)
    tube(B, 'cream', [(s * (beam(t) + 0.005), sheer(t) * 0.68, along(t)) for t in stations], 0.028, 4)
rod(B, 'bark', (0, -0.2, 1.98), (0, 0.9, 2.14), 0.06, 0.05, 6)  # stem
box(B, 'bark', (0, -0.29, -0.15), (0.07, 0.14, 3.2))  # keel
for x in (-0.36, -0.12, 0.12, 0.36):
    box(B, 'wood', (x, FLOOR + 0.015, -0.45), (0.21, 0.04, 2.3))
for z, w in ((-1.35, 0.62), (-0.35, 0.72), (0.72, 0.66)):
    box(B, 'wood_light', (0, 0.33, z), (w * 2, 0.05, 0.26))

MAST = 0.72
rod(B, 'wood', (0, FLOOR, MAST), (0, 3.25, MAST), 0.06, 0.04, 7)
rod(B, 'brass', (0, 3.24, MAST), (0, 3.31, MAST), 0.055, sides=7)
hull(B, 'brick', [(s * 0.012, y, z) for s in (-1, 1) for y, z in ((3.2, MAST - 0.03), (2.94, MAST - 0.03), (3.07, MAST - 0.5))])
rod(B, 'wood', (0, 1.22, MAST), (0, 1.3, -1.6), 0.04, 0.03, 6)
# The sail, rolled on the boom and tied.
SAIL = [(0.6, 0.06), (0.4, 0.15), (0.1, 0.17), (-0.2, 0.145), (-0.5, 0.155), (-0.85, 0.12), (-1.2, 0.11), (-1.5, 0.05)]
roll = bmesh.new()
rings = [[roll.verts.new((math.cos(a) * r * 0.85, 1.27 + 0.035 * (MAST - z) + r * 0.75 + math.sin(a) * r, z))
          for a in (math.tau * k / 7 + i * 0.3 for k in range(7))] for i, (z, r) in enumerate(SAIL)]
for a, b in zip(rings, rings[1:]):
    for k in range(7):
        roll.faces.new((a[k], a[(k + 1) % 7], b[(k + 1) % 7], b[k]))
roll.faces.new(rings[0])
roll.faces.new(rings[-1])
merge(B, 'cream', roll)
for z, r in ((0.25, 0.165), (-0.2, 0.15), (-0.68, 0.14), (-1.2, 0.115)):
    ring(B, 'bark', (0, 1.27 + 0.035 * (MAST - z) + r * 0.72, z), r + 0.01, 0.018, 8, (0, 0, 1))
for end in ((0, sheer(1) + 0.08, 2.1), (0.68, sheer(0.5), 0.35), (-0.68, sheer(0.5), 0.35), (0, 1.32, -1.55)):
    rod(B, 'chalk', (0, 3.15, MAST), end, 0.01, sides=3)

# An electric outboard, built in the village.
box(B, 'metal', (0, 0.58, -1.98), (0.24, 0.28, 0.32), bevel=0.04)
box(B, 'glow', (0, 0.62, -2.145), (0.14, 0.035, 0.015))
rod(B, 'steel', (0, -0.42, -2.0), (0, 0.46, -2.0), 0.035, sides=6)
rod(B, 'metal', (0, -0.42, -2.12), (0, -0.42, -1.88), 0.06, 0.04, 6)
rod(B, 'rubber', (0, 0.64, -1.84), (0.08, 0.7, -1.45), 0.022, sides=5)
# Oars resting on the benches, and the cleat the rope is tied to.
for x, dz in ((-0.34, 0), (-0.44, 0.12)):
    rod(B, 'wood_light', (x, 0.385, -1.3 + dz), (x, 0.385, 0.85 + dz), 0.022, sides=5)
    box(B, 'wood_light', (x, 0.385, 0.95 + dz), (0.11, 0.025, 0.42))
CLEAT = Vector((beam(0.72) - 0.01, sheer(0.72) + 0.07, along(0.72)))
rod(B, 'metal', CLEAT - Vector((0, 0.05, 0.13)), CLEAT - Vector((0, 0.05, -0.13)), 0.03, sides=6)
for dz in (-0.03, 0.03):
    ring(B, 'cream', CLEAT + Vector((0, -0.04, dz)), 0.055, 0.03, 7, (0, 0, 1))

# The rope belongs to the dock. Its end sinks into the knot on the cleat, which hides the bobbing.
MOORING = [BOLLARD + Vector((-0.12, 0.2, 0.06))] + sag(BOLLARD + Vector((-0.2, 0.2, 0.08)), ORIGINS[B] + CLEAT + Vector((0, -0.03, 0)), 0.05, 8)
tube(D, 'cream', MOORING, 0.027, 5)


# --- Checks ------------------------------------------------------------------------------------
def crossing(lo, hi, frame=Matrix.Identity(4), skip=()):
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
    'walk': crossing((-1.199, TOP + 0.005, 0), (1.199, 3.5, 18.5)),
    'board': crossing((1.25, TOP + 0.005, 15.6), (3.1, 2.8, 17.4)),
    'boat against dock': crossing((-3.9, -3, 12), (4, 6, 19), skip=(D,)),
    'wet boat floor': crossing((-0.2, -0.05, -1.2), (0.2, 0.05, 0.9), Matrix.Translation(ORIGINS[B]), (D,)),
}
problems = {place: found for place, found in problems.items() if found}
assert not problems, problems
assert set(mat for _, mat in parts) <= set(COLORS)
assert all(p.y > TOP + 0.05 for p in MOORING if p.x > -3.3), 'the rope cuts the deck'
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
