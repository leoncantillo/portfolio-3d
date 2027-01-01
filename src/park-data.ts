// The calisthenics park, in the woods west of the lake: a surprise for whoever explores. No sign, no prompt.
// Pure data so Node can test it. tools/build_park.py models the same numbers.
// Layout taken from the reference photo: pull-up bars in an L (low, high, medium), a pair of
// parallel bars in front of the low end, and a pair of parallettes in front of the corner.
import type { Point } from './world.ts';

/** Centre of the park, where the ground is flat under the whole pad. */
export const PARK_AT: Point = [-27, 28];

/** Half the rubber pad, metres. Trees keep out of this area plus a margin. */
export const PARK_HALF = { x: 4, z: 3 };

/** Pull-up posts, as [x, z, height] from the centre. The third one is the corner of the L. */
export const PARK_POSTS: [number, number, number][] = [
  [-1.95, -1.85, 1.4], [-0.25, -1.85, 2.65], [1.95, -1.85, 2.65], [1.95, 0.15, 2.45],
];

/** Bars low enough to walk into, as [x1, z1, x2, z2, height]. The pull-up bars pass over León's head. */
export const BARS: [number, number, number, number, number][] = [
  [-1.95, -1.85, -0.25, -1.85, 1.2],
  // Parallel bars.
  [-2.15, 0.35, -2.15, 2.15, 1.15],
  [-1.5, 0.35, -1.5, 2.15, 1.15],
  // Parallettes.
  [-0.1, 1.45, 1.3, 1.45, 0.35],
  [-0.1, 2.0, 1.3, 2.0, 0.35],
];

/** Trees planted by hand around the park, so it hides from the plain view but stays easy to enter. */
export const PARK_TREES: Point[] = [[6.2, -3.4], [6.6, 1.4], [2.2, -5.4], [-2.8, -5.2], [3.4, 5.4]];

/** True when (x, z) is inside the park footprint, grown by `margin` metres. */
export function nearPark(x: number, z: number, margin = 0): boolean {
  return Math.abs(x - PARK_AT[0]) < PARK_HALF.x + margin && Math.abs(z - PARK_AT[1]) < PARK_HALF.z + margin;
}
