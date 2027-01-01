# blender -b --factory-startup --python tools/build_park.py -- out.glb
# The calisthenics park, after the reference photo: pull-up bars in an L, parallel bars, parallettes,
# wooden rings on the high bar, and a rubber pad with a stone kerb. Same numbers as src/park-data.ts.
# Points are written (x, z, height) as in the game; Blender's y is the game's -z.
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}

# The runtime restyles each part by its material name, but the colours must differ here:
# the glTF optimizer merges identical materials.
COLOURS = {'steel': (0.6, 0.65, 0.65), 'rubber': (0.03, 0.03, 0.04), 'wood_light': (0.6, 0.4, 0.2),
           'stone': (0.45, 0.48, 0.4), 'bark': (0.2, 0.1, 0.05)}


def part(name):
    return parts.setdefault(name, bmesh.new())


def point(x, z, h):
    return Vector((x, -z, h))


def tube(mat, points, radius, closed=False, sides=12):
    """Sweep a circle along points that lie in one plane, with a single skin through the bends."""
    bm = part(mat)
    n = len(points)
    tangents = []
    for i in range(n):
        a = points[(i - 1) % n] if closed or i > 0 else points[i]
        b = points[(i + 1) % n] if closed or i < n - 1 else points[i]
        tangents.append((b - a).normalized())
    normal = Vector((0, 0, 0))
    for i in range(1, n - 1):
        normal = (points[i] - points[0]).cross(points[i + 1] - points[0])
        if normal.length > 1e-6:
            break
    if normal.length <= 1e-6:
        normal = tangents[0].orthogonal()
    normal.normalize()
    rings = []
    for p, t in zip(points, tangents):
        side = t.cross(normal).normalized()
        rings.append([bm.verts.new(p + radius * (math.cos(a) * normal + math.sin(a) * side))
                      for a in (2 * math.pi * k / sides for k in range(sides))])
    for i in range(n if closed else n - 1):
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k])).smooth = True
    if not closed:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])


def post(x, z, height, radius=0.06):
    """Upright with a domed cap."""
    tube('steel', [point(x, z, 0), point(x, z, height - radius)], radius, sides=16)
    bmesh.ops.create_uvsphere(part('steel'), u_segments=16, v_segments=8, radius=radius,
                              matrix=Matrix.Translation(point(x, z, height - radius)))


def bar(a, b, height):
    """Horizontal bar between two posts, with the collar that clamps it to each one."""
    tube('steel', [point(*a, height), point(*b, height)], 0.024)
    for x, z in (a, b):
        tube('steel', [point(x, z, height - 0.06), point(x, z, height + 0.06)], 0.075, sides=16)


def hoop(a, b, height, radius, bend):
    """One bent tube: up, across with rounded corners, and down."""
    a, b = point(*a, 0), point(*b, 0)
    along, up = (b - a).normalized(), Vector((0, 0, 1))
    points = [a]
    for k in range(9):
        t = math.pi / 2 * k / 8
        points.append(a + along * bend * (1 - math.cos(t)) + up * (height - bend + bend * math.sin(t)))
    for k in range(9):
        t = math.pi / 2 * k / 8
        points.append(b - along * bend * (1 - math.sin(t)) + up * (height - bend + bend * math.cos(t)))
    tube('steel', points + [b], radius)


def box(mat, x, z, h, size):
    bmesh.ops.create_cube(part(mat), size=1, matrix=Matrix.Translation(point(x, z, h)) @ Matrix.Diagonal((*size, 1)))


# Pad and kerb.
box('rubber', 0, 0, 0, (7.8, 5.8, 0.08))
for side in (-1, 1):
    box('stone', 0, side * 2.95, 0, (8.0, 0.1, 0.12))
    box('stone', side * 3.95, 0, 0, (0.1, 5.8, 0.12))

# Pull-up bars in an L: low, high, then medium round the corner.
A, B, C, D = (-1.95, -1.85), (-0.25, -1.85), (1.95, -1.85), (1.95, 0.15)
for at, height in ((A, 1.4), (B, 2.65), (C, 2.65), (D, 2.45)):
    post(*at, height)
bar(A, B, 1.2)
bar(B, C, 2.45)
bar(C, D, 2.25)

# Gymnastic rings on the high bar: small, thick, turned wood, on webbing straps.
for x in (0.6, 1.1):
    centre, radius = 1.72, 0.115
    tube('wood_light', [point(x + radius * math.cos(a), -1.85, centre + radius * math.sin(a))
                        for a in (2 * math.pi * k / 32 for k in range(32))], 0.03, closed=True)
    top = 2.48
    low = centre + radius - 0.03
    box('bark', x, -1.85, (top + low) / 2, (0.04, 0.06, top - low))

# Parallel bars, 0.65 m apart, and parallettes.
for x in (-2.15, -1.5):
    hoop((x, 0.35), (x, 2.15), 1.15, 0.03, 0.18)
for z in (1.45, 2.0):
    hoop((-0.1, z), (1.3, z), 0.35, 0.03, 0.12)

root = bpy.data.objects.new('Park', None)
bpy.context.collection.objects.link(root)
for name, bm in parts.items():
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*COLOURS[name], 1)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.parent = root

bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True)
