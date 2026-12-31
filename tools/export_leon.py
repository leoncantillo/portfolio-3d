# blender -b assets-src/leon_fiel.blend --python tools/export_leon.py -- out.glb
import sys
import bpy

out = sys.argv[sys.argv.index('--') + 1]

# Solidify only matters for Blender renders and doubles the geometry.
for obj in bpy.data.objects:
    for mod in [m for m in obj.modifiers if m.type == 'SOLIDIFY']:
        obj.modifiers.remove(mod)

# The materials shade through emission nodes that glTF cannot express. Each one
# keeps an unused Principled BSDF with the real colour or texture: export that.
for mat in bpy.data.materials:
    if not mat.node_tree:
        continue
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
    output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if bsdf and output:
        mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
        bsdf.inputs['Roughness'].default_value = 1
        bsdf.inputs['Metallic'].default_value = 0

# Helper pose used while modelling, not a game clip.
pose = bpy.data.actions.get('PoseHoja')
if pose:
    bpy.data.actions.remove(pose)

# Clips drive the shape keys through armature properties. A clip that leaves one
# unkeyed would inherit it from the previously exported clip, so key the default.
armature = bpy.data.objects['Armature']
defaults = {name: armature[name] for name in ('Audifonos', 'Capucha', 'Bolsillo', 'Euforia', 'Parpadeo', 'VerAudifonos')}
for action in bpy.data.actions:
    keyed = {
        curve.data_path
        for layer in action.layers for strip in layer.strips
        for bag in strip.channelbags for curve in bag.fcurves
    }
    armature.animation_data.action = action
    armature.animation_data.action_slot = action.slots[0]
    for name, value in defaults.items():
        path = f'["{name}"]'
        if path not in keyed:
            armature[name] = value
            armature.keyframe_insert(path, frame=action.frame_range[0])
armature.animation_data.action = None
for name, value in defaults.items():
    armature[name] = value

bpy.ops.export_scene.gltf(
    filepath=out, export_format='GLB', export_cameras=False, export_lights=False,
    export_animation_mode='ACTIONS', export_morph=True, export_morph_normal=False,
    export_apply=False, export_yup=True,
)
