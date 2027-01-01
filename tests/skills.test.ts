import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CAVE_STACKS, nearStack, parseSkills } from '../src/skill-data.ts';
import { ZONES, isBlocked } from '../src/world.ts';

test('skill groups keep labels and drop malformed entries', () => {
  const parsed = parseSkills({ skills: [
    { title: 'Cliente', modifier: 'client', skills: [{ label: 'React' }, { icon: 'x' }] },
    { modifier: 'no title', skills: [{ label: 'C' }] },
    { title: 'Vacío', skills: [] },
    'not an object',
  ] });
  assert.deepEqual(parsed, [{ title: 'Cliente', modifier: 'client', skills: [{ label: 'React' }] }]);
  assert.equal(parseSkills(null).length, 0);
});

test('the cave stacks stand inside the cave zone, out of the water and walls', () => {
  const cave = ZONES.find((zone) => zone.id === 'cave')!;
  for (const [x, z] of CAVE_STACKS) {
    assert.ok(Math.hypot(x - cave.at[0], z - cave.at[1]) < cave.radius, `stack at ${x}, ${z} is outside the cave`);
    assert.ok(!isBlocked(x, z));
  }
  assert.equal(nearStack(CAVE_STACKS[1][0], CAVE_STACKS[1][1]), 1);
  assert.equal(nearStack(0, 0), null);
});
