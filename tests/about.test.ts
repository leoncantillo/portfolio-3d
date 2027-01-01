import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ABOUT_AT, nearAbout, timeline, yearsOfPractice } from '../src/about-data.ts';
import { ZONES, isBlocked, distanceToLine, PATHS } from '../src/world.ts';
import type { Project } from '../src/project-data.ts';

const project = (title: string, completed_at: string, role = '') => ({ title, completed_at, role }) as Project;

test('the timeline is sorted oldest first and skips malformed dates', () => {
  const list = timeline([project('B', '2025-11', 'Backend'), project('A', '2024-03'), project('X', 'soon')]);
  assert.deepEqual(list.map((item) => item.title), ['A', 'B']);
  assert.equal(list[1].role, 'Backend');
});

test('years of practice follow the portfolio site formula', () => {
  assert.equal(yearsOfPractice(2026), 3);
});

test('the about board stands at the refuge, off the paths', () => {
  const refuge = ZONES.find((zone) => zone.id === 'refuge')!;
  const [x, z] = ABOUT_AT;
  assert.ok(Math.hypot(x - refuge.at[0], z - refuge.at[1]) < refuge.radius);
  assert.ok(!isBlocked(x, z));
  for (const path of PATHS) assert.ok(distanceToLine(x, z, path) > 1.5);
  assert.equal(nearAbout(x, z), true);
  assert.equal(nearAbout(0, 0), false);
});
