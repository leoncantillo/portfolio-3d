// How far along the line from León to the camera it can go before entering the mountain.
import { toLocal } from './cave-data.ts';
import { massif } from './mountain.ts';
import { height } from './world.ts';

interface Spot { x: number; y: number; z: number }
const STEPS = 20;

export function cameraReach(from: Spot, to: Spot): number {
  for (let i = 1; i <= STEPS; i++) {
    const t = i / STEPS;
    const x = from.x + (to.x - from.x) * t;
    const y = from.y + (to.y - from.y) * t;
    const z = from.z + (to.z - from.z) * t;
    const [lx, lz] = toLocal(x, z);
    const facade = Math.abs(lx) < 7 && lz > -3.5 && lz < 0.3 && y < height(x, z) + 6.5;
    if (facade || (massif(x, z) > 0 && y < height(x, z) + 0.5)) return Math.max(0.25, t - 1.5 / STEPS);
  }
  return 1;
}
