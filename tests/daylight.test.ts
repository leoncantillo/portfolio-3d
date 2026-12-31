import { test } from 'node:test';
import assert from 'node:assert/strict';
import { lightAt } from '../src/daylight.ts';

test('the sun rises in the east, is high at noon and sets in the west', () => {
  assert.ok(lightAt(8).dir[0] > 0);
  assert.ok(lightAt(12).dir[1] > 0.9);
  assert.ok(lightAt(16.5).dir[0] < 0);
});

test('the moon takes over at night, with the sun below the horizon', () => {
  assert.ok(lightAt(0).dir[1] > 0.9);
  assert.equal(lightAt(0).intensity > 0, true);
  assert.equal(lightAt(12).sky.night, 0);
  assert.equal(lightAt(0).sky.night, 1);
});

test('light never jumps: consecutive moments keep the same direction while lit', () => {
  let previous = lightAt(0);
  for (let hour = 0.05; hour <= 24; hour += 0.05) {
    const current = lightAt(hour);
    if (previous.intensity > 0.02 && current.intensity > 0.02) {
      const dot = previous.dir.reduce((sum, value, i) => sum + value * current.dir[i], 0);
      assert.ok(dot > 0.98, `direction jumps at ${hour.toFixed(2)} h`);
    }
    previous = current;
  }
});

test('the lamps are off by day and on by night', () => {
  assert.ok(lightAt(12).sky.night < 0.01);
  assert.ok(lightAt(23).sky.night > 0.99);
});

test('the moon is moonlight even just after sunset', () => {
  const dusk = lightAt(18.5);
  assert.equal(dusk.dir[1] > 0, true);
  assert.equal(dusk.color, lightAt(23).color);
});
