# blender -b --factory-startup --python tools/build_plaza.py -- out.glb
# Low poly props, one object per material under a named root. Materials carry only a
# name: the game swaps each for its shared toon material.
import math
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
rng = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}


def material(name):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        # A distinct colour per name, or the optimiser merges them all into one.
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        hue = random.Random(name)
        bsdf.inputs['Base Color'].default_value = (hue.random(), hue.random(), hue.random(), 1)
    return mat


def part(root, name):
    """bmesh collecting the geometry of one material of one prop."""
    return parts.setdefault((root, name), bmesh.new())


def place(bm, verts, at, rot=(0, 0, 0), size=(1, 1, 1)):
    matrix = Matrix.LocRotScale(Vector(at), __import__('mathutils').Euler(rot), Vector(size))
    bmesh.ops.transform(bm, matrix=matrix, verts=verts)


def box(root, mat, at, size, rot=(0, 0, 0), bevel=0.02):
    bm = part(root, mat)
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    if bevel:
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect='EDGES')
    place(tmp, tmp.verts, at, rot)
    merge(bm, tmp)


def merge(bm, tmp):
    mesh = bpy.data.meshes.new('tmp')
    tmp.to_mesh(mesh)
    tmp.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def cone(root, mat, at, r1, r2, height, sides=8, rot=(0, 0, 0), caps=True):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=caps, segments=sides, radius1=r1, radius2=r2, depth=height)
    place(tmp, tmp.verts, at, rot)
    merge(part(root, mat), tmp)


def blob(root, mat, at, radius, jitter=0.18, subdivisions=2, size=(1, 1, 1)):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=radius)
    for v in tmp.verts:
        v.co *= 1 + rng.uniform(-jitter, jitter)
    place(tmp, tmp.verts, at, (rng.random(), rng.random(), rng.random()), size)
    merge(part(root, mat), tmp)


def tube(root, mat, points, radii, sides=6):
    """Tapered tube through the points: trunks, roots and cables."""
    bm = part(root, mat)
    points = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(points):
        along = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        side = along.orthogonal().normalized()
        other = along.cross(side)
        r = radii[0] + (radii[1] - radii[0]) * i / (len(points) - 1)
        rings.append([bm.verts.new(p + (side * math.cos(a) + other * math.sin(a)) * r)
                      for a in (math.tau * k / sides for k in range(sides))])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rings[-1])


def leaves(root, center, radius, count, blob_radius, mats=('leaf', 'leaf_dark', 'leaf_light')):
    for i in range(count):
        a = i * 2.39996
        h = 1 - 2 * (i + 0.5) / count
        r = math.sqrt(1 - h * h)
        at = (center[0] + math.cos(a) * r * radius, center[1] + math.sin(a) * r * radius,
              center[2] + h * radius * 0.55)
        mat = mats[2] if h > 0.45 else mats[1] if h < -0.25 else mats[0]
        blob(root, mat, at, blob_radius * rng.uniform(0.8, 1.2), size=(1, 1, 0.8))


# Great tree: twisted trunk, roots that are also cables, a bird house turned router.
T = 'GreatTree'
tube(T, 'bark', [(0, 0, -0.2), (0.05, 0, 1.2), (-0.12, 0.1, 2.6), (0.1, 0, 4), (0, -0.1, 5.4)], (0.95, 0.45), 9)
for i in range(7):
    a = i * math.tau / 7 + 0.3
    c, s = math.cos(a), math.sin(a)
    tube(T, 'bark', [(c * 0.5, s * 0.5, 0.9), (c * 1.15, s * 1.15, 0.2), (c * 1.8, s * 1.8, 0.02),
                     (c * 2.3 - s * 0.25, s * 2.3 + c * 0.25, -0.1)], (0.3, 0.04))
for i in range(4):
    a = i * math.tau / 4 + 0.9
    c, s = math.cos(a), math.sin(a)
    end = (c * 2.2, s * 2.2, 5.6 + rng.uniform(-0.3, 0.5))
    tube(T, 'bark', [(0, 0, 3.7), (c * 0.9, s * 0.9, 4.8), end], (0.3, 0.1))
    leaves(T + 'Crown', end, 1.1, 9, 0.75)
