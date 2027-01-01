import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BARS, PARK_AT, PARK_HALF, PARK_POSTS, PARK_TREES, nearPark } from '../src/park-data.ts';
import { PLAZA } from '../src/layout.ts';
import { isBlocked, distanceToLine, height, PATHS, RIVER, ZONES, shore } from '../src/world.ts';

test('the park stands on dry open ground, away from the river, the sea and the paths', () => {
  const [cx, cz] = PARK_AT;
  for (let dx = -PARK_HALF.x; dx <= PARK_HALF.x; dx += 1) for (let dz = -PARK_HALF.z; dz <= PARK_HALF.z; dz += 1) {
    const x = cx + dx, z = cz + dz;
    assert.ok(!isBlocked(x, z), `blocked at ${x}, ${z}`);
    assert.ok(Math.abs(height(x, z)) < 0.03, `ground pokes through the pad at ${x}, ${z}`);
    assert.ok(shore(x) - z > 4, `in the sea at ${x}, ${z}`);
    assert.ok(distanceToLine(x, z, RIVER) > 6, `too close to the river at ${x}, ${z}`);
    for (const path of PATHS) assert.ok(distanceToLine(x, z, path) > 2, `on a path at ${x}, ${z}`);
  }
});

test('posts and bars sit inside the footprint', () => {
  for (const [x, z] of PARK_POSTS) {
    assert.ok(Math.abs(x) <= PARK_HALF.x && Math.abs(z) <= PARK_HALF.z);
  }
  for (const [x1, z1, x2, z2] of BARS) {
    for (const [x, z] of [[x1, z1], [x2, z2]]) {
      assert.ok(Math.abs(x) <= PARK_HALF.x && Math.abs(z) <= PARK_HALF.z);
    }
  }
});

test('hand-planted trees stay outside the park and off the paths', () => {
  for (const [dx, dz] of PARK_TREES) {
    const x = PARK_AT[0] + dx, z = PARK_AT[1] + dz;
    assert.ok(!nearPark(x, z, 1.5), `tree inside the park at ${x}, ${z}`);
    assert.ok(!isBlocked(x, z), `tree on a blocked spot at ${x}, ${z}`);
    for (const path of PATHS) assert.ok(distanceToLine(x, z, path) > 3, `tree on a path at ${x}, ${z}`);
  }
});

test('lanterns light both sides of the park from outside the pad', () => {
  const near = PLAZA.filter(({ model, at: [x, z] }) => model === 'Lantern' && nearPark(x, z, 1));
  assert.equal(near.length, 2);
  for (const { at: [x, z] } of near) {
    assert.ok(!nearPark(x, z, 0.2) && !isBlocked(x, z));
    for (const [dx, dz] of PARK_TREES) assert.ok(Math.hypot(PARK_AT[0] + dx - x, PARK_AT[1] + dz - z) > 2, 'tree over a lantern');
  }
});

test('the map board stands beside the pad, clear of trees and lanterns', () => {
  const { at: [x, z] } = PLAZA.find(({ model }) => model === 'MapBoard')!;
  assert.ok(nearPark(x, z, 2) && !nearPark(x, z, 0.4));
  const around = [...PARK_TREES.map(([dx, dz]) => [PARK_AT[0] + dx, PARK_AT[1] + dz]),
    ...PLAZA.filter(({ model }) => model === 'Lantern').map(({ at }) => at)];
  for (const [ox, oz] of around) assert.ok(Math.hypot(ox - x, oz - z) > 2.4, `too close to ${ox}, ${oz}`);
});

test('the park is a short walk from the refuge: hobbies are part of who he is', () => {
  const refuge = ZONES.find((zone) => zone.id === 'refuge')!;
  assert.ok(Math.hypot(PARK_AT[0] - refuge.at[0], PARK_AT[1] - refuge.at[1]) < 22);
});
