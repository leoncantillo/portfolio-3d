import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PATHS, RIVER, WATER_LEVEL, ZONES, drawnHeight, height, isBlocked, zoneAt, type Point } from '../src/world.ts';
import { CAVE_SOLIDS, DOOR_SPOT, byDoor, inSweep, nearDoor, toLocal, toWorld } from '../src/cave-data.ts';
import { CAVE_FLOOR, PEAK, STREAM, STREAM_SAMPLES, massif } from '../src/mountain.ts';
import { cameraReach } from '../src/camera-reach.ts';

const solidAt = (x: number, z: number) => {
  const [lx, lz] = toLocal(x, z);
  return CAVE_SOLIDS.some((s) => Math.abs(lx - s.x) < s.halfX + 0.35 && Math.abs(lz - s.z) < s.halfZ + 0.35);
};
const cave = ZONES.find((zone) => zone.id === 'cave')!;

/** Points every half metre along a path. */
function walk(path: Point[]) {
  const points: Point[] = [];
  for (let i = 1; i < path.length; i++) {
    const [ax, az] = path[i - 1];
    const [bx, bz] = path[i];
    const pieces = Math.ceil(Math.hypot(bx - ax, bz - az) / 0.5);
    for (let k = i === 1 ? 0 : 1; k <= pieces; k++) points.push([ax + ((bx - ax) * k) / pieces, az + ((bz - az) * k) / pieces]);
  }
  return points;
}

/** Whether a camera at `from` sees the middle of the lettering over the door. */
function seesLettering([x, z]: Point) {
  const eye = [x, drawnHeight(x, z) + 3.9, z];
  const [tx, tz] = toWorld(0, 0.4);
  const target = [tx, CAVE_FLOOR + 4.6, tz];
  // Nothing behind the facade can see its face.
  if (toLocal(x, z)[1] < 0.4) return false;
  for (let t = 0.02; t < 0.96; t += 0.01) {
    const [px, py, pz] = eye.map((value, i) => value + (target[i] - value) * t);
    if (drawnHeight(px, pz) > py) return false;
  }
  return true;
}

test('the door is reached from the trail, and stays shut', () => {
  const [ax, az] = PATHS[0][PATHS[0].length - 1];
  const front = toWorld(0, 3);
  for (const [[fx, fz], [tx, tz]] of [[[ax, az], front], [front, DOOR_SPOT]]) {
    for (let t = 0; t <= 1; t += 0.05) {
      const x = fx + (tx - fx) * t;
      const z = fz + (tz - fz) * t;
      assert.ok(!solidAt(x, z) && !isBlocked(x, z), `blocked at ${x.toFixed(1)}, ${z.toFixed(1)}`);
    }
  }
  assert.ok(Math.hypot(DOOR_SPOT[0] - cave.at[0], DOOR_SPOT[1] - cave.at[1]) < cave.radius);
  assert.ok(nearDoor(...DOOR_SPOT));
  assert.ok(!inSweep(...DOOR_SPOT), 'the leaves must not go through León');
  assert.ok(inSweep(...toWorld(0, 1)) && !inSweep(...toWorld(0, 2.5)) && byDoor(...toWorld(2, 0)));
  assert.ok(solidAt(...toWorld(0, -0.5)));
});

test('both trails climb gently to the clearing', () => {
  for (const path of [PATHS[0], PATHS[2]]) {
    const points = walk(path);
    for (let i = 4; i < points.length; i++) {
      // Over two metres, so the grid's facets do not count as slope; the bridge is flat.
      const a = points[i - 4];
      const b = points[i];
      if (Math.hypot(b[0] + 36, b[1] + 19) < 4) continue;
      const slope = Math.abs(drawnHeight(...b) - drawnHeight(...a)) / Math.hypot(b[0] - a[0], b[1] - a[1]);
      assert.ok(slope < 0.27, `${(slope * 100).toFixed(0)} % at ${b[0].toFixed(1)}, ${b[1].toFixed(1)}`);
    }
    assert.ok(Math.abs(height(...points[points.length - 1]) - CAVE_FLOOR) < 0.2);
  }
});

test('the mountain rises behind the facade and is not climbed', () => {
  assert.ok(massif(...PEAK) > 22);
  for (const x of [-5, 0, 5]) {
    assert.ok(height(...toWorld(x, -5)) > CAVE_FLOOR + 8, 'the slope must tower behind the facade');
    assert.ok(Math.abs(height(...toWorld(x, 3)) - CAVE_FLOOR) < 0.2, 'the clearing stays level');
  }
  assert.ok(isBlocked(...PEAK));
});

test('the cave is a surprise: unseen until the last bend, then in full view', () => {
  assert.ok(!seesLettering([0, 2]), 'visible from the spawn point');
  for (const point of walk(PATHS[0])) {
    // The zone starts where the camera rises to show the place.
    if (zoneAt(...point)?.id === 'cave') break;
    assert.ok(!seesLettering(point), `visible too soon, at ${point[0].toFixed(1)}, ${point[1].toFixed(1)}`);
  }
  assert.ok(seesLettering(toWorld(0, 8)));
});

test('the stream runs from the peak into the river, never uphill, inside its banks', () => {
  assert.deepEqual(STREAM[STREAM.length - 1], RIVER[0]);
  assert.ok(STREAM_SAMPLES[0].level > 20);
  assert.equal(STREAM_SAMPLES[STREAM_SAMPLES.length - 1].level, WATER_LEVEL);
  STREAM_SAMPLES.forEach(({ x, z, level }, i) => {
    assert.ok(i === 0 || level <= STREAM_SAMPLES[i - 1].level, `uphill at ${x}, ${z}`);
    // Under the trail's bridge the drawn planks cover the bed.
    assert.ok(height(x, z) < level, `dry bed at ${x.toFixed(1)}, ${z.toFixed(1)}`);
  });
});

test('the camera stops short of the mountain', () => {
  const [x, z] = DOOR_SPOT;
  const target = { x, y: CAVE_FLOOR + 1.4, z };
  const [bx, bz] = toWorld(0, -5);
  assert.ok(cameraReach(target, { x: bx, y: CAVE_FLOOR + 3.4, z: bz }) < 0.5);
  const [fx, fz] = toWorld(0, 7.5);
  assert.equal(cameraReach(target, { x: fx, y: CAVE_FLOOR + 4, z: fz }), 1);
});