leaves(T + 'Crown', (0, 0, 6.6), 2.0, 26, 0.95)
for k in range(3):
    pts = [(math.cos(k * 2.1 + i * 0.75) * (1.0 - i * 0.06), math.sin(k * 2.1 + i * 0.75) * (1.0 - i * 0.06),
            0.05 + i * 0.5) for i in range(9)]
    tube(T, 'cable', pts, (0.07, 0.07), 6)
    for i in (2, 5):
        cone(T, 'metal', pts[i], 0.12, 0.12, 0.09, 8)
# Junction box at the foot of the trunk, inside its collision circle.
box(T, 'metal', (0.55, -1.05, 0.45), (0.56, 0.3, 0.7), bevel=0.05)
box(T, 'screen', (0.55, -1.215, 0.5), (0.4, 0.03, 0.46), bevel=0)
for i, x in enumerate((0.42, 0.55, 0.68)):
    cone(T, 'brass', (x, -1.25, 0.34), 0.045, 0.045, 0.09, 8, rot=(math.pi / 2, 0, 0))
    tube(T, 'cable', [(x, -1.27, 0.34), (x, -1.34, 0.18), (x + (i - 1) * 0.16, -1.22, -0.05)], (0.035, 0.035), 5)
box(T, 'glow', (0.45, -1.235, 0.66), (0.06, 0.02, 0.06), bevel=0)
# Router: pale case, two antennas, a row of ports and status lights.
box(T, 'cream', (0, -0.9, 2.1), (1.05, 0.34, 0.46), bevel=0.06)
box(T, 'screen', (0, -1.075, 2.0), (0.92, 0.03, 0.17), bevel=0)
for i in range(5):
    box(T, 'brass', (-0.32 + i * 0.16, -1.095, 2.0), (0.09, 0.02, 0.08), bevel=0)
for i in range(4):
    box(T, 'warm' if i == 3 else 'glow', (-0.3 + i * 0.13, -1.08, 2.22), (0.06, 0.02, 0.06), bevel=0)
for side in (-1, 1):
    tube(T, 'screen', [(side * 0.42, -0.9, 2.3), (side * 0.66, -0.92, 3.05)], (0.05, 0.035), 6)
    cone(T, 'screen', (side * 0.45, -0.9, 2.37), 0.085, 0.075, 0.14, 8)

# Fountain: stone basin and two tiers; the idea floating on top gives the tips.
F = 'Fountain'
for i in range(12):
    a = i * math.tau / 12
    box(F, 'stone' if i % 2 else 'stone_dark', (math.cos(a) * 1.45, math.sin(a) * 1.45, 0.27),
        (0.46, 0.8, 0.55), rot=(0, 0, a), bevel=0.07)
cone(F, 'stone_dark', (0, 0, 0.08), 1.45, 1.45, 0.16, 12)
cone(F, 'water', (0, 0, 0.36), 1.3, 1.3, 0.04, 24)
cone(F, 'stone', (0, 0, 0.75), 0.34, 0.22, 1.1, 8)
cone(F, 'stone', (0, 0, 1.38), 0.25, 0.75, 0.25, 10)
cone(F, 'water', (0, 0, 1.53), 0.66, 0.66, 0.03, 20)
cone(F, 'stone', (0, 0, 1.75), 0.13, 0.1, 0.45, 6)
for _ in range(15):
    rng.random()  # what the old crystal drew, so rocks, bushes and trees keep their shapes
G = 'Turbine'  # the settings gear, built around its own axle; the game places and spins it
cone(G, 'metal', (0, 0, 0), 0.13, 0.13, 0.2, 10, rot=(math.pi / 2, 0, 0))
cone(G, 'brass', (0, 0, 0), 0.4, 0.4, 0.09, 20, rot=(math.pi / 2, 0, 0))
for i in range(10):
    a = i * math.tau / 10
    box(G, 'brass', (math.cos(a) * 0.43, 0, math.sin(a) * 0.43), (0.14, 0.09, 0.15), rot=(0, -a, 0), bevel=0.015)
for i in range(5):
    a = i * math.tau / 5
    cone(G, 'metal', (math.cos(a) * 0.24, 0, math.sin(a) * 0.24), 0.08, 0.08, 0.11, 10, rot=(math.pi / 2, 0, 0))
