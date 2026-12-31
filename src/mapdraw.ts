// The map drawn from the world data. Used by the plaza board and the on-screen map.
import { MAP_VIEW, toMap } from './mapview.ts';
import { BRIDGE, FOOTBRIDGE, LAKE, PATHS, RIVER, RIVER_HALF_WIDTH, ZONES, type Point } from './world.ts';

/** Terrain, water, paths and zone dots; no text. */
export function drawBase() {
  const { size, span } = MAP_VIEW;
  const scale = size / span;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = size;
  const context = canvas.getContext('2d')!;
  context.fillStyle = '#8aa857';
  context.fillRect(0, 0, size, size);
  context.lineCap = context.lineJoin = 'round';

  const line = (points: readonly Point[], color: string, width: number) => {
    context.beginPath();
    points.forEach(([x, z]) => context.lineTo(...toMap(x, z)));
    context.strokeStyle = color;
    context.lineWidth = width * scale;
    context.stroke();
  };
  const disc = ([x, z]: Point, radius: number, color: string) => {
    context.beginPath();
    context.arc(...toMap(x, z), radius * scale, 0, Math.PI * 2);
    context.fillStyle = color;
    context.fill();
  };
  line(RIVER, '#4f9bb0', RIVER_HALF_WIDTH * 2);
  disc(LAKE.at, LAKE.radius, '#4f9bb0');
  for (const path of PATHS) line(path, '#c99f74', 2.4);
  for (const { at: [x, z], halfX: w, halfZ: d } of [BRIDGE, FOOTBRIDGE]) {
    context.fillStyle = '#7a5536';
    context.fillRect(...toMap(x - w, z - d), w * 2 * scale, d * 2 * scale);
  }

  for (const { at } of ZONES) disc(at, 3.2, '#f4efe2');
  return canvas;
}
