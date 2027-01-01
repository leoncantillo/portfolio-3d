# blender -b --factory-startup --python tools/build_workshop.py -- out.glb
# The workshop: an open shed with a work table, and one figure per project. Each figure is
# a named root (Figure_<slug>) standing on the ground at the origin, facing +y; the game
# places it in front of its stand. Same conventions as build_plaza.py: one object per
# material under a named root, materials carry only a name.
import math
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

out = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
parts = {}
rng = random.Random(11)


def material(name):
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes['Principled BSDF']
        hue = random.Random(name)
        bsdf.inputs['Base Color'].default_value = (hue.random(), hue.random(), hue.random(), 1)
    return mat


def part(root, name):
    return parts.setdefault((root, name), bmesh.new())


def merge(bm, tmp):
    mesh = bpy.data.meshes.new('tmp')
    tmp.to_mesh(mesh)
    tmp.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def place(bm, at, rot=(0, 0, 0), size=(1, 1, 1)):
    matrix = Matrix.LocRotScale(Vector(at), __import__('mathutils').Euler(rot), Vector(size))
    bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)


def box(root, mat, at, size, rot=(0, 0, 0), bevel=0.01):
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1)
    bmesh.ops.scale(tmp, vec=size, verts=tmp.verts)
    if bevel:
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect='EDGES')
    place(tmp, at, rot)
    merge(part(root, mat), tmp)


def cylinder(root, mat, at, radius, height, rot=(0, 0, 0), sides=12):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=sides, radius1=radius, radius2=radius, depth=height)
    place(tmp, at, rot)
    merge(part(root, mat), tmp)


def cone(root, mat, at, r1, r2, height, sides=8, rot=(0, 0, 0)):
    tmp = bmesh.new()
    bmesh.ops.create_cone(tmp, cap_ends=True, segments=sides, radius1=r1, radius2=r2, depth=height)
    place(tmp, at, rot)
    merge(part(root, mat), tmp)


def ball(root, mat, at, radius, subdivisions=2, size=(1, 1, 1)):
    tmp = bmesh.new()
    bmesh.ops.create_icosphere(tmp, subdivisions=subdivisions, radius=radius)
    place(tmp, at, size=size)
    merge(part(root, mat), tmp)


def ring(root, mat, at, radius, tube_radius, axis=(0, 0, 0), sides=5, segments=24):
    """A thin hoop in the XY plane, lifted to 'at'; rotate it with axis."""
    tmp = bmesh.new()
    for i in range(segments):
        a = math.tau * i / segments
        ball_at = (math.cos(a) * radius, math.sin(a) * radius, 0)
        bmesh.ops.create_icosphere(tmp, subdivisions=1, radius=tube_radius,
                                   matrix=Matrix.Translation(ball_at))
    place(tmp, at, axis)
    merge(part(root, mat), tmp)


def wire(root, mat, points, radius):
    """Thin cable through the points, drawn as short boxes between neighbours."""
    for a, b in zip(points, points[1:]):
        a, b = Vector(a), Vector(b)
        mid = (a + b) / 2
        length = (b - a).length
        direction = (b - a).normalized()
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1)
        bmesh.ops.scale(tmp, vec=(radius, radius, length), verts=tmp.verts)
        rot = Vector((0, 0, 1)).rotation_difference(direction).to_euler()
        place(tmp, mid, tuple(rot))
        merge(part(root, mat), tmp)


# --- The shed -----------------------------------------------------------------------------
S = 'Workshop'
for x in (-3.2, 3.2):
    for y in (-3.2, 3.2):
        box(S, 'bark', (x, y, 1.6), (0.32, 0.32, 3.2))
box(S, 'wood', (0, -3.2, 0.9), (6.4, 0.12, 1.8))
box(S, 'wood', (-3.2, 0, 0.9), (0.12, 6.4, 1.8))
box(S, 'wood', (3.2, 0, 0.9), (0.12, 6.4, 1.8))
for i in range(4):
    box(S, 'wood_light', (0, -3.1, 0.25 + i * 0.4), (6.5, 0.05, 0.05))
for side in (-1, 1):
    box(S, 'roof' if side > 0 else 'roof_dark', (0, side * 1.7, 3.7), (7.2, 3.4, 0.14), rot=(side * 0.42, 0, 0))
