import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CONTACT_LINKS, CONTACT_AT, nearContact } from '../src/contact-data.ts';
import { safeHref } from '../src/contact-data.ts';
import { ZONES, isBlocked } from '../src/world.ts';

test('every contact link is a mail address or a web address', () => {
  for (const { href } of CONTACT_LINKS) {
    assert.ok(href.startsWith('mailto:') || safeHref(href) !== null, `bad link ${href}`);
  }
});

test('the contact board stands at the end of the dock', () => {
  const dock = ZONES.find((zone) => zone.id === 'dock')!;
  assert.ok(Math.hypot(CONTACT_AT[0] - dock.at[0], CONTACT_AT[1] - dock.at[1]) < dock.radius);
  assert.ok(!isBlocked(CONTACT_AT[0], CONTACT_AT[1]));
  assert.equal(nearContact(CONTACT_AT[0], CONTACT_AT[1]), true);
  assert.equal(nearContact(0, 0), false);
});
