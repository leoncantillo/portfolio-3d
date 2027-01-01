import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PATHS, ZONES, WATER_LEVEL, height, isBlocked } from '../src/world.ts';
import { CAVE_SOLIDS, DOOR_SPOT, byDoor, inSweep, nearDoor, toLocal, toWorld } from '../src/cave-data.ts';
import { PEAK, STREAM, STREAM_SAMPLES, massif } from '../src/mountain.ts';
import { cameraReach } from '../src/camera-reach.ts';
import { RIVER } from '../src/world.ts';

const solidAt = (x: number, z: number) => {
  const [lx, lz] = toLocal(x, z);
  return CAVE_SOLIDS.some((s) => Math.abs(lx - s.x) < s.halfX + 0.35 && Math.abs(lz - s.z) < s.halfZ + 0.35);
};

test('the door is reached from the path, and stays shut', () => {
  const [ax, az] = PATHS[0][PATHS[0].length - 1];
  const front = toWorld(0, 3);
  for (const [[fx, fz], [tx, tz]] of [[[ax, az], front], [front, DOOR_SPOT]]) {
    for (let t = 0; t <= 1; t += 0.05) {
      const x = fx + (tx - fx) * t;
      const z = fz + (tz - fz) * t;
      assert.ok(!solidAt(x, z) && !isBlocked(x, z), `blocked at ${x.toFixed(1)}, ${z.toFixed(1)}`);
    }
  }
  const cave = ZONES.find((zone) => zone.id === 'cave')!;
  assert.ok(Math.hypot(DOOR_SPOT[0] - cave.at[0], DOOR_SPOT[1] - cave.at[1]) < cave.radius);
  assert.ok(nearDoor(...DOOR_SPOT));
  assert.ok(!inSweep(...DOOR_SPOT), 'the leaves must not go through León');
  assert.ok(inSweep(...toWorld(0, 1)) && !inSweep(...toWorld(0, 2.5)) && byDoor(...toWorld(2, 0)));
  assert.ok(solidAt(...toWorld(0, -0.5)));
});

test('the mountain rises behind the facade and is not climbed', () => {
  assert.ok(massif(...PEAK) > 17);
  for (const x of [-5, 0, 5]) {
    assert.ok(height(...toWorld(x, -5)) > 8, 'the slope must tower behind the facade');
    assert.ok(height(...toWorld(x, 2)) < 0.5, 'the front stays level');
  }
  assert.ok(isBlocked(...PEAK));
});

test('the stream runs from the peak into the river, never uphill, inside its banks', () => {
  assert.deepEqual(STREAM[STREAM.length - 1], RIVER[0]);
  assert.ok(STREAM_SAMPLES[0].level > 15);
  assert.equal(STREAM_SAMPLES[STREAM_SAMPLES.length - 1].level, WATER_LEVEL);
  STREAM_SAMPLES.forEach(({ x, z, level }, i) => {
    assert.ok(i === 0 || level <= STREAM_SAMPLES[i - 1].level, `uphill at ${x}, ${z}`);
    assert.ok(height(x, z) < level, `dry bed at ${x.toFixed(1)}, ${z.toFixed(1)}`);
  });
});

test('the camera stops short of the mountain', () => {
  const [x, z] = DOOR_SPOT;
  const target = { x, y: 1.4, z };
  const [bx, bz] = toWorld(0, -5);
  assert.ok(cameraReach(target, { x: bx, y: 3.4, z: bz }) < 0.5);
  const [fx, fz] = toWorld(0, 7.5);
  assert.equal(cameraReach(target, { x: fx, y: 4, z: fz }), 1);
});
