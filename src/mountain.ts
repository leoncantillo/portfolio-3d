// The mountain the cave is dug into, and the stream born at its peak. Pure data: tests import it.
import type { Point } from './world.ts';
import { toLocal } from './cave-data.ts';

export const PEAK: Point = [-35.2, -28.1];
const PEAK_HEIGHT = 20;
/** Surface of the river and the lake. */
export const WATER_LEVEL = -0.45;
/** From the spring to where the river starts on flat ground. */
export const STREAM: Point[] = [[-35.5, -27], [-36.8, -23], [-36, -21.5], [-36.4, -18], [-35.8, -14.5], [-36, -10]];

const smooth = (from: number, to: number, v: number) => {
  const t = Math.max(0, Math.min(1, (v - from) / (to - from)));
  return t * t * (3 - 2 * t);
};
const mix = (a: number, b: number, t: number) => a + (b - a) * t;

/** The slope before the stream cuts into it. Level ground in front of the cave's facade. */
export function massif(x: number, z: number): number {
  const distance = Math.hypot(x - PEAK[0], z - PEAK[1]);
  if (distance >= 22) return 0;
  const [lx, lz] = toLocal(x, z);
  // A notch under the facade; beside it the flanks come forward and embrace the front.
  const front = mix(smooth(2.3, 4, -lz), smooth(-6, 3, -lz), smooth(5.5, 10, Math.abs(lx)));
  let tall = PEAK_HEIGHT * (1 - smooth(2, 22, distance)) * front;
  // Terraces and gullies, so it reads as earth and not as a dome.
  const step = tall / 3.2;
  tall = mix(tall, 3.2 * (Math.floor(step) + smooth(0.3, 1, step % 1)), 0.55);
  const lumps = Math.sin(x * 0.9 + Math.sin(z * 0.7) * 2) * 0.55 + Math.sin(z * 1.3 - x * 0.4) * 0.35;
  // The river takes over on the flat: the slope fades out before it.
  const [rx, rz] = STREAM[STREAM.length - 1];
  return Math.max(0, tall + lumps * smooth(0.5, 4, tall)) * smooth(1.5, 5, Math.hypot(x - rx, z - rz));
}

/** Half the water ribbon's width, from the spring (0) to the river (1). */
export const streamHalfWidth = (t: number) => 0.6 + t * t * 1.4;

export interface Sample { x: number; z: number; level: number; along: number }

/** The water's surface every half metre: it never climbs. */
export const STREAM_SAMPLES: Sample[] = (() => {
  const samples: Sample[] = [];
  let level = Infinity;
  let along = 0;
  for (let i = 1; i < STREAM.length; i++) {
    const [ax, az] = STREAM[i - 1];
    const [bx, bz] = STREAM[i];
    const length = Math.hypot(bx - ax, bz - az);
    const pieces = Math.ceil(length / 0.5);
    for (let k = i === 1 ? 0 : 1; k <= pieces; k++) {
      const x = mix(ax, bx, k / pieces);
      const z = mix(az, bz, k / pieces);
      level = Math.max(WATER_LEVEL, Math.min(level, massif(x, z) - 0.4));
      samples.push({ x, z, level, along: along + (length * k) / pieces });
    }
    along += length;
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

/** The slope with the stream's bed cut into it and a bank on each side. */
export function mountain(x: number, z: number): number {
  const tall = massif(x, z);
  if (x > -31 || x < -41 || z < -31 || z > -9) return tall;
  const { sample, distance } = nearestSample(x, z);
  if (distance >= 3.5) return tall;
  const bed = sample.level - 0.75;
  const bank = Math.max(tall, sample.level + 0.3);
  // Where the stream meets the flat the banks fade into the river's own.
  const raised = mix(tall, mix(bed, mix(bank, tall, smooth(2, 3.5, distance)), smooth(1.1, 2.1, distance)),
    smooth(-0.9, -0.1, sample.level));
  return raised;
}
