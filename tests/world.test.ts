import assert from 'node:assert/strict';
import { test } from 'node:test';
import { drawnHeight, RIVER_HALF_WIDTH, RIVER, DECK_TOP, DOCK, DOCK_END, PATHS, WATER_LEVEL, WORLD_RADIUS, ZONES, groundHeight, height, isBlocked, zoneAt, distanceToLine } from '../src/world.ts';
import { PLAZA } from '../src/layout.ts';
import { createTrail } from '../src/trail.ts';
import { readStick } from '../src/stick.ts';
import { MAP_VIEW, toMap, toPercent } from '../src/mapview.ts';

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
  assert.equal(isBlocked(0, 60), true); // the open sea
  assert.equal(isBlocked(60, 0), true);
  assert.equal(isBlocked(-10, 15), false); // the river is forded
  assert.equal(isBlocked(9, 34), true); // its mouth is the sea
});

test('the dock is reachable straight from the plaza, out over the sea', () => {
  for (let z = 0; z <= DOCK_END.at[1]; z += 0.1) assert.equal(isBlocked(0, z), false, `blocked at z=${z.toFixed(1)}`);
  assert.equal(isBlocked(DOCK.halfX + 0.5, DOCK.at[1]), true);
});

test('León only gets wet in the river, and never past the waist', () => {
  for (let x = -WORLD_RADIUS; x <= WORLD_RADIUS; x += 0.2) {
    for (let z = -WORLD_RADIUS; z <= WORLD_RADIUS; z += 0.2) {
      if (isBlocked(x, z) || groundHeight(x, z) > WATER_LEVEL) continue;
      assert.ok(distanceToLine(x, z, RIVER) < RIVER_HALF_WIDTH + 1, `under water outside the river at ${x.toFixed(1)}, ${z.toFixed(1)}`);
      assert.ok(WATER_LEVEL - drawnHeight(x, z) < 1, `too deep at ${x.toFixed(1)}, ${z.toFixed(1)}`);
    }
  }
});

test('no path gets the feet wet', () => {
  for (const path of PATHS) {
    for (let i = 1; i < path.length; i++) {
      for (let t = 0; t <= 1; t += 0.01) {
        const x = path[i - 1][0] + (path[i][0] - path[i - 1][0]) * t;
        const z = path[i - 1][1] + (path[i][1] - path[i - 1][1]) * t;
        assert.ok(groundHeight(x, z) > WATER_LEVEL, `wet at ${x.toFixed(1)}, ${z.toFixed(1)}`);
      }
    }
  }
});

test('on the dock León stands on the planks, not on the sea bed', () => {
  assert.ok(height(...DOCK.at) < WATER_LEVEL);
  assert.equal(groundHeight(...DOCK.at), DECK_TOP);
});

test('plaza props leave the paths and the spawn point free', () => {
  for (const { model, at: [x, z], solid } of PLAZA) {
    if (!solid) continue;
    for (const path of PATHS) assert.ok(distanceToLine(x, z, path) > solid + 0.45, `${model} at ${x}, ${z} is on a path`);
    assert.ok(Math.hypot(x, z - 2) > solid + 0.5, `${model} covers the spawn point`);
  }
});

test('footprints appear where León stands and grow back', () => {
  const trail = createTrail();
  const worst = () => trail.data.reduce((max, value) => Math.max(max, value), 0);
  trail.stamp(1, 1, 0.5);
  assert.equal(worst(), 255);
  for (let frame = 0; frame < 600; frame++) trail.fade(1 / 60);
  assert.equal(worst(), 0);
});

test('the joystick ignores small touches, walks, and runs at full push', () => {
  assert.deepEqual(readStick(3, 3, 60), { x: 0, z: 0, run: false });
  assert.deepEqual(readStick(0, -30, 60), { x: 0, z: -1, run: false });
  assert.deepEqual(readStick(90, 0, 60), { x: 1, z: 0, run: true });
});

test('every zone falls inside the plaza map, north up', () => {
  for (const { at } of ZONES) {
    for (const value of toMap(...at)) assert.ok(value > 0 && value < MAP_VIEW.size);
  }
  assert.ok(toMap(0, -10)[1] < toMap(0, 10)[1]);
});

test('the position marker never leaves the map', () => {
  for (const [x, z] of [[-66, -66], [46, 46]]) {
    for (const value of toPercent(x, z)) assert.ok(value >= 3 && value <= 97);
  }
});

test('every path out of the plaza has a lantern beside it, and none stands in water', () => {
  const lanterns = PLAZA.filter((item) => item.model === 'Lantern').map((item) => item.at);
  for (const path of PATHS) {
    assert.ok(lanterns.some((at) => distanceToLine(at[0], at[1], path) < 2.5), `no lantern beside the path to ${path.at(-1)}`);
  }
  for (const at of lanterns) assert.ok(!isBlocked(at[0], at[1]), `lantern at ${at} stands in water`);
});
