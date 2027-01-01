import { test } from 'node:test';
import assert from 'node:assert/strict';
import { FULL_RADIUS, GO_SECONDS, OPEN_RADIUS, OPEN_SECONDS, introRadius, introVeil } from '../src/intro-data.ts';

test('the circle opens small, waits, and then uncovers the village', () => {
  assert.equal(introRadius(0, 0), 0);
  assert.equal(introRadius(OPEN_SECONDS, 0), OPEN_RADIUS);
  assert.equal(introRadius(60, 0), OPEN_RADIUS);
  assert.equal(introRadius(60, GO_SECONDS), FULL_RADIUS);
  let previous = 0;
  for (let go = 0; go <= GO_SECONDS; go += 0.1) {
    assert.ok(introRadius(60, go) >= previous);
    previous = introRadius(60, go);
  }
});

test('the dark leaves before the circle is done, with no jump at the end', () => {
  assert.equal(introVeil(0), 1);
  assert.equal(introVeil(0.5), 1);
  assert.equal(introVeil(1), 0);
  assert.ok(introVeil(0.95) < 0.05);
});
