# blender -b --factory-startup --python tools/build_park.py -- out.glb
# The calisthenics park: a climbing cage with bars at three heights, parallel bars beside it,
# two rings hanging from the cage, and a rubber pad. Offsets match src/park-data.ts.
# One named root (Park), with materials named like the other props so the runtime can restyle them.
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}


def material(name):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
    return mat


def part(name):
    return parts.setdefault(name, bmesh.new())


def add_mesh(bm, tmp):
    mesh = bpy.data.meshes.new('tmp')
    tmp.to_mesh(mesh)
    tmp.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def segment(mat, a, b, radius=0.028):
    """A straight tube from point a to point b, both (x, y, z) in Blender's Z-up space."""
    a, b = Vector(a), Vector(b)
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=(b - a).length)
    rot = Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_matrix().to_4x4()
    matrix = Matrix.Translation((a + b) / 2) @ rot
    bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
    add_mesh(part(mat), tmp)


def upright(mat, x, y, height, radius=0.06):
    segment(mat, (x, y, 0), (x, y, height), radius)


def ring(mat, cx, cy, cz, radius=0.26, tube=0.022, steps=20):
    """A ring in the vertical x-z plane, centred at (cx, cy, cz)."""
    for i in range(steps):
        a0 = 2 * math.pi * i / steps
        a1 = 2 * math.pi * (i + 1) / steps
        p0 = (cx + radius * math.cos(a0), cy, cz + radius * math.sin(a0))
        p1 = (cx + radius * math.cos(a1), cy, cz + radius * math.sin(a1))
        segment(mat, p0, p1, tube)


def box(mat, centre, size):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    bmesh.ops.transform(tmp, matrix=Matrix.Translation(Vector(centre)), verts=tmp.verts)
    add_mesh(part(mat), tmp)


# Rubber pad, 8 x 6 m, top surface at 2 cm.
box('rubber', (0, 0, 0.01), (8.0, 6.0, 0.02))

# Climbing cage: posts 2.5 m tall, 2.4 m square. Bars at 0.8, 1.6 and 2.4 m on all four sides.
cage = [(-3.0, -1.2), (-3.0, 1.2), (-0.6, -1.2), (-0.6, 1.2)]
for x, y in cage:
    upright('metal', x, y, 2.5)
for z in (0.8, 1.6, 2.4):
    segment('metal', (-3.0, -1.2, z), (-3.0, 1.2, z))
    segment('metal', (-0.6, -1.2, z), (-0.6, 1.2, z))
    segment('metal', (-3.0, -1.2, z), (-0.6, -1.2, z))
    segment('metal', (-3.0, 1.2, z), (-0.6, 1.2, z))
# Cross bar under the top, across the cage, where the rings hang.
segment('metal', (-1.8, -1.2, 2.4), (-1.8, 1.2, 2.4))

# Rings hang from the cross bar on short ropes, with their centre at 1.9 m.
for y in (-0.4, 0.4):
    segment('metal', (-1.8, y, 2.4), (-1.8, y, 2.15), 0.012)
    ring('metal', -1.8, y, 1.9)

# Parallel bars beside the cage: four posts, two bars 1.2 m high between them.
for x, y in [(0.9, -1.0), (0.9, 1.0), (1.9, -1.0), (1.9, 1.0)]:
    upright('metal', x, y, 1.2)
for x in (0.9, 1.9):
    segment('wood_light', (x, -1.0, 1.2), (x, 1.0, 1.2), 0.04)

root = bpy.data.objects.new('Park', None)
bpy.context.collection.objects.link(root)
for name, bm in parts.items():
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(material(name))
    bpy.context.collection.objects.link(obj)
    obj.parent = root

bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_apply=True)
