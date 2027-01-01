// Where the valley's trees stand. Pure data: tests import it. The mountain has its own
// planting (mountain-scenery.ts).
import { PATHS, RIVER, WORLD_RADIUS, ZONES, distanceToLine, isOpenWater, shore, type Point } from './world.ts';
import { PARK_AT, PARK_TREES, nearPark } from './park-data.ts';
import { PLAZA, STANDS } from './layout.ts';
import { massif, nearestSample } from './mountain.ts';
import type { Tree } from './plaza.ts';

export interface Planted extends Tree { radius: number }

export function plantForest(): Planted[] {
  // Deterministic, so the map is the same on every load.
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const sown: Planted[] = [];
  const trunk = (at: Point, radius: number) =>
    sown.push({ at, radius, scale: 0.75 + radius, turn: random() * 6.28, kind: Math.floor(random() * 3) });

  // Trees around the calisthenics park, placed by hand so they screen it.
  for (const [dx, dz] of PARK_TREES) trunk([PARK_AT[0] + dx, PARK_AT[1] + dz], 0.35);

  // Forest around the valley.
  for (let tries = 0, planted = 0; planted < 150 && tries < 6000; tries++) {
    const angle = random() * Math.PI * 2;
    const radius = 10 + random() * (WORLD_RADIUS - 8);
    const x = Math.cos(angle) * radius;
    const z = Math.sin(angle) * radius;
    const clear = !nearPark(x, z, 2) && ZONES.every(({ at, radius: r }) => Math.hypot(x - at[0], z - at[1]) > r)
      && PATHS.every((path) => distanceToLine(x, z, path) > 3)
      && distanceToLine(x, z, RIVER) > 4 && z < shore(x) - 2.5 && !isOpenWater(x, z)
      && massif(x, z) < 0.2 && nearestSample(x, z).distance > 3
      && Math.hypot(x, z + 40) > 6 && STANDS.every(([sx, sz]) => Math.hypot(x - sx, z - sz) > 2.5);
    if (!clear) continue;
    // Trees never grow into each other or into the plaza props.
    if (sown.some(({ at }) => Math.hypot(x - at[0], z - at[1]) < 2.6)) continue;
    if (PLAZA.some(({ at }) => Math.hypot(x - at[0], z - at[1]) < 2.4)) continue;
    trunk([x, z], 0.25 + random() * 0.25);
    planted++;
  }
  return sown;
}
