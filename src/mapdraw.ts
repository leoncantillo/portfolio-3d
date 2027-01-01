// The map drawn from the world data. Used by the map board and the on-screen map.
import { PARK_AT, PARK_HALF } from './park-data.ts';
import { MAP_VIEW, toMap } from './mapview.ts';
import { STREAM, mountain } from './mountain.ts';
import { DECKS, PATHS, RIVER, RIVER_HALF_WIDTH, ZONES, type Point, shore } from './world.ts';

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
  // Relief, shaded by height, and the sea to the south.
  const step = 8;
  const { center } = MAP_VIEW;
  for (let py = 0; py < size; py += step) {
    for (let px = 0; px < size; px += step) {
      const x = center[0] + ((px + step / 2) / size - 0.5) * span;
      const z = center[1] + ((py + step / 2) / size - 0.5) * span;
      const tall = mountain(x, z);
      if (z > shore(x)) context.fillStyle = '#4f9bb0';
      else if (tall > 1) context.fillStyle = tall > 14 ? '#5c462f' : tall > 7 ? '#7b6140' : '#8f8350';
      else continue;
      context.fillRect(px, py, step, step);
    }
  }
  line(STREAM, '#4f9bb0', 1.8);
  line(RIVER, '#4f9bb0', RIVER_HALF_WIDTH * 2);
  for (const path of PATHS) line(path, '#c99f74', 2.4);
  for (const { at: [x, z], halfX: w, halfZ: d } of DECKS) {
    context.fillStyle = '#7a5536';
    context.fillRect(...toMap(x - w, z - d), w * 2 * scale, d * 2 * scale);
  }

  // The park shows as its dark rubber floor, with no name: finding out what it is stays a surprise.
  context.fillStyle = '#2f3336';
  context.fillRect(...toMap(PARK_AT[0] - PARK_HALF.x, PARK_AT[1] - PARK_HALF.z), PARK_HALF.x * 2 * scale, PARK_HALF.z * 2 * scale);

  for (const { at } of ZONES) disc(at, 3.2, '#f4efe2');
  return canvas;
}
