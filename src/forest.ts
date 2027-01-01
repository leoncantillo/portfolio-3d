// Where the forest's trees stand. Pure data: tests import it.
// The sowing ignores the cave's mountain and weeds it afterwards, so that reshaping the
// mountain never reshuffles the rest of the valley.
import { LAKE, PATHS, RIVER, WORLD_RADIUS, ZONES, distanceToLine, isBlocked, isOpenWater, type Point } from './world.ts';
import { PARK_AT, PARK_TREES, nearPark } from './park-data.ts';
import { PLAZA } from './layout.ts';
import { toLocal } from './cave-data.ts';
import { nearestSample } from './mountain.ts';
import type { Tree } from './plaza.ts';

export interface Planted extends Tree { radius: number }

// The sowing keeps clear of the cave zone as it was first.
const SOWING_ZONES = ZONES.map((zone) => (zone.id === 'cave' ? { ...zone, at: [-27, -22] as Point } : zone));

/** Room for the cave: its facade, its front yard and its stream. */
function clearOfCave(x: number, z: number) {
  const [lx, lz] = toLocal(x, z);
  return !isBlocked(x, z) && !(Math.abs(lx) < 8.5 && lz > -6 && lz < 8) && nearestSample(x, z).distance > 2.6
    && PLAZA.every(({ at }) => Math.hypot(x - at[0], z - at[1]) >= 2.4);
}

export function plantForest(): Planted[] {
  // Deterministic, so the map is the same on every load.
  let seed = 7;
  const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const sown: Planted[] = [];
  const trunk = (at: Point, radius: number) =>
    sown.push({ at, radius, scale: 0.75 + radius, turn: random() * 6.28, kind: Math.floor(random() * 3) });

  // The tall tree by the tower.
  trunk([5, -38], 0.55);

  // Trees around the calisthenics park, placed by hand so they screen it.
  for (const [dx, dz] of PARK_TREES) trunk([PARK_AT[0] + dx, PARK_AT[1] + dz], 0.35);

  // Forest around the valley.
  for (let planted = 0; planted < 150;) {
    const angle = random() * Math.PI * 2;
    const radius = 10 + random() * (WORLD_RADIUS - 8);
    const x = Math.cos(angle) * radius;
    const z = Math.sin(angle) * radius;
    const clear = !nearPark(x, z, 2) && SOWING_ZONES.every(({ at, radius: r }) => Math.hypot(x - at[0], z - at[1]) > r)
      && PATHS.every((path) => distanceToLine(x, z, path) > 3)
      && distanceToLine(x, z, RIVER) > 4 && Math.hypot(x - LAKE.at[0], z - LAKE.at[1]) > LAKE.radius + 2
      && !isOpenWater(x, z);
    if (!clear) continue;
    // Trees never grow into each other or into the plaza props.
    if (sown.some(({ at }) => Math.hypot(x - at[0], z - at[1]) < 2.6)) continue;
    if (PLAZA.some(({ at }) => Math.hypot(x - at[0], z - at[1]) < 2.4)) continue;
    trunk([x, z], 0.25 + random() * 0.25);
    planted++;
  }
  return sown.filter(({ at }) => clearOfCave(...at));
}
