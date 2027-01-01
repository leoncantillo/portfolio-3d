import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PARK_AT, PARK_HALF, PARK_POSTS } from '../src/park-data.ts';
import { isBlocked, distanceToLine, PATHS, LAKE } from '../src/world.ts';

test('the park stands on dry open ground west of the lake, off the paths', () => {
  const [cx, cz] = PARK_AT;
  for (let dx = -PARK_HALF.x; dx <= PARK_HALF.x; dx += 1) for (let dz = -PARK_HALF.z; dz <= PARK_HALF.z; dz += 1) {
    const x = cx + dx, z = cz + dz;
    assert.ok(!isBlocked(x, z), `blocked at ${x}, ${z}`);
    assert.ok(Math.hypot(x - LAKE.at[0], z - LAKE.at[1]) > LAKE.radius + 1, `in the water at ${x}, ${z}`);
    for (const path of PATHS) assert.ok(distanceToLine(x, z, path) > 2, `on a path at ${x}, ${z}`);
  }
});

test('the posts sit inside the footprint', () => {
  for (const [x, z] of PARK_POSTS) {
    assert.ok(Math.abs(x) <= PARK_HALF.x && Math.abs(z) <= PARK_HALF.z);
  }
});
