// The calisthenics park, west of the lake: a surprise for whoever explores. No sign, no prompt.
// Pure data so Node can test it. tools/build_park.py uses the same offsets.
import type { Point } from './world.ts';

/** Centre of the park on the ground. */
export const PARK_AT: Point = [-19, 31];

/** Climbing cage: four corner posts, 2.5 m tall, 2.4 m square. */
export const CAGE_POSTS: Point[] = [[-3.0, -1.2], [-3.0, 1.2], [-0.6, -1.2], [-0.6, 1.2]];

/** Parallel bars beside the cage: four posts, two bars between them. */
export const PARALLEL_POSTS: Point[] = [[0.9, -1.0], [0.9, 1.0], [1.9, -1.0], [1.9, 1.0]];

/** Posts that block the way (metres from the centre). */
export const PARK_POSTS: Point[] = [...CAGE_POSTS, ...PARALLEL_POSTS];

/** Half the footprint of the park, metres. */
export const PARK_HALF = { x: 4, z: 3 };
