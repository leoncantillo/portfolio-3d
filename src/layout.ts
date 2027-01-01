// Where everything in the plaza stands (metres). Pure data: tests import it.
import type { Point } from './world.ts';

export interface Prop {
  model: 'GreatTree' | 'Fountain' | 'Bench' | 'Lantern' | 'Signpost' | 'Kiosk' | 'Rock' | 'Bush' | 'Mushrooms' | 'MapBoard';
  at: Point;
  turn?: number;
  scale?: number;
  /** Collision circle; props without it can be walked through. */
  solid?: number;
}

const prop = (model: Prop['model'], x: number, z: number, extra: Partial<Prop> = {}): Prop =>
  ({ model, at: [x, z], ...extra });

/** Collision circle of a lantern: the post and the battery at its foot. */
const LANTERN = 0.45;

export const PLAZA: Prop[] = [
  prop('GreatTree', -5.2, -7.4, { solid: 1.3 }),
  prop('Fountain', 4.8, 4.4, { solid: 1.7 }),
  prop('Kiosk', 5.6, -4.6, { turn: -0.5, solid: 1.2 }),
  prop('Signpost', 3.7, 2.2, { solid: 0.2 }),
  prop('Bench', -4.2, 3.6, { turn: 2.3, solid: 0.7 }),
  prop('Bench', 8.2, 5.6, { turn: -2, solid: 0.7 }),
  prop('Bench', -7.4, -1.2, { turn: 1.4, solid: 0.7 }),
  // Three lanterns in the plaza; the rest line the paths out of it, about every 9 m.
  ...[[3.9, -3.4], [-2.4, 1.9], [8.2, -0.8],
    [1.9, 7], [-2.2, 9.5], [16.75, 17.1],
    [-15.2, -8.8], [-20.1, -17.4], [10.7, -0.2], [20.8, 2.7], [-0.3, -18.1], [5.1, -27]]
    .map(([x, z]) => prop('Lantern', x, z, { solid: LANTERN })),
  // Two more light the calisthenics park, one on each long side, with the arm over the pad.
  prop('Lantern', -28.4, 24.3, { turn: -Math.PI / 2, solid: LANTERN }),
  prop('Lantern', -25.4, 31.7, { turn: Math.PI / 2, solid: LANTERN }),
  // The map waits at the park, where a visitor may be lost; the plaza already has the signpost.
  // Built in mapboard.ts, with its own collider, not in the GLB.
  prop('MapBoard', -24, 24.1, { turn: -0.4 }),
  prop('Mushrooms', -3.4, -6.3),
  prop('Mushrooms', -6.9, -8.6, { scale: 1.3 }),
  prop('Mushrooms', 6.6, 6.3, { scale: 0.8 }),
  prop('Rock', -8.6, 4.4, { scale: 1.2, solid: 0.9 }),
  prop('Rock', 8.8, -7, { turn: 2, solid: 0.75 }),
  prop('Rock', 3.4, 8.8, { turn: 4, scale: 0.6, solid: 0.45 }),
  ...[[-8.9, 2.9, 1], [-7.6, 6.2, 0.8], [7.6, -6, 1.1], [7, 8.3, 0.9], [-8.4, -8.8, 1.2], [3, -8.5, 0.8]]
    .map(([x, z, scale]) => prop('Bush', x, z, { scale })),
];

/** Workshop stands: one per project, each standing on a bench (see scenery.ts). */
export const STANDS: Point[] = [[27, -7], [27, -3], [31, 7], [31, 4], [35, 4], [31, -10]];

/** Where to stand to use the PC at the plaza's kiosk (settings). */
export const KIOSK_SPOT: Point = [5.6, -2.8];
