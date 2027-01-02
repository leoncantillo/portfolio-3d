// The room inside the cave: its own small space, in metres from its centre. Pure data for tests.
import type { Point } from './world.ts';

/** Far from the village, so nothing painted by map position (the lamps' pools) reaches it. */
export const ROOM_AT = 400;
export const HALF_X = 5;
export const HALF_Z = 4;
const BODY = 0.35;

export interface Box { x0: number; x1: number; z0: number; z1: number }
const box = (x0: number, x1: number, z0: number, z1: number): Box => ({ x0, x1, z0, z1 });
/** The furniture, as tools/build_cave_room.py places it. */
export const ROOM_SOLIDS: Box[] = [
  box(-2.2, 2.2, -4, -2.9), // desk
  box(0.45, 1.25, -2.9, -2.56), // chair
  box(-5, -2.4, -4, -3.4), // bookcase
  box(-5, -3.75, -3.4, -1.55), // coffee
  box(-5, -3.35, -1.55, 1.05), // sofa
  box(-5, -3.15, 1.05, 2.5), // beanbag
  box(-5, -3.7, 2.5, 3.9), // pizza
  box(2.3, 5, -4, -2.95), // racks
  box(3.8, 5, -2.95, -2.1),
  box(3.2, 5, -2.1, 0.3), // old monitors
  box(3.3, 5, 0.3, 1.7), // robot
  box(3.3, 5, 1.7, 3.9), // crates
];

/** León comes in at the open front and leaves from there. */
export const ARRIVAL: Point = [0, 2.8];
export const DESK_SPOT: Point = [0, -2.2];
export const nearDesk = (x: number, z: number) => Math.hypot(x - DESK_SPOT[0], z - DESK_SPOT[1]) < 1.8;
export const SCREENS = [[-1.3, 1.5, -3.5], [0, 1.55, -3.5], [1.3, 1.5, -3.5]] as const;

export function roomBlocked(x: number, z: number, solids: Box[] = ROOM_SOLIDS): boolean {
  if (Math.abs(x) > HALF_X - BODY || z < -HALF_Z + BODY || z > HALF_Z - 0.1) return true;
  return solids.some((s) => x > s.x0 - BODY && x < s.x1 + BODY && z > s.z0 - BODY && z < s.z1 + BODY);
}

/** One step, sliding along whatever is in the way. */
export function roomStep([x, z]: Point, dx: number, dz: number): Point {
  const nx = roomBlocked(x + dx, z) ? x : x + dx;
  return [nx, roomBlocked(nx, z + dz) ? z : z + dz];
}

/**
 * How far the camera stands from the room's middle so the whole of it fits the screen.
 * `fov` is vertical, in degrees; a phone held upright is limited by the width.
 */
export function roomDistance(aspect: number, fov: number): number {
  const slope = Math.tan((fov * Math.PI) / 360);
  return Math.max((HALF_X + 0.3) / (slope * aspect), 3 / slope) + HALF_Z;
}

/** Seconds the whole room is shown before an upright screen comes closer to León. */
const OVERVIEW = 2.5;

/**
 * The camera's distance as a share of the one that fits the whole room: a phone held
 * upright would see it tiny, so it closes in after a look around. `zoom` is the player's.
 */
export function roomZoom(aspect: number, zoom: number, seconds: number): number {
  const near = aspect < 1 && seconds > OVERVIEW ? 0.55 : 1;
  return Math.min(1.25, Math.max(0.35, near * zoom));
}
