// The village reads as a portfolio: projects ahead, then skills, about and contact.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ZONES, drawnHeight } from '../src/world.ts';
import { STANDS } from '../src/layout.ts';

test('the zones are listed in the order a visitor should meet them', () => {
  assert.deepEqual(ZONES.map((zone) => zone.id), ['plaza', 'workshop', 'cave', 'refuge', 'dock']);
});

test('the projects are straight ahead of whoever arrives', () => {
  const [, workshop] = ZONES;
  assert.equal(workshop.at[0], 0);
  assert.ok(workshop.at[1] < -20, 'north is ahead');
  for (const [x, z] of STANDS) {
    // From the camera behind the spawn point, nothing on the ground hides the stand.
    const eye = [0, 3.9, 8.4];
    const target = [x, drawnHeight(x, z) + 1.35, z];
    for (let t = 0.05; t < 0.95; t += 0.01) {
      const [px, py, pz] = eye.map((value, i) => value + (target[i] - value) * t);
      assert.ok(drawnHeight(px, pz) < py, `stand at ${x}, ${z} is hidden by the ground`);
    }
  }
});
