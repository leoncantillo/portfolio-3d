// The game draws the ground as a coarse grid, so check what is drawn, not only height().
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { drawnHeight } from '../src/world.ts';
import { toWorld } from '../src/cave-data.ts';
import { CAVE_FLOOR } from '../src/mountain.ts';
import { STREAM_RIBBON } from '../src/stream-ribbon.ts';

/** Height of the drawn triangle under (x, z), split as THREE.PlaneGeometry splits its cells. */
test('no earth pokes into the vestibule behind the door', () => {
  for (let x = -2; x <= 2; x += 0.1) {
    for (let z = -1.5; z <= 0; z += 0.1) {
      const ground = drawnHeight(...toWorld(x, z)) - CAVE_FLOOR;
      assert.ok(ground < 0.05, `earth ${ground.toFixed(2)} m high at local ${x.toFixed(1)}, ${z.toFixed(1)}`);
    }
  }
});

test('the drawn ground never covers the middle of the stream', () => {
  for (let i = 1; i < STREAM_RIBBON.length; i++) {
    const a = STREAM_RIBBON[i - 1].points[1];
    const b = STREAM_RIBBON[i].points[1];
    for (let t = 0; t <= 1; t += 0.25) {
      const x = a[0] + (b[0] - a[0]) * t;
      const z = a[2] + (b[2] - a[2]) * t;
      const water = a[1] + (b[1] - a[1]) * t;
      assert.ok(drawnHeight(x, z) < water, `ground over the water at ${x.toFixed(1)}, ${z.toFixed(1)}`);
    }
  }
});
