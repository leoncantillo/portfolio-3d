import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PATHS, ZONES, distanceToLine, isBlocked } from '../src/world.ts';
import { ABOUT_AT } from '../src/about-data.ts';
import { CAMPFIRE_AT, HOUSE_AT, MILESTONES } from '../src/refuge-data.ts';

test('the refuge stands on open ground, off the paths and clear of the about board', () => {
  const refuge = ZONES.find((zone) => zone.id === 'refuge')!;
  for (const [at, room] of [[HOUSE_AT, 3], [CAMPFIRE_AT, 1.8]] as const) {
    assert.ok(Math.hypot(at[0] - refuge.at[0], at[1] - refuge.at[1]) < refuge.radius);
    assert.ok(!isBlocked(...at));
    assert.ok(Math.hypot(at[0] - ABOUT_AT[0], at[1] - ABOUT_AT[1]) > room);
    for (const path of PATHS) assert.ok(distanceToLine(at[0], at[1], path) > room, `on a path: ${at}`);
  }
});

test('the milestones line the way from the plaza without blocking it', () => {
  MILESTONES.forEach(([x, z], i) => {
    assert.ok(i === 0 || x > MILESTONES[i - 1][0]);
    const away = Math.min(...PATHS.map((path) => distanceToLine(x, z, path)));
    assert.ok(away > 1 && away < 5, `${away.toFixed(1)} m from the path`);
  });
});
