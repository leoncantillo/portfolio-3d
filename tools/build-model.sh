#!/bin/sh
# Rebuilds src/assets/leon.glb from the .blend source. Needs Blender on the PATH.
set -e
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
blender -b assets-src/leon_fiel.blend --python-exit-code 1 --python tools/export_leon.py -- "$tmp/leon.glb" >/dev/null
npx gltf-transform optimize "$tmp/leon.glb" src/assets/leon.glb \
  --compress meshopt --texture-compress webp --texture-size 1024 \
  --simplify true --simplify-ratio 0.3 --simplify-error 0.001 \
  --join false --flatten false --instance false --palette false