I = 'Idea'  # a light bulb sprouting two leaves, around its own centre; it floats over the fountain
GLASS = ((-0.13, 0.09), (-0.06, 0.12), (0.02, 0.19), (0.11, 0.22), (0.2, 0.19), (0.27, 0.11), (0.3, 0.01))
for (z0, r0), (z1, r1) in zip(GLASS, GLASS[1:]):
    cone(I, 'glow', (0, 0, (z0 + z1) / 2), r0, r1, z1 - z0, 10, caps=False)
for i in range(3):  # screw thread
    cone(I, 'brass', (0, 0, -0.145 - i * 0.045), 0.105 - i * 0.008, 0.09 - i * 0.008, 0.045, 10)
cone(I, 'metal', (0, 0, -0.275), 0.03, 0.07, 0.05, 8)
# A brass filament standing out of the glass on both faces, or the flat glass would hide it.
for side in (-1, 1):
    tube(I, 'brass', [(x, side * y, z) for x, y, z in (
        (-0.05, 0.13, -0.03), (-0.09, 0.19, 0.08), (-0.045, 0.215, 0.14), (0, 0.21, 0.06),
        (0.045, 0.215, 0.14), (0.09, 0.19, 0.08), (0.05, 0.13, -0.03))], (0.014, 0.014), 5)
for side, mat in ((-1, 'leaf'), (1, 'leaf_light')):
    tube(I, mat, [(side * 0.08, 0, -0.15), (side * 0.15, 0, -0.13)], (0.014, 0.012), 5)
    box(I, mat, (side * 0.21, 0, -0.085), (0.19, 0.1, 0.025), rot=(0, -side * 0.6, 0), bevel=0.012)

B = 'Bench'
for i in range(3):
    box(B, 'wood' if i != 1 else 'wood_light', (0, -0.2 + i * 0.2, 0.48), (1.7, 0.17, 0.07))
for i in range(2):
    box(B, 'wood', (0, 0.34, 0.76 + i * 0.22), (1.7, 0.07, 0.17), rot=(-0.14, 0, 0))
for x in (-0.68, 0.68):
    box(B, 'bark', (x, 0, 0.23), (0.14, 0.55, 0.46), bevel=0.04)
    box(B, 'bark', (x, 0.36, 0.72), (0.1, 0.09, 0.75), rot=(-0.14, 0, 0))

L = 'Lantern'
tube(L, 'bark', [(0, 0, -0.1), (0.02, 0, 0.8), (-0.03, 0, 1.6), (0.05, 0, 2.05), (0.34, 0, 2.2)], (0.09, 0.045))
box(L, 'metal', (0.34, 0, 2.1), (0.03, 0.03, 0.18), bevel=0)
cone(L, 'roof', (0.34, 0, 2.02), 0.24, 0.04, 0.16, 6)
cone(L, 'warm', (0.34, 0, 1.83), 0.11, 0.15, 0.24, 6)
cone(L, 'metal', (0.34, 0, 1.69), 0.08, 0.12, 0.05, 6)
box(L, 'metal', (0.04, 0, 2.2), (0.06, 0.06, 0.3), bevel=0)
box(L, 'metal', (0.02, 0, 2.38), (0.66, 0.5, 0.04), rot=(0.55, 0, 0), bevel=0.01)
box(L, 'screen', (0.02, -0.014, 2.403), (0.58, 0.42, 0.02), rot=(0.55, 0, 0), bevel=0)
box(L, 'metal', (0.02, -0.021, 2.415), (0.03, 0.42, 0.012), rot=(0.55, 0, 0), bevel=0)
tube(L, 'cable', [(0.09, 0, 0.72), (-0.11, 0.02, 1.0), (0.06, -0.08, 1.5), (0.07, 0.02, 2.05)], (0.012, 0.012), 4)
# The battery the panel charges: at the foot of the post, on the lamp's side so it shows from the path.
box(L, 'metal', (0.33, 0, 0), (0.46, 0.62, 0.16), bevel=0.02)
box(L, 'screen', (0.33, 0, 0.25), (0.34, 0.5, 0.34), bevel=0.02)
box(L, 'metal', (0.33, 0, 0.44), (0.37, 0.53, 0.06), bevel=0.015)
for side, mat in ((-1, 'roof'), (1, 'metal')):
    y = side * 0.15
    cone(L, mat, (0.33, y, 0.5), 0.045, 0.04, 0.09, 8)
    box(L, mat, (0.505, side * 0.17, 0.35), (0.016, 0.085, 0.025), bevel=0)  # minus, and the bar of the plus
    tube(L, 'cable', [(0.33, y, 0.54), (0.27, y * 0.9, 0.66), (0.15, y * 0.4, 0.7), (0.06, 0, 0.72)], (0.016, 0.016), 5)
