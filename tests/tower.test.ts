import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CONTACT_LINKS, TOWER_AT, nearTower } from '../src/tower-data.ts';
import { safeHref } from '../src/tower-data.ts';
import { ZONES, isBlocked } from '../src/world.ts';

test('every contact link is a mail address or a web address', () => {
  for (const { href } of CONTACT_LINKS) {
    assert.ok(href.startsWith('mailto:') || safeHref(href) !== null, `bad link ${href}`);
  }
});

test('the tower board stands in the tower zone, on open ground', () => {
  const tower = ZONES.find((zone) => zone.id === 'tower')!;
  assert.ok(Math.hypot(TOWER_AT[0] - tower.at[0], TOWER_AT[1] - tower.at[1]) < tower.radius);
  assert.ok(!isBlocked(TOWER_AT[0], TOWER_AT[1]));
  assert.equal(nearTower(TOWER_AT[0], TOWER_AT[1]), true);
  assert.equal(nearTower(0, 0), false);
});
