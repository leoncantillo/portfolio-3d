# blender -b --factory-startup --python tools/build_park.py -- out.glb
# The calisthenics park: a metal climbing cage with an open front, parallel bars beside it,
# two wooden rings hanging from the cage (the only wood), and a rubber pad. Offsets match src/park-data.ts.
# One named root (Park), with materials named like the other props so the runtime can restyle them.
import math
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}


# Distinct base colours: identical materials get merged by the glTF optimizer, and then every part
# takes the same colour. The runtime restyles each part by its material name anyway.
COLOURS = {'metal': (0.43, 0.46, 0.46), 'rubber': (0.17, 0.18, 0.2), 'wood': (0.63, 0.48, 0.32)}


def material(name):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.diffuse_color = (*COLOURS[name], 1.0)
        bsdf = mat.node_tree.nodes.get('Principled BSDF')
        if bsdf:
            bsdf.inputs['Base Color'].default_value = (*COLOURS[name], 1.0)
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


def ring(mat, cx, cy, cz, radius=0.15, tube=0.04, steps=24):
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

# Climbing cage, in metal: posts 2.5 m tall, 2.6 m wide, 2.4 m deep. The front (+y) is open to walk in.
# Rails at 0.9, 1.6 and 2.4 m on the left, right and back; a top frame on all sides.
cage = [(-3.1, -1.2), (-3.1, 1.2), (-0.5, -1.2), (-0.5, 1.2)]
for x, y in cage:
    upright('metal', x, y, 2.5, 0.07)
for z in (0.9, 1.6, 2.4):
    segment('metal', (-3.1, -1.2, z), (-3.1, 1.2, z), 0.05)   # left side
    segment('metal', (-0.5, -1.2, z), (-0.5, 1.2, z), 0.05)   # right side
    segment('metal', (-3.1, -1.2, z), (-0.5, -1.2, z), 0.05)  # back
# Top frame across the open front too.
segment('metal', (-3.1, 1.2, 2.4), (-0.5, 1.2, 2.4), 0.05)
# Cross bar under the top, across the cage, where the rings hang.
segment('metal', (-1.8, -1.2, 2.4), (-1.8, 1.2, 2.4), 0.05)

# Wooden rings (the only wood) hang from the cross bar on short ropes, centre at 1.9 m.
for y in (-0.4, 0.4):
    segment('metal', (-1.8, y, 2.4), (-1.8, y, 2.18), 0.012)
    ring('wood', -1.8, y, 1.9, radius=0.15, tube=0.04)

# Parallel bars beside the cage: four metal posts, two bars 1.2 m high between them.
for x, y in [(0.9, -1.0), (0.9, 1.0), (1.9, -1.0), (1.9, 1.0)]:
    upright('metal', x, y, 1.2, 0.06)
for x in (0.9, 1.9):
    segment('metal', (x, -1.0, 1.2), (x, 1.0, 1.2), 0.045)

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
