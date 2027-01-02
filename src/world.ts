// Pure map geometry (metres, +x east, +z south): no three.js, so tests can import it.

export type Point = readonly [number, number];
import { BACK_TRAIL, CAVE_TRAIL, WATER_LEVEL, WORLD_RADIUS, inStream, mountain, trail, YARD } from './mountain.ts';
import { toLocal } from './cave-data.ts';
export { WATER_LEVEL, WORLD_RADIUS };
export interface Zone { id: string; name: string; at: Point; radius: number }

// In the order a visitor should meet them: projects, skills, about, contact.
export const ZONES: Zone[] = [
  { id: 'plaza', name: 'La plaza', at: [0, 0], radius: 9 },
  { id: 'workshop', name: 'El taller', at: [0, -31], radius: 10 },
  { id: 'cave', name: 'La cueva', at: [-44, -40], radius: 16 },
  { id: 'refuge', name: 'El refugio', at: [31, -2], radius: 9 },
  { id: 'dock', name: 'El muelle', at: [0, 38], radius: 10 },
];

const flatTrail = (knots: [number, number, number][]): Point[] => knots.map(([x, z]) => [x, z]);

export const PATHS: Point[][] = [
  flatTrail(CAVE_TRAIL),
  [[0, 0], [0, -10], [0, -30]],
  flatTrail(BACK_TRAIL),
  [[0, 0], [14, 2], [28, 0]],
  [[0, 0], [0, 10], [0, 28]],
  [[28, 0], [21, 10], [13, 21.5], [3, 22], [0, 26]],
];

export const RIVER: Point[] = [[-36, -10], [-22, 5], [-10, 15], [4, 18], [8, 25], [9, 34]];
/** Where the land ends in the south. */
export const shore = (x: number) => 30 + Math.sin(x * 0.13) * 2 + Math.sin(x * 0.31) * 0.8;
/** Wooden decks: the only places where León can stand over water. */
export const BRIDGE = { at: [0, 16.6] as Point, halfX: 1.8, halfZ: 3.8 };
export const FOOTBRIDGE = { at: [7, 22] as Point, halfX: 4, halfZ: 1.4 };
export const TRAIL_BRIDGE = { at: [-36, -19] as Point, halfX: 2.6, halfZ: 1.6 };
export const DOCK = { at: [0, 35] as Point, halfX: 1.4, halfZ: 8 };
export const DOCK_END = { at: [0, 42.5] as Point, halfX: 3.2, halfZ: 2.2 };
export const DECKS = [BRIDGE, FOOTBRIDGE, TRAIL_BRIDGE, DOCK, DOCK_END];
export const RIVER_HALF_WIDTH = 2.6;
/** The drawn ground: a square grid this wide, in this many cells a side. */
export const GROUND_CELLS = 216;
export const GROUND_SIZE = (124 / 160) * GROUND_CELLS;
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

/** How far (x, z) is from river water or the sea; negative means in it. */
const waterDistance = (x: number, z: number) =>
  Math.min(distanceToLine(x, z, RIVER) - RIVER_HALF_WIDTH, shore(x) - z);

export function height(x: number, z: number): number {
  // The workshop stands on a gentle rise, straight ahead of whoever arrives.
  const rise = 2 * (1 - smooth(8, 20, Math.hypot(x, z + 35)));
  // Waist-deep at most: León wades across.
  const river = -1.35 * (1 - smooth(-0.9, 1, distanceToLine(x, z, RIVER) - RIVER_HALF_WIDTH));
  const sea = -1.6 * smooth(-1.5, 2, z - shore(x));
  const ground = rise + mountain(x, z) + Math.min(river, sea);
  // Where the stream's bed joins the river they must not add up to a pit.
  return river < 0 && sea > -1.35 ? Math.max(ground, -1.35) : ground;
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

/** River, stream or sea, away from the decks. The terrain dips under the surface this far out. */
export const isOpenWater = (x: number, z: number) =>
  !onDeck(x, z) && (waterDistance(x, z) < 0.6 || inStream(x, z));

/** Where León cannot step: the sea, the mountain stream, the flanks and the valley border. */
export function isBlocked(x: number, z: number): boolean {
  if (onDeck(x, z)) return false;
  if (shore(x) - z < 0.6) return true;
  // The river is forded; the stream that falls from the peak is not.
  if (distanceToLine(x, z, RIVER) - RIVER_HALF_WIDTH >= 1 && inStream(x, z)) return true;
  // The trails and the clearing are walked however high they climb.
  const [lx, lz] = toLocal(x, z);
  if (trail(x, z)[0] < 3.2 || (lz > -0.3 && Math.abs(lx) < 12 && Math.hypot(x - YARD[0], z - YARD[1]) < 6.5)) return false;
  return Math.hypot(x, z) > WORLD_RADIUS || mountain(x, z) > 1.2;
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
