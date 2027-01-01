// The terrain's relief: the valley's rim, the cave's mountain with its trails, and the
// stream born at its peak. Pure data: tests import it.
import type { Point } from './world.ts';
import { toLocal } from './cave-data.ts';

export const WORLD_RADIUS = 46;
/** Surface of the river and the sea. */
export const WATER_LEVEL = -0.45;
/** Height of the clearing in front of the cave. */
export const CAVE_FLOOR = 5.5;
export const PEAK: Point = [-25, -41];
/** Middle of the clearing, where the facade shows itself. */
export const YARD: Point = [-44, -40];

/** A point of a ridge or a trail: [x, z, height]. */
type Knot = [number, number, number];

/** The trails up the mountain: from the plaza round the spur, and from the workshop round the back. */
export const CAVE_TRAIL: Knot[] = [[0, 0, 0], [-10, -6, 0], [-18, -14, 0], [-29, -17, 0], [-40, -20, 0],
  [-50, -23, 2], [-54, -31, 3.8], [-49, -39, 5.2], [-43, -40, 5.5]];
export const BACK_TRAIL: Knot[] = [[0, -22, 0], [-10, -27, 0], [-13, -36, 0.3], [-14, -48, 1.4], [-26, -56, 3.2], [-40, -55, 4.6],
  [-49, -48, 5.4], [-46, -41, 5.5], [-43, -40, 5.5]];

/** Ridges as [knots, reach]: the slope fades out `reach` metres from the crest. */
const RIDGES: [Knot[], number][] = [
  // The outer rim, which joins the valley's own mountains.
  [[[-66, -18, 11], [-66, -44, 20], [-56, -64, 25], [-36, -71, 23], [-16, -68, 18], [0, -58, 12]], 15],
  // The peak, between the village and the cave.
  [[[-27, -31, 16], [-25, -41, 27], [-23, -49, 19]], 17],
  // Its shoulders, running down to the north.
  [[[-25, -41, 22], [-13, -52, 16], [-1, -57, 12]], 13],
  [[[-27, -45, 22], [-38, -61, 22], [-48, -70, 20]], 14],
  // The spur that hides the cave until the last bend.
  [[[-25, -34, 19], [-34, -30, 17], [-45, -29, 15]], 10],
  // Foothills towards the river.
  [[[-64, -12, 8], [-54, -13, 6], [-46, -12, 3]], 10],
];

/** From the spring at the peak to where the river starts on flat ground. */
export const STREAM: Point[] = [[-26, -40], [-30.5, -37], [-28.5, -33], [-33.5, -30.5], [-32, -26.5],
  [-37, -24], [-34.5, -21.5], [-36, -19], [-37, -14.5], [-36, -10]];

const smooth = (from: number, to: number, v: number) => {
  const t = Math.max(0, Math.min(1, (v - from) / (to - from)));
  return t * t * (3 - 2 * t);
};
const mix = (a: number, b: number, t: number) => a + (b - a) * t;

const hash = (i: number, j: number) => {
  const v = Math.sin(i * 127.1 + j * 311.7) * 43758.5453;
  return v - Math.floor(v);
};
/** Smooth value noise, -1..1. */
export function noise(x: number, z: number): number {
  const i = Math.floor(x);
  const j = Math.floor(z);
  const u = smooth(0, 1, x - i);
  const v = smooth(0, 1, z - j);
  return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v) * 2 - 1;
}

/** Nearest point of a line of knots: how far, and the height there. */
function along(x: number, z: number, knots: Knot[]): [number, number] {
  let distance = Infinity;
  let tall = 0;
  for (let i = 1; i < knots.length; i++) {
    const [ax, az, ah] = knots[i - 1];
    const [bx, bz, bh] = knots[i];
    const t = Math.max(0, Math.min(1, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)));
    const away = Math.hypot(x - ax - t * (bx - ax), z - az - t * (bz - az));
    if (away < distance) { distance = away; tall = mix(ah, bh, t); }
  }
  return [distance, tall];
}

/** Distance to the closest mountain trail, and the trail's height there. */
export function trail(x: number, z: number): [number, number] {
  const a = along(x, z, CAVE_TRAIL);
  const b = along(x, z, BACK_TRAIL);
  return a[0] <= b[0] ? a : b;
}

/**
 * The slope behind the facade, in the cave's own frame. tools/build_cave.py was fitted to
 * this profile (with the cave at its first spot), so the banks stay buried.
 */
function cirque(lx: number, lz: number): number {
  const distance = Math.hypot(lx, lz + 13);
  if (distance >= 22) return 0;
  const front = mix(smooth(2.3, 4, -lz), smooth(-6, 3, -lz), smooth(5.5, 10, Math.abs(lx)));
  let tall = 20 * (1 - smooth(2, 22, distance)) * front;
  const step = tall / 3.2;
  tall = mix(tall, 3.2 * (Math.floor(step) + smooth(0.3, 1, step % 1)), 0.55);
  const sin = Math.sin(Math.atan2(25, 20));
  const cos = Math.cos(Math.atan2(25, 20));
  const x = -25 + lx * cos + lz * sin;
  const z = -20 - lx * sin + lz * cos;
  const lumps = Math.sin(x * 0.9 + Math.sin(z * 0.7) * 2) * 0.55 + Math.sin(z * 1.3 - x * 0.4) * 0.35;
  return Math.max(0, tall + lumps * smooth(0.5, 4, tall));
}

