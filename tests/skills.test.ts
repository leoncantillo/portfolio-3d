import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CAVE_STACKS, nearStack, parseSkills } from '../src/skill-data.ts';
import { ZONES, PATHS, isBlocked } from '../src/world.ts';
import { CAVE_SOLIDS, insideCave, toLocal, toWorld } from '../src/cave-data.ts';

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

test('the cave monitors stand inside the cave zone, out of the water and walls', () => {
  const cave = ZONES.find((zone) => zone.id === 'cave')!;
  for (const [x, z] of CAVE_STACKS) {
    assert.ok(Math.hypot(x - cave.at[0], z - cave.at[1]) < cave.radius, `stack at ${x}, ${z} is outside the cave`);
    assert.ok(!isBlocked(x, z));
  }
  assert.equal(nearStack(CAVE_STACKS[1][0], CAVE_STACKS[1][1]), 1);
  assert.equal(nearStack(0, 0), null);
});

test('the way from the path to every monitor is free of walls and furniture', () => {
  const blocked = (x: number, z: number) => {
    const [lx, lz] = toLocal(x, z);
    return CAVE_SOLIDS.some((s) => Math.abs(lx - s.x) < s.halfX + 0.35 && Math.abs(lz - s.z) < s.halfZ + 0.35);
  };
  const end = PATHS[0][PATHS[0].length - 1];
  for (const spot of CAVE_STACKS) {
    for (const [from, to] of [[end, toWorld(0, 1.5)], [toWorld(0, 1.5), toWorld(0, -1)], [toWorld(0, -1), spot]]) {
      for (let t = 0; t <= 1; t += 0.05) {
        const x = from[0] + (to[0] - from[0]) * t;
        const z = from[1] + (to[1] - from[1]) * t;
        assert.ok(!blocked(x, z) && !isBlocked(x, z), `blocked at ${x.toFixed(1)}, ${z.toFixed(1)}`);
      }
    }
    assert.ok(insideCave(spot[0], spot[1]));
  }
  assert.ok(!insideCave(...end));
});