box(L, 'roof', (0.505, -0.17, 0.35), (0.016, 0.025, 0.085), bevel=0)
for i in range(4):  # charge level
    box(L, 'glow', (0.505, -0.12 + i * 0.08, 0.2), (0.016, 0.055, 0.1), bevel=0)

S = 'Signpost'
tube(S, 'bark', [(0, 0, -0.1), (0.02, 0, 1.3), (0, 0, 2.55)], (0.11, 0.07), 7)
tube(S, 'metal', [(0, 0, 2.5), (0, 0, 3.0)], (0.035, 0.035), 6)
W = 'Anemometer'  # spins in the game
cone(W, 'metal', (0, 0, 0), 0.08, 0.08, 0.1, 8)
for i in range(3):
    a = i * math.tau / 3
    end = (math.cos(a) * 0.42, math.sin(a) * 0.42, 0)
    tube(W, 'metal', [(0, 0, 0), end], (0.022, 0.022), 5)
    cone(W, 'brass', end, 0.13, 0.02, 0.17, 9, rot=(math.pi / 2, 0, a))
for i in range(5):
    a = i * math.tau / 5
    blob(S, 'stone_dark', (math.cos(a) * 0.22, math.sin(a) * 0.22, 0.03), 0.12, subdivisions=1)

K = 'Kiosk'
box(K, 'stone_dark', (0, 0, 0.1), (1.9, 1.5, 0.22), bevel=0.06)
box(K, 'wood', (0, 0.1, 0.62), (1.6, 0.9, 0.85), bevel=0.05)
for i in range(7):
    box(K, 'wood_light', (-0.66 + i * 0.22, -0.37, 0.62), (0.18, 0.05, 0.8))
box(K, 'bark', (0, -0.1, 1.09), (1.85, 1.25, 0.1), bevel=0.03)
for x in (-0.82, 0.82):
    box(K, 'bark', (x, -0.55, 1.55), (0.1, 0.1, 0.95))
    box(K, 'bark', (x, 0.5, 1.6), (0.12, 0.12, 1.1))
for side in (-1, 1):
    for i in range(5):
        box(K, 'roof' if i % 2 else 'roof_dark', (-0.8 + i * 0.4, side * 0.4, 2.3),
            (0.39, 0.95, 0.09), rot=(-side * 0.48, 0, 0))
box(K, 'bark', (0, 0, 2.54), (2.1, 0.14, 0.12))
TILT = 0.15


def on_screen(mat, dx, dz, width, height, lift):
    """A flat piece of the interface, dx and dz from the centre of the tilted screen."""
    y = -0.2 - (0.05 + lift) * math.cos(TILT) + dz * math.sin(TILT)
    z = 1.53 - (0.05 + lift) * math.sin(TILT) + dz * math.cos(TILT)
    box(K, mat, (-0.1 + dx, y, z), (width, 0.012, height), rot=(-TILT, 0, 0), bevel=0)


box(K, 'metal', (-0.1, -0.2, 1.53), (0.9, 0.09, 0.64), rot=(-TILT, 0, 0), bevel=0.04)
box(K, 'metal', (-0.1, -0.17, 1.2), (0.16, 0.1, 0.14), bevel=0.02)
on_screen('screen', 0, 0, 0.8, 0.54, 0)
on_screen('cream', -0.12, -0.02, 0.48, 0.4, 0.008)
on_screen('brass', -0.12, 0.15, 0.48, 0.07, 0.016)
for i, width in enumerate((0.34, 0.26, 0.38, 0.2)):
    on_screen('screen', -0.17 + (width - 0.34) / 2, 0.06 - i * 0.07, width, 0.028, 0.016)
for i in range(3):
    on_screen('glow', 0.27, 0.15 - i * 0.13, 0.15, 0.08, 0.008)
