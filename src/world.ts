// Pure map geometry (metres, +x east, +z south): no three.js, so tests can import it.

export type Point = readonly [number, number];
import { massif, mountain, nearestSample, WATER_LEVEL } from './mountain.ts';
export { WATER_LEVEL };
export interface Zone { id: string; name: string; at: Point; radius: number }

export const ZONES: Zone[] = [
  { id: 'plaza', name: 'La plaza', at: [0, 0], radius: 9 },
  { id: 'cave', name: 'La cueva', at: [-23, -18], radius: 9 },
  { id: 'workshop', name: 'El taller', at: [31, -2], radius: 10 },
  { id: 'tower', name: 'La torre', at: [2, -35], radius: 9 },
  { id: 'lake', name: 'El lago', at: [0, 31], radius: 15 },
];

export const PATHS: Point[][] = [
  [[0, 0], [-10, -6], [-18, -14], [-24, -18]],
  [[0, 0], [14, 2], [27, 0]],
  [[0, 0], [-3, -12], [5, -22], [2, -31]],
  [[0, 0], [0, 10], [0, 19]],
  [[27, 2], [22, 18], [12, 19.5], [0, 19]],
];

export const RIVER: Point[] = [[-36, -10], [-22, 5], [-10, 15], [4, 16], [5, 24]];
export const LAKE = { at: [0, 31] as Point, radius: 11 };
/** Wooden decks: the only places where León can stand over water. */
export const BRIDGE = { at: [0, 15.6] as Point, halfX: 1.8, halfZ: 3.6 };
export const FOOTBRIDGE = { at: [4.6, 19.2] as Point, halfX: 3.2, halfZ: 1.4 };
export const DOCK = { at: [0, 23.5] as Point, halfX: 1.4, halfZ: 4.8 };
export const DECKS = [BRIDGE, FOOTBRIDGE, DOCK];
export const RIVER_HALF_WIDTH = 2;
export const WORLD_RADIUS = 46;
/** The drawn ground: a square grid this wide, in this many cells a side. */
export const GROUND_SIZE = (WORLD_RADIUS + 16) * 2;
export const GROUND_CELLS = 160;
export const DECK_TOP = 0.03;

export function distanceToLine(x: number, z: number, line: Point[]): number {
  let best = Infinity;
  for (let i = 1; i < line.length; i++) {
    const [ax, az] = line[i - 1];
    const dx = line[i][0] - ax;
    const dz = line[i][1] - az;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
    best = Math.min(best, Math.hypot(x - ax - t * dx, z - az - t * dz));
  }
  return best;
}

const smooth = (from: number, to: number, v: number) => {
  const t = Math.max(0, Math.min(1, (v - from) / (to - from)));
  return t * t * (3 - 2 * t);
};

const waterDistance = (x: number, z: number) =>
  Math.min(
    distanceToLine(x, z, RIVER) - RIVER_HALF_WIDTH,
    Math.hypot(x - LAKE.at[0], z - LAKE.at[1]) - LAKE.radius,
  );

export function height(x: number, z: number): number {
  const hill = 6 * (1 - smooth(5, 24, Math.hypot(x - 2, z + 35)));
  const mountains = 14 * smooth(WORLD_RADIUS - 2, WORLD_RADIUS + 14, Math.hypot(x, z));
  const bed = -1.2 * (1 - smooth(-1, 1.5, waterDistance(x, z)));
  return hill + Math.max(mountains, mountain(x, z)) + bed;
}

/** Height of the drawn ground: the grid's triangle under (x, z), split as THREE.PlaneGeometry does. */
export function drawnHeight(x: number, z: number): number {
  const cell = GROUND_SIZE / GROUND_CELLS;
  const i = Math.floor((x + GROUND_SIZE / 2) / cell);
  const j = Math.floor((z + GROUND_SIZE / 2) / cell);
  const u = (x + GROUND_SIZE / 2) / cell - i;
  const v = (z + GROUND_SIZE / 2) / cell - j;
  const at = (di: number, dj: number) => height((i + di) * cell - GROUND_SIZE / 2, (j + dj) * cell - GROUND_SIZE / 2);
  return u + v <= 1 ? at(0, 0) + u * (at(1, 0) - at(0, 0)) + v * (at(0, 1) - at(0, 0))
    : at(1, 1) + (1 - u) * (at(0, 1) - at(1, 1)) + (1 - v) * (at(1, 0) - at(1, 1));
}

const inside = (x: number, z: number, box: typeof BRIDGE) =>
  Math.abs(x - box.at[0]) <= box.halfX && Math.abs(z - box.at[1]) <= box.halfZ;

const onDeck = (x: number, z: number) => DECKS.some((deck) => inside(x, z, deck));

/** Height of whatever León stands on: the terrain or a deck over it. */
export const groundHeight = (x: number, z: number) =>
  onDeck(x, z) ? Math.max(height(x, z), DECK_TOP) : height(x, z);

/** Water off the decks, or past the valley's border. */
export const isOpenWater = (x: number, z: number) =>
  Math.hypot(x, z) > WORLD_RADIUS || (!onDeck(x, z) && waterDistance(x, z) < 0.6);

/** Where León cannot step: water and the valley border. */
export function isBlocked(x: number, z: number): boolean {
  if (Math.hypot(x, z) > WORLD_RADIUS) return true;
  if (onDeck(x, z)) return false;
  // The cave's mountain is not climbed, and its stream is not waded.
  if (massif(x, z) > 0.5) return true;
  if (x < -33 && z < -9 && nearestSample(x, z).distance < 1.4) return true;
  // The terrain dips below the water surface this far out from the bank.
  return waterDistance(x, z) < 0.6;
}

export const zoneAt = (x: number, z: number): Zone | undefined =>
  ZONES.find(({ at, radius }) => Math.hypot(x - at[0], z - at[1]) <= radius);

/** The point on the paths closest to (x, z): lanterns turn their arm towards it. */
export function nearestPathPoint(x: number, z: number): Point {
  let best: Point = [0, 0];
  let bestDistance = Infinity;
  for (const line of PATHS) {
    for (let i = 1; i < line.length; i++) {
      const [ax, az] = line[i - 1];
      const [bx, bz] = line[i];
      const dx = bx - ax;
      const dz = bz - az;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
      const px = ax + dx * t;
      const pz = az + dz * t;
      const distance = Math.hypot(x - px, z - pz);
      if (distance < bestDistance) { bestDistance = distance; best = [px, pz]; }
    }
  }
  return best;
}
