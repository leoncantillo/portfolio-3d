# blender -b --factory-startup --python tools/build_park.py -- out.glb
# The calisthenics park: a climbing cage, parallel bars, stretch hoops and a rubber pad.
# Offsets match src/park-data.ts. One named root (Park), same material conventions as the plaza.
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


def merge(bm, tmp):
    mesh = bpy.data.meshes.new('tmp')
    tmp.to_mesh(mesh)
    tmp.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def place(bm, at, rot=(0, 0, 0)):
    matrix = Matrix.LocRotScale(Vector(at), __import__('mathutils').Euler(rot), Vector((1, 1, 1)))
    bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)


def box(mat, at, size):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    place(tmp, at)
    merge(part(mat), tmp)


def pole(mat, x, y, height, radius=0.06):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=10, radius1=radius, radius2=radius, depth=height)
    place(tmp, (x, y, height / 2))
    merge(part(mat), tmp)


def bar(mat, a, b, z, radius=0.028):
    """A horizontal bar from a to b (x, y) at height z."""
    a, b = Vector((a[0], a[1], z)), Vector((b[0], b[1], z))
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=(b - a).length)
    direction = (b - a).normalized()
    rot = Vector((0, 0, 1)).rotation_difference(direction).to_euler()
    place(tmp, (a + b) / 2, tuple(rot))
    merge(part(mat), tmp)


def hoop(mat, x, y, height, span=0.9, radius=0.028):
    """A stretch hoop: an upside-down U on two legs, across the y axis."""
    half = span / 2
    for side in (-1, 1):
        pole(mat, x, y + side * half, height, radius)
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=span)
    place(tmp, (0, 0, 0), (math.pi / 2, 0, 0))
    place(tmp, (x, y, height))
    merge(part(mat), tmp)


# Rubber pad under everything.
box('rubber', (0, 0, 0.03), (8.2, 6.2, 0.06))

# Climbing cage: posts, a frame at the top, and two rungs on the long sides.
for x, y in [(-3.0, -1.2), (-3.0, 1.2), (-0.6, -1.2), (-0.6, 1.2)]:
    pole('metal', x, y, 2.5)
for z in (2.5,):
    bar('metal', (-3.0, -1.2), (-3.0, 1.2), z)
    bar('metal', (-0.6, -1.2), (-0.6, 1.2), z)
    bar('metal', (-3.0, -1.2), (-0.6, -1.2), z)
    bar('metal', (-3.0, 1.2), (-0.6, 1.2), z)
for z in (1.0, 1.7):
    bar('metal', (-3.0, -1.2), (-3.0, 1.2), z)
    bar('metal', (-0.6, -1.2), (-0.6, 1.2), z)

# Parallel bars beside the cage: two bars, 1.2 m high, between four posts.
for x, y in [(0.9, -1.0), (0.9, 1.0), (1.9, -1.0), (1.9, 1.0)]:
    pole('metal', x, y, 1.2)
for x in (0.9, 1.9):
    bar('wood_light', (x, -1.0), (x, 1.0), 1.2, 0.04)

# Stretch hoops at the front, like the reference.
hoop('metal', -1.8, 2.6, 0.6)
hoop('metal', 1.0, 2.6, 0.6)

roots = {}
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