box(S, 'bark', (0, 0, 3.85), (7.0, 0.2, 0.2))
# Work table along the back wall, with tools on it.
box(S, 'wood_light', (0, 2.4, 0.95), (4.6, 1.1, 0.12))
for x in (-2.2, 2.2):
    for y in (1.9, 2.9):
        box(S, 'bark', (x, y, 0.45), (0.14, 0.14, 0.9))
box(S, 'metal', (-1.4, 2.4, 1.1), (0.5, 0.5, 0.08))
cylinder(S, 'metal', (0.9, 2.45, 1.2), 0.07, 0.5, rot=(0, math.pi / 2, 0))
box(S, 'brass', (1.8, 2.5, 1.14), (0.4, 0.22, 0.05))
for i in range(3):
    box(S, 'cream', (-0.4 + i * 0.4, 2.2, 1.26), (0.22, 0.14, 0.2))
# Crates and a pile of planks by the door.
box(S, 'wood_light', (-2.6, -2.4, 0.3), (0.7, 0.7, 0.6))
box(S, 'wood', (2.5, -2.5, 0.2), (1.2, 0.4, 0.4))


# --- Figures -----------------------------------------------------------------------------
# Each stands about one metre tall. Shapes are simple on purpose: the idea is recognisable
# at a glance from the path, not detail up close.
def figure(slug):
    return f'Figure_{slug}'


F = figure('vitalink-medical-campaigns')  # Lantern with a beating heart.
box(F, 'bark', (0, 0, 0.05), (0.5, 0.5, 0.1))
box(F, 'bark', (0, 0, 0.5), (0.1, 0.1, 0.9))
cylinder(F, 'warm', (0, 0, 1.0), 0.22, 0.4, sides=6)
cone(F, 'roof', (0, 0, 1.3), 0.3, 0.02, 0.2, sides=6)
ball(F, 'roof', (-0.07, 0, 1.06), 0.08, subdivisions=1)
ball(F, 'roof', (0.07, 0, 1.06), 0.08, subdivisions=1)
cone(F, 'roof', (0, 0, 1.0), 0.13, 0.0, 0.14, sides=6, rot=(math.pi, 0, 0))

F = figure('3d-solar-system')  # Planetary: a brass sun, two rings, three planets.
box(F, 'bark', (0, 0, 0.05), (0.7, 0.7, 0.1))
cylinder(F, 'wood', (0, 0, 0.45), 0.04, 0.8)
ball(F, 'brass', (0, 0, 0.9), 0.16)
for radius, planet in ((0.32, 'stone'), (0.46, 'roof'), (0.6, 'leaf_light')):
    ring(F, 'metal', (0, 0, 0.9), radius, 0.012, sides=4, segments=28)
    ball(F, planet, (radius, 0, 0.9), 0.06, subdivisions=1)

F = figure('sgpm-parking-management-system')  # Motorcycle parking gate: booth, barrier arm, P sign, a motorcycle.
box(F, 'stone_dark', (0, 0, 0.05), (1.3, 1.1, 0.1))
# Booth where the guard checks the entry, with a window and a roof.
box(F, 'wood', (-0.3, -0.3, 0.45), (0.5, 0.5, 0.7))
box(F, 'roof_dark', (-0.3, -0.3, 0.9), (0.62, 0.62, 0.08))
box(F, 'screen', (-0.3, -0.56, 0.5), (0.3, 0.02, 0.22), bevel=0)
# Barrier arm across the entry, with the stripes that make it read as a gate.
cylinder(F, 'bark', (0.25, -0.3, 0.45), 0.05, 0.9)
box(F, 'wood_light', (0.25, -0.3, 0.9), (1.0, 0.07, 0.07), rot=(0, 0, 0.5))
for i in range(3):
    box(F, 'wood', (0.12 + i * 0.25, -0.3, 0.98), (0.12, 0.08, 0.08), rot=(0, 0, 0.5), bevel=0)
# P sign on a post.
box(F, 'bark', (-0.6, 0.35, 0.7), (0.06, 0.06, 0.9))
box(F, 'brass', (-0.6, 0.35, 1.3), (0.4, 0.04, 0.4))
box(F, 'bark', (-0.6, 0.35, 1.3), (0.2, 0.02, 0.26), bevel=0)
# Motorcycle waiting at the gate: frame, seat, handlebar and two wheels.
box(F, 'wood', (0.25, 0.35, 0.3), (0.55, 0.12, 0.08), rot=(0, 0, 0.3))
box(F, 'roof', (0.05, 0.35, 0.42), (0.3, 0.1, 0.1))
cylinder(F, 'bark', (0.45, 0.25, 0.42), 0.03, 0.3, rot=(0.3, 0, 0))
for y in (0.15, 0.55):
    cylinder(F, 'bark', (0.5 if y < 0.3 else -0.05, y, 0.12), 0.11, 0.05, rot=(math.pi / 2, 0, 0))

