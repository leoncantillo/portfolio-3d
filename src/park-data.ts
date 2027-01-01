// The calisthenics park, west of the lake and away from the river: a surprise for whoever
// explores. No sign, no prompt. Pure data so Node can test it. tools/build_park.py uses the same offsets.
import type { Point } from './world.ts';

/** Centre of the park on the ground. */
export const PARK_AT: Point = [-28, 30];

/** Half the rubber pad, metres. Trees keep out of this area plus a margin. */
export const PARK_HALF = { x: 4, z: 3 };

/** Climbing cage: four wooden posts 2.5 m tall, 2.6 m wide, 2.4 m deep. The front (+z) is open so you can walk in. */
export const CAGE_POSTS: Point[] = [[-3.1, -1.2], [-3.1, 1.2], [-0.5, -1.2], [-0.5, 1.2]];

/** Rings hang from a cross bar inside the cage, at these offsets (x, z). */
export const RING_SPOTS: Point[] = [[-1.8, -0.4], [-1.8, 0.4]];

/** Parallel bars beside the cage: four posts, two bars 1.2 m high between them. */
export const PARALLEL_POSTS: Point[] = [[0.9, -1.0], [0.9, 1.0], [1.9, -1.0], [1.9, 1.0]];

/** Posts that block the way (metres from the centre). */
export const PARK_POSTS: Point[] = [...CAGE_POSTS, ...PARALLEL_POSTS];

/** Trees planted by hand around the park, so it hides from the plain view but stays easy to enter. */
export const PARK_TREES: Point[] = [[-6.5, -3.0], [-1.5, 4.5], [6.0, -4.5], [6.5, 3.0], [-1.0, -5.5]];

/** True when (x, z) is inside the park footprint, grown by `margin` metres. */
export function nearPark(x: number, z: number, margin = 0): boolean {
  return Math.abs(x - PARK_AT[0]) < PARK_HALF.x + margin && Math.abs(z - PARK_AT[1]) < PARK_HALF.z + margin;
}

/**
 * Solid bars, as [x1, z1, x2, z2, height] in metres from the centre. The cage sides and back and the
 * parallel bars block the way; the open front of the cage does not. The top frame sits above head height.
 */
export const BARS: [number, number, number, number, number][] = [
  ...[0.9, 1.6, 2.4].flatMap((h): [number, number, number, number, number][] => [
    [-3.1, -1.2, -3.1, 1.2, h],
    [-0.5, -1.2, -0.5, 1.2, h],
    [-3.1, 1.2, -0.5, 1.2, h],
  ]),
  [0.9, -1.0, 0.9, 1.0, 1.2],
  [1.9, -1.0, 1.9, 1.0, 1.2],
];