box(K, 'screen', (-0.14, -0.55, 1.17), (0.72, 0.28, 0.06), bevel=0.01)
for row in range(3):
    for column in range(9):
        box(K, 'cream', (-0.44 + column * 0.075, -0.63 + row * 0.08, 1.21), (0.055, 0.055, 0.025), bevel=0)
cone(K, 'roof', (0.55, -0.25, 1.24), 0.09, 0.1, 0.2, 8)
tube(K, 'cable', [(0.2, 0.1, 1.15), (0.75, 0.5, 1.2), (0.86, 0.55, 2.0), (0.4, 0.2, 2.6), (0, 0, 2.95)], (0.022, 0.022), 4)
cone(K, 'metal', (0, 0, 3.02), 0.02, 0.3, 0.16, 10, rot=(0.6, 0, 0))

for at, r in (((0, 0, 0.28), 0.62), ((0.55, 0.2, 0.15), 0.4), ((-0.45, -0.3, 0.1), 0.34)):
    blob('Rock', 'stone', at, r, jitter=0.22, subdivisions=1, size=(1, 1, 0.75))
blob('Rock', 'moss', (-0.05, 0.02, 0.66), 0.36, jitter=0.2, size=(1.2, 1.1, 0.35))

for i, at in enumerate(((0, 0, 0.32), (0.42, 0.12, 0.24), (-0.38, 0.2, 0.24), (0.05, -0.36, 0.2))):
    blob('Bush', ('leaf', 'leaf_dark', 'leaf_light', 'leaf')[i], at, 0.42 - i * 0.04, size=(1, 1, 0.8))
for i in range(9):
    a = i * 2.4
    blob('Bush', 'flower', (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.45 + rng.uniform(-0.1, 0.15)), 0.055, subdivisions=1)

for x, y, h in ((0, 0, 0.36), (0.22, 0.1, 0.24), (-0.18, 0.14, 0.18), (0.04, -0.22, 0.15), (-0.2, -0.12, 0.27)):
    cone('Mushrooms', 'cream', (x, y, h / 2), 0.04, 0.03, h, 6)
    cone('Mushrooms', 'shroom', (x, y, h + 0.04), h * 0.42, 0.01, 0.11, 7)

# Forest trees, instanced by the game.
P = 'Pine'
tube(P, 'bark', [(0, 0, -0.2), (0, 0, 2.2)], (0.3, 0.16), 7)
for i, (z, r, h) in enumerate(((2.1, 1.7, 1.7), (3.1, 1.35, 1.6), (4.05, 0.98, 1.5), (4.95, 0.62, 1.4))):
    cone(P + 'Crown', ('leaf_dark', 'leaf', 'leaf_dark', 'leaf')[i], (0, 0, z), r, 0.04, h, 9, rot=(0, 0, i * 0.4))
O = 'Oak'
tube(O, 'bark', [(0, 0, -0.2), (0.1, 0, 1.4), (-0.05, 0, 2.6)], (0.34, 0.18), 7)
tube(O, 'bark', [(0.05, 0, 1.6), (0.7, 0.1, 2.7)], (0.13, 0.07), 5)
leaves(O + 'Crown', (0, 0, 3.5), 1.15, 13, 0.75)
R = 'Birch'
tube(R, 'cream', [(0, 0, -0.2), (-0.08, 0, 1.6), (0.05, 0, 3.2)], (0.2, 0.1), 7)
for z in (0.7, 1.5, 2.3):
    cone(R, 'bark', (-0.06, 0, z), 0.18 - z * 0.02, 0.18 - z * 0.02, 0.07, 7, caps=False)
leaves(R + 'Crown', (0, 0, 3.9), 0.75, 9, 0.6, ('leaf_light', 'leaf', 'leaf_light'))

roots = {}
for (root, mat), bm in parts.items():
    if root not in roots:
        roots[root] = bpy.data.objects.new(root, None)
        bpy.context.collection.objects.link(roots[root])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f'{root}_{mat}')
    bm.to_mesh(mesh)
    mesh.materials.append(material(mat))
    obj = bpy.data.objects.new(f'{root}_{mat}', mesh)
    obj.parent = roots[root]
    bpy.context.collection.objects.link(obj)

bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_yup=True, export_texcoords=False)