/** The valley's rim, with hills along its crest. It opens to the sea, and steps back in the west. */
function rim(x: number, z: number): number {
  const west = smooth(-6, -20, x) * smooth(6, -8, z);
  const start = WORLD_RADIUS + 26 * west;
  const rise = smooth(start - 2, start + 14, Math.hypot(x, z));
  const crest = 13 + noise(x * 0.07, z * 0.07) * 6 + noise(x * 0.17, z * 0.17) * 2.5;
  return crest * rise * (1 - smooth(16, 30, z));
}

/** The relief before the stream cuts into it. */
export function massif(x: number, z: number): number {
  let tall = rim(x, z);
  if (x > 14 || z > 6) return tall;
  let ridges = 0;
  for (const [knots, reach] of RIDGES) {
    const [distance, height] = along(x, z, knots);
    if (distance < reach) ridges = Math.max(ridges, height * smooth(0, 1, 1 - distance / reach));
  }
  // Gullies and knolls: strong up high, faint at the foot.
  ridges += (noise(x * 0.16, z * 0.16) * 2.6 + noise(x * 0.42, z * 0.42) * 1.1) * smooth(2, 12, ridges)
    + noise(x * 0.9, z * 0.9) * 0.4 * smooth(1, 4, ridges);
  tall = Math.max(tall, ridges, 0);
  const [lx, lz] = toLocal(x, z);
  // Behind the facade the slope is the one it was modelled against.
  const behind = cirque(lx, lz);
  if (behind > 0) tall = Math.max(tall, CAVE_FLOOR * smooth(22, 16, Math.hypot(lx, lz + 13)) + behind);
  // The clearing, and the notch under the facade.
  const yard = Math.hypot(x - YARD[0], z - YARD[1]);
  const open = lz > 0 ? smooth(6.5, 9.5, yard) : Math.max(smooth(2.3, 4, -lz), smooth(5.5, 10, Math.abs(lx)));
  tall = mix(CAVE_FLOOR, tall, open);
  const [away, floor] = trail(x, z);
  return mix(floor, tall, smooth(3.2, 8, away));
}

/** Half the water ribbon's width, from the spring (0) to the river (1); it swells and narrows. */
export const streamHalfWidth = (t: number) => 0.55 + t * t * 1.3 + Math.sin(t * 37) * 0.18;

export interface Sample { x: number; z: number; level: number; along: number }

/** A smooth curve through the course's points (Catmull-Rom). */
function course(i: number, t: number): Point {
  const p = (k: number) => STREAM[Math.max(0, Math.min(STREAM.length - 1, k))];
  const [a, b, c, d] = [p(i - 2), p(i - 1), p(i), p(i + 1)];
  return [0, 1].map((k) => 0.5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * t * t
    + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * t * t * t)) as unknown as Point;
}

/** Height of each step of the cascade. */
const FALL = 3.2;

/** The water's surface every half metre: pools and falls, and it never climbs. */
export const STREAM_SAMPLES: Sample[] = (() => {
  const samples: Sample[] = [];
  let level = Infinity;
  let along = 0;
  let last = STREAM[0];
  for (let i = 1; i < STREAM.length; i++) {
    const pieces = Math.ceil(Math.hypot(STREAM[i][0] - STREAM[i - 1][0], STREAM[i][1] - STREAM[i - 1][1]) / 0.45);
    for (let k = i === 1 ? 0 : 1; k <= pieces; k++) {
      const [x, z] = course(i, k / pieces);
      const free = (massif(x, z) - 0.4) / FALL;
      const stepped = FALL * (Math.floor(free) + smooth(0.7, 1, free - Math.floor(free)));
      level = Math.max(WATER_LEVEL, Math.min(level, stepped));
      along += Math.hypot(x - last[0], z - last[1]);
      last = [x, z];
      samples.push({ x, z, level, along });
    }
  }
  samples[samples.length - 1].level = WATER_LEVEL;
  return samples;
})();

export function nearestSample(x: number, z: number): { sample: Sample; distance: number } {
  let sample = STREAM_SAMPLES[0];
  let distance = Infinity;
  for (const candidate of STREAM_SAMPLES) {
    const away = Math.hypot(x - candidate.x, z - candidate.z);
    if (away < distance) { distance = away; sample = candidate; }
  }
  return { sample, distance };
}

const nearStream = (x: number, z: number) => x < -20 && x > -42 && z < -8 && z > -45;
/** Wading distance: closer than this to the stream's middle is water. */
export const inStream = (x: number, z: number) => nearStream(x, z) && nearestSample(x, z).distance < 2;

/** The relief with the stream's bed cut into it and a bank on each side. */
export function mountain(x: number, z: number): number {
  const tall = massif(x, z);
  if (!nearStream(x, z)) return tall;
  const { sample, distance } = nearestSample(x, z);
  if (distance >= 3.5) return tall;
  const bed = sample.level - 0.75;
  const bank = Math.max(tall, sample.level + 0.3);
  return mix(tall, mix(bed, mix(bank, tall, smooth(2, 3.5, distance)), smooth(1.1, 2.1, distance)),
    smooth(-0.9, -0.1, sample.level));
}
