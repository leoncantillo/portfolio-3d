import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ARRIVAL, DESK_SPOT, HALF_X, ROOM_SOLIDS, nearDesk, roomBlocked, roomDistance, roomStep, roomZoom } from '../src/cave-room-data.ts';

test('the desk is straight ahead of the entrance, with nothing in between', () => {
  for (let t = 0; t <= 1; t += 0.02) {
    const z = ARRIVAL[1] + (DESK_SPOT[1] - ARRIVAL[1]) * t;
    assert.ok(!roomBlocked(0, z), `blocked at z ${z.toFixed(2)} by ${JSON.stringify(ROOM_SOLIDS)}`);
  }
  assert.ok(nearDesk(...DESK_SPOT) && !nearDesk(...ARRIVAL));
});

test('León stays inside the room and slides along what he touches', () => {
  let at = ARRIVAL;
  for (let i = 0; i < 200; i++) at = roomStep(at, 0.1, 0);
  assert.ok(at[0] < HALF_X && at[0] > HALF_X - 2.5);
  assert.ok(roomBlocked(0, -3.4) && roomBlocked(0, 5));
});

test('the whole width fits the screen, upright phone included', () => {
  for (const aspect of [390 / 844, 1, 16 / 10]) {
    const halfWidth = Math.tan((45 * Math.PI) / 360) * aspect * (roomDistance(aspect, 45) - 4);
    assert.ok(halfWidth >= HALF_X, `aspect ${aspect}`);
  }
});

test('an upright phone sees the whole room first and then comes closer', () => {
  assert.equal(roomZoom(0.46, 1, 0), 1);
  assert.ok(roomZoom(0.46, 1, 5) < 0.6);
  assert.equal(roomZoom(1.6, 1, 5), 1);
});
