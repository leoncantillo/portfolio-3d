#!/bin/sh
# Rebuilds the GLB files in src/assets. Needs Blender on the PATH.
set -e
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
blender -b assets-src/leon_fiel.blend --python-exit-code 1 --python tools/export_leon.py -- "$tmp/leon.glb" >/dev/null
npx gltf-transform optimize "$tmp/leon.glb" src/assets/leon.glb \
  --compress meshopt --texture-compress webp --texture-size 1024 \
  --simplify true --simplify-ratio 0.3 --simplify-error 0.001 \
  --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_plaza.py -- "$tmp/plaza.glb" >/dev/null
npx gltf-transform optimize "$tmp/plaza.glb" src/assets/plaza.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_workshop.py -- "$tmp/workshop.glb" >/dev/null
npx gltf-transform optimize "$tmp/workshop.glb" src/assets/workshop.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_cave.py -- "$tmp/cave.glb" >/dev/null
npx gltf-transform optimize "$tmp/cave.glb" src/assets/cave.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_dock.py -- "$tmp/dock.glb" >/dev/null
npx gltf-transform optimize "$tmp/dock.glb" src/assets/dock.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_park.py -- "$tmp/park.glb" >/dev/null
npx gltf-transform optimize "$tmp/park.glb" src/assets/park.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_refuge.py -- "$tmp/refuge.glb" >/dev/null
npx gltf-transform optimize "$tmp/refuge.glb" src/assets/refuge.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
blender -b --factory-startup --python-exit-code 1 --python tools/build_cave_room.py -- "$tmp/cave-room.glb" >/dev/null
npx gltf-transform optimize "$tmp/cave-room.glb" src/assets/cave-room.glb \
  --compress meshopt --simplify false --join false --flatten false --instance false --palette false
