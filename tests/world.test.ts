import assert from 'node:assert/strict';
import { test } from 'node:test';
import { DECK_TOP, DOCK, LAKE, PATHS, WATER_LEVEL, WORLD_RADIUS, ZONES, groundHeight, height, isBlocked, zoneAt } from '../src/world.ts';

test('every path is walkable from end to end', () => {
  for (const path of PATHS) {
    for (let i = 1; i < path.length; i++) {
      for (let t = 0; t <= 1; t += 0.01) {
        const x = path[i - 1][0] + (path[i][0] - path[i - 1][0]) * t;
        const z = path[i - 1][1] + (path[i][1] - path[i - 1][1]) * t;
        assert.equal(isBlocked(x, z), false, `blocked at ${x.toFixed(1)}, ${z.toFixed(1)}`);
      }
    }
  }
});

test('paths reach all five zones', () => {
  const reached = new Set(PATHS.flat().map(([x, z]) => zoneAt(x, z)?.id));
  for (const { id } of ZONES) assert.ok(reached.has(id), `${id} unreachable`);
});

test('water and the valley border block', () => {
  assert.equal(isBlocked(...LAKE.at), true);
  assert.equal(isBlocked(60, 0), true);
  assert.equal(isBlocked(-10, 15), true);
});

test('the dock is reachable straight from the plaza', () => {
  for (let z = 0; z <= DOCK.at[1] + DOCK.halfZ; z += 0.1) assert.equal(isBlocked(0, z), false, `blocked at z=${z.toFixed(1)}`);
  assert.equal(isBlocked(DOCK.halfX + 0.5, DOCK.at[1]), true);
});

test('León can never stand below the water surface', () => {
  for (let x = -WORLD_RADIUS; x <= WORLD_RADIUS; x += 0.2) {
    for (let z = -WORLD_RADIUS; z <= WORLD_RADIUS; z += 0.2) {
      if (!isBlocked(x, z)) assert.ok(groundHeight(x, z) > WATER_LEVEL, `under water at ${x.toFixed(1)}, ${z.toFixed(1)}`);
    }
  }
});

test('on the dock León stands on the planks, not on the lake bed', () => {
  assert.ok(height(...DOCK.at) < WATER_LEVEL);
  assert.equal(groundHeight(...DOCK.at), DECK_TOP);
});
