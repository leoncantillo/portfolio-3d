import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PITCH, follow, look, type View } from '../src/follow.ts';

const view = (): View => ({ yaw: 0, pitch: PITCH.rest, idle: 9 });
const run = (v: View, heading: number | null, seconds: number, held = false) => {
  for (let t = 0; t < seconds; t += 1 / 60) follow(v, heading, held, 1 / 60);
};

test('walking brings the camera behind León', () => {
  const v = view();
  run(v, Math.PI / 2, 8); // heading +x
  assert.ok(Math.abs(v.yaw + Math.PI / 2) < 0.05, `yaw ${v.yaw}`);
});

test('walking towards the camera does not swing it around', () => {
  const v = view();
  run(v, 0, 3);
  assert.ok(Math.abs(v.yaw) < 0.01);
});

test('looking around holds, and only walking takes the view back', () => {
  const v = view();
  look(v, 200, -100);
  const { yaw, pitch } = v;
  run(v, null, 5);
  assert.deepEqual([v.yaw, v.pitch], [yaw, pitch]);
  run(v, Math.PI, 5, true); // still dragging
  assert.equal(v.yaw, yaw);
  run(v, Math.PI, 8);
  assert.ok(Math.abs(v.yaw) < 0.05 && Math.abs(v.pitch - PITCH.rest) < 0.05);
});

test('looking up and down stops at its limits', () => {
  const v = view();
  look(v, 0, 10000);
  assert.equal(v.pitch, PITCH.max);
  look(v, 0, -10000);
  assert.equal(v.pitch, PITCH.min);
});
