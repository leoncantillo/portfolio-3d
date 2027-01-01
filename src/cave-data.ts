// The cave's footprint. Pure data: tests import it. Local metres: x to the right of the
// mouth, z out of the cave towards the visitor; tools/build_cave.py uses the same numbers.
import type { Point } from './world.ts';

/** Centre of the mouth on the ground. */
export const CAVE_AT: Point = [-38, -40];
/** It faces west, away from the village, so the walk round the spur reveals it. */
export const CAVE_TURN = -Math.PI / 2;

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

export interface Solid { x: number; z: number; halfX: number; halfZ: number; height: number }
const solid = (x0: number, x1: number, z0: number, z1: number, height: number): Solid =>
  ({ x: (x0 + x1) / 2, z: (z0 + z1) / 2, halfX: (x1 - x0) / 2, halfZ: (z1 - z0) / 2, height });

/** The facade, solid behind the door until the inside has its own space, and the props before it. */
export const CAVE_SOLIDS: Solid[] = [
  solid(-7, 7, -3.5, 0, 7),
  solid(-4.25, -2.95, 0.4, 0.65, 2), // notice
  solid(2.6, 3.2, 1, 1.6, 1), // robot
  solid(3.6, 4.4, 0.75, 1.55, 0.8), // crate
];

/** Where to stand at the door to read the skills. */
export const DOOR_SPOT: Point = toWorld(0, 2.6);
/** The leaves swing outward over this much ground; whoever stands there steps back first. */
export const SWEEP_CLEAR = 2.5;
export function inSweep(x: number, z: number) {
  const [lx, lz] = toLocal(x, z);
  return Math.abs(lx) < 2.4 && lz < SWEEP_CLEAR - 0.05;
}
/** The door stays open this close; it is wider than the reach so it never shuts on León. */
export const byDoor = (x: number, z: number) => Math.hypot(x - DOOR_SPOT[0], z - DOOR_SPOT[1]) < 3.8;
export const nearDoor = (x: number, z: number) => Math.hypot(x - DOOR_SPOT[0], z - DOOR_SPOT[1]) < 1.8;
