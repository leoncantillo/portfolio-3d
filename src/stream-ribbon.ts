// The stream's surface as rows of three points across. Pure data: tests import it.
import { STREAM_SAMPLES, streamHalfWidth } from './mountain.ts';
import { drawnHeight } from './world.ts';

export interface RibbonRow { points: [number, number, number][]; along: number; steep: number }

export const STREAM_RIBBON: RibbonRow[] = STREAM_SAMPLES.map((sample, i) => {
  const before = STREAM_SAMPLES[Math.max(0, i - 1)];
  const after = STREAM_SAMPLES[Math.min(STREAM_SAMPLES.length - 1, i + 1)];
  const length = Math.hypot(after.x - before.x, after.z - before.z) || 1;
  const half = streamHalfWidth(i / (STREAM_SAMPLES.length - 1));
  const [sx, sz] = [(-(after.z - before.z) / length) * half, ((after.x - before.x) / length) * half];
  return {
    along: sample.along,
    steep: Math.min(0.85, Math.max(0, (before.level - after.level) / length - 0.4)),
    points: [1, 0, -1].map((side): [number, number, number] => {
      const x = sample.x + sx * side;
      const z = sample.z + sz * side;
      // The middle rides over the drawn ground where the coarse grid rises above the bed;
      // the edges may sink into the banks.
      const level = sample.level + 0.03;
      return [x, Math.abs(side) ? level : Math.max(level, drawnHeight(x, z) + 0.12), z];
    }),
  };
});
