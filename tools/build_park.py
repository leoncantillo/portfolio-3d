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


def to_blender(x, dz, z=0.0):
    """Park offsets (x, dz, height) to Blender (x, y, z): the depth axis is flipped, as in park-data.ts."""
    return (x, -dz, z)


def segment(mat, a, b, radius=0.028):
    """A straight tube from a to b, both in Blender coordinates."""
    a, b = Vector(a), Vector(b)
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=8, radius1=radius, radius2=radius, depth=(b - a).length)
    rot = Vector((0, 0, 1)).rotation_difference((b - a).normalized()).to_matrix().to_4x4()
    matrix = Matrix.Translation((a + b) / 2) @ rot
    bmesh.ops.transform(tmp, matrix=matrix, verts=tmp.verts)
    add_mesh(part(mat), tmp)


def upright(mat, x, dz, height, radius=0.05):
    segment(mat, to_blender(x, dz), to_blender(x, dz, height), radius)


def rail(mat, x1, dz1, x2, dz2, height, radius=0.03):
    segment(mat, to_blender(x1, dz1, height), to_blender(x2, dz2, height), radius)


def ring(mat, cx, dz, cz, radius=0.15, tube=0.04, steps=24):
    """A ring in the vertical x-z plane, centred at park offsets (cx, dz) and height cz."""
    cy = -dz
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


# Black rubber pad, 8 x 6 m, top surface at 2 cm.
box('rubber', (0, 0, 0.01), (8.0, 6.0, 0.02))

# Row of four posts. The first is short (1.3 m) with a low bar to the second; the rest are 2.3 m.
posts = [(-3.0, 0.6, 1.3), (-1.0, 0.6, 2.3), (1.5, 0.6, 2.3), (3.0, 0.6, 2.3)]
for x, dz, h in posts:
    upright('metal', x, dz, h)
rail('metal', -3.0, 0.6, -1.0, 0.6, 1.1)     # low bar
rail('metal', -1.0, 0.6, 1.5, 0.6, 2.3)      # high bar (rings hang here)
rail('metal', 1.5, 0.6, 3.0, 0.6, 2.3)       # high bar

# Wooden rings (the only wood) on short ropes from the high bar, centre at 1.9 m.
for x in (-0.3, 0.4):
    segment('metal', to_blender(x, 0.6, 2.3), to_blender(x, 0.6, 2.12), 0.012)
    ring('wood', x, 0.6, 1.9)

# Stretch hoops in front of the row: two tall (top at 0.75 m), two low (top at 0.4 m).
# Each is a U: two legs, and a top bar across the depth.
for x, top in [(-2.2, 0.75), (-1.4, 0.75), (1.6, 0.4), (2.4, 0.4)]:
    upright('metal', x, 1.8, top, 0.025)
    upright('metal', x, 2.6, top, 0.025)
    rail('metal', x, 1.8, x, 2.6, top, 0.025)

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
