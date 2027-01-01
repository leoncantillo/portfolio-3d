// The calisthenics park, west of the lake and away from the river: a surprise for whoever
// explores. No sign, no prompt. Pure data so Node can test it. tools/build_park.py uses the same
// numbers, with the depth axis (dz here, Blender -y) flipped.
// Layout copied from the reference: a row of four posts, low bar at one end, high bars, and
// stretch hoops in front, over a black rubber pad.
import type { Point } from './world.ts';

/** Centre of the park on the ground. */
export const PARK_AT: Point = [-28, 30];

/** Half the rubber pad, metres. Trees keep out of this area plus a margin. */
export const PARK_HALF = { x: 4, z: 3 };

/** Posts of the row, metres from the centre. The first is 1.3 m tall, the others 2.3 m. */
export const PARK_POSTS: Point[] = [[-3.0, 0.6], [-1.0, 0.6], [1.5, 0.6], [3.0, 0.6]];

/** Rings hang from the high bar between the second and third post, centre at 1.9 m. */
export const RING_SPOTS: Point[] = [[-0.3, 0.6], [0.4, 0.6]];

/**
 * Solid bars, as [x1, z1, x2, z2, height]. The low bar, and the tops of the stretch hoops, block the way.
 * The high bars sit above head height, so they are not solid.
 */
export const BARS: [number, number, number, number, number][] = [
  [-3.0, 0.6, -1.0, 0.6, 1.1],
  // Tall stretch hoops (top at 0.75 m) and low ones (top at 0.4 m), about 1.2 m in front of the row.
  [-2.2, 1.8, -2.2, 2.6, 0.75],
  [-1.4, 1.8, -1.4, 2.6, 0.75],
  [1.6, 1.8, 1.6, 2.6, 0.4],
  [2.4, 1.8, 2.4, 2.6, 0.4],
];

/** Trees planted by hand around the park, so it hides from the plain view but stays easy to enter. */
export const PARK_TREES: Point[] = [[-6.5, -3.0], [-1.5, 4.5], [6.0, -4.5], [6.5, 3.0], [-1.0, -5.5]];

/** True when (x, z) is inside the park footprint, grown by `margin` metres. */
export function nearPark(x: number, z: number, margin = 0): boolean {
  return Math.abs(x - PARK_AT[0]) < PARK_HALF.x + margin && Math.abs(z - PARK_AT[1]) < PARK_HALF.z + margin;
}
