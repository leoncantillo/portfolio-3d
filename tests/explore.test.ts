import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PLACES, clampAt, direction, formatPose, groundAhead, parsePose, poseLookingAt } from '../src/explore-data.ts';
import { height } from '../src/world.ts';

const close = (a: number, b: number, by = 0.05) => assert.ok(Math.abs(a - b) < by, `${a} is not near ${b}`);

test('a pose looks at its target', () => {
  const pose = poseLookingAt([0, 10, 0], [10, 0, 0]);
  const [x, y, z] = direction(pose);
  close(x, Math.SQRT1_2); close(y, -Math.SQRT1_2); close(z, 0);
  const ground = groundAhead(pose);
  close(ground[0], 10, 0.3); close(ground[2], 0, 0.3);
});

test('a copied link opens the same view', () => {
  const pose = parsePose('-31.5,4.6,34,-27,1.1,27.8')!;
  const again = parsePose(formatPose(pose))!;
  close(again.yaw, pose.yaw, 0.01); close(again.pitch, pose.pitch, 0.01);
  assert.deepEqual(again.at, pose.at);
});

test('broken links fall back', () => {
  for (const text of [null, '', '1,2,3', '1,2,3,4,5,x', '1,2,3,4,5,', '1,2,3,4,5,Infinity']) assert.equal(parsePose(text), null);
});

test('the camera stays over the ground, and looking at the sky gives the point below it', () => {
  const low = clampAt([2, -50, -35]);
  assert.ok(low[1] > height(2, -35));
  assert.ok(Math.hypot(...clampAt([900, 5, 0])) < 200);
  assert.deepEqual(groundAhead({ at: [3, 5, 0], yaw: 0, pitch: 1 }), [3, height(3, 0), 0]);
});

test('every place sees its spot', () => {
  for (const { id, pose } of PLACES) assert.ok(pose.at.every(Number.isFinite) && pose.pitch < 0, id);
});
