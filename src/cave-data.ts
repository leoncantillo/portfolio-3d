// The cave's footprint. Pure data: tests import it. Local metres: x to the right of the
// mouth, z out of the cave towards the visitor; tools/build_cave.py uses the same numbers.
import type { Point } from './world.ts';

/** Centre of the mouth on the ground; the cave faces the plaza. */
export const CAVE_AT: Point = [-25, -20];
export const CAVE_TURN = Math.atan2(25, 20);

export function toWorld(x: number, z: number): Point {
  const sin = Math.sin(CAVE_TURN);
  const cos = Math.cos(CAVE_TURN);
  return [CAVE_AT[0] + x * cos + z * sin, CAVE_AT[1] - x * sin + z * cos];
}

export function toLocal(x: number, z: number): Point {
  const sin = Math.sin(CAVE_TURN);
  const cos = Math.cos(CAVE_TURN);
  const dx = x - CAVE_AT[0];
  const dz = z - CAVE_AT[1];
  return [dx * cos - dz * sin, dx * sin + dz * cos];
}

/** Under the roof: the game opens the cave up like a doll's house. */
export function insideCave(x: number, z: number): boolean {
  const [lx, lz] = toLocal(x, z);
  return Math.abs(lx) < 3 && lz > -4.5 && lz < 0.2;
}

export interface Solid { x: number; z: number; halfX: number; halfZ: number; height: number }
const solid = (x0: number, x1: number, z0: number, z1: number, height: number): Solid =>
  ({ x: (x0 + x1) / 2, z: (z0 + z1) / 2, halfX: (x1 - x0) / 2, halfZ: (z1 - z0) / 2, height });

export const CAVE_SOLIDS: Solid[] = [
  solid(-5.5, -3, -5.5, 0, 4), // left wall
  solid(3, 5.5, -5.5, 0, 4), // right wall
  solid(-5.5, 5.5, -5.5, -4.5, 4), // back wall
  solid(-5.5, -2, -0.6, 0.4, 4), // rocks beside the mouth
  solid(2, 5.5, -0.6, 0.4, 4),
  solid(-1.8, 1.8, -4.5, -3.7, 0.9), // desk
  solid(2.2, 3, -3.2, -1.2, 2.2), // servers
  solid(-2.6, -1.9, 0.4, 1.6, 2.4), // open door
  solid(-4.25, -2.95, 0.4, 0.65, 2), // notice
  solid(2.6, 3.2, 1, 1.6, 1), // robot
  solid(3.6, 4.4, 0.75, 1.55, 0.8), // crate
];

/** Screen centres of the three monitors, one per skill group: [x, y, z] local. */
export const MONITORS = [[-1.2, 1.45, -4.1], [0, 1.45, -4.1], [1.2, 1.45, -4.1]] as const;
/** Where to stand to read each monitor. */
export const MONITOR_SPOTS: Point[] = [-1.4, 0, 1.4].map((x) => toWorld(x, -3));
