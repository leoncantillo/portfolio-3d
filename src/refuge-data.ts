// Where the refuge's pieces stand (models from tools/build_refuge.py).
import type { Point } from './world.ts';

export const HOUSE_AT: Point = [35, -5];
/** The house looks at whoever arrives along the path. */
export const HOUSE_TURN = Math.atan2(28 - HOUSE_AT[0], 0 - HOUSE_AT[1]);
export const CAMPFIRE_AT: Point = [30, 3];
/** Three steps of the journey, on the way from the plaza. */
export const MILESTONES: Point[] = [[18, -1], [22, -1.7], [26, -2.3]];
