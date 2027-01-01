import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseSkills } from '../src/skill-data.ts';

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