F = figure('first-node-rest-api')  # Pulley machine: frame, a wheel, a rope and a bucket.
box(F, 'bark', (-0.4, 0, 0.5), (0.1, 0.1, 1.0))
box(F, 'bark', (0.4, 0, 0.5), (0.1, 0.1, 1.0))
box(F, 'wood', (0, 0, 1.0), (0.9, 0.1, 0.1))
cylinder(F, 'metal', (0, 0, 0.88), 0.18, 0.08, rot=(math.pi / 2, 0, 0))
wire(F, 'cable', [(0.2, 0, 0.88), (0.2, 0, 0.3)], 0.02)
wire(F, 'cable', [(-0.2, 0, 0.88), (-0.2, 0, 0.5)], 0.02)
box(F, 'bark', (0, 0, 0.25), (0.35, 0.3, 0.3))
box(F, 'brass', (0.25, 0, 0.5), (0.2, 0.2, 0.2))

F = figure('reservasuno-airline-system')  # Drone on a pad, with four propeller discs.
box(F, 'stone', (0, 0, 0.05), (1.0, 1.0, 0.1))
ball(F, 'metal', (0, 0, 0.7), 0.16)
for dx, dy in ((0.35, 0.35), (-0.35, 0.35), (0.35, -0.35), (-0.35, -0.35)):
    wire(F, 'metal', [(0, 0, 0.7), (dx, dy, 0.7)], 0.02)
    cylinder(F, 'leaf_light', (dx, dy, 0.74), 0.14, 0.02, sides=10)
ball(F, 'screen', (0, 0.12, 0.7), 0.05, subdivisions=1)

F = figure('miscellaneousello-online-store')  # Market cart with crates and a striped canopy.
box(F, 'wood', (0, 0, 0.5), (0.9, 0.55, 0.12))
box(F, 'wood_light', (0, -0.1, 0.8), (0.8, 0.5, 0.45))
for x in (-0.4, 0.4):
    box(F, 'bark', (x, 0.2, 0.5), (0.08, 0.08, 1.2))
for x in (-0.3, 0.3):
    for y in (-0.22, 0.22):
        cylinder(F, 'metal', (x, y, 0.22), 0.16, 0.06, rot=(math.pi / 2, 0, 0))
box(F, 'roof', (0, 0, 1.25), (1.0, 0.9, 0.05), rot=(0.1, 0, 0))
box(F, 'cream', (-0.1, -0.1, 0.97), (0.2, 0.2, 0.15))
box(F, 'leaf', (0.2, -0.1, 0.97), (0.22, 0.22, 0.12))


# --- Export: each root becomes one glTF node -----------------------------------------------
# Figures are carved in wood: every material becomes a wood tone, and they stand larger
# so they read from the path. The shed keeps its own materials.
CARVED = {'metal': 'bark', 'stone': 'bark', 'stone_dark': 'bark', 'screen': 'bark', 'cable': 'bark',
          'roof': 'wood', 'roof_dark': 'bark', 'brass': 'wood_light', 'cream': 'wood_light',
          'leaf': 'wood', 'leaf_light': 'wood_light'}
FIGURE_SCALE = 1.7

roots = sorted({root for root, _ in parts})
for root in roots:
    carved = root.startswith('Figure_')
    mesh_objects = []
    for (r, name), bm in parts.items():
        if r != root:
            continue
        mesh = bpy.data.meshes.new(f'{root}_{name}')
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f'{root}_{name}', mesh)
        obj.data.materials.append(material(CARVED.get(name, name) if carved else name))
        bpy.context.collection.objects.link(obj)
        mesh_objects.append(obj)
    empty = bpy.data.objects.new(root, None)
    if carved:
        empty.scale = (FIGURE_SCALE, FIGURE_SCALE, FIGURE_SCALE)
    bpy.context.collection.objects.link(empty)
    for obj in mesh_objects:
        obj.parent = empty

bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=False, export_apply=True)
