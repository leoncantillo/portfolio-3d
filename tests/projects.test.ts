import { test } from 'node:test';
import assert from 'node:assert/strict';
import { inLanguage, parseProjects, safeHref } from '../src/project-data.ts';
import { STANDS } from '../src/layout.ts';
import { PATHS, ZONES, distanceToLine, isBlocked } from '../src/world.ts';

const valid = {
  slug: 'a', title: 'A', completed_at: '2025-01', brief_description: '', complete_description: '', role: '',
  architecture: '', impact: '', featured: { src: 'projects/a/cover.png' }, gallery: [{ src: 'projects/a/1.png' }],
  tech: [], links: [], challenges: [], learnings: [],
};

test('valid projects pass and malformed ones are dropped', () => {
  const parsed = parseProjects({ projects: [valid, { ...valid, title: undefined }, { ...valid, gallery: [{}] }] });
  assert.equal(parsed.length, 1);
  assert.equal(parseProjects(null).length, 0);
});

test('only web links become hrefs', () => {
  assert.equal(safeHref('https://example.com/x'), 'https://example.com/x');
  assert.equal(safeHref('javascript:alert(1)'), null);
  assert.equal(safeHref('not a url'), null);
  assert.equal(safeHref(undefined), null);
});

test('the workshop stands are inside the workshop, off the paths and out of the water', () => {
  const workshop = ZONES.find((zone) => zone.id === 'workshop')!;
  assert.equal(STANDS.length, 6);
  for (const [x, z] of STANDS) {
    assert.ok(Math.hypot(x - workshop.at[0], z - workshop.at[1]) < workshop.radius, `stand at ${x}, ${z} is outside the workshop`);
    for (const path of PATHS) assert.ok(distanceToLine(x, z, path) > 1.5, `stand at ${x}, ${z} is on a path`);
    assert.ok(!isBlocked(x, z));
  }
});

test('a project shows its English text only when it is complete', () => {
  const en = {
    title: 'English', brief_description: 'b', complete_description: 'c', role: 'r', architecture: 'a', impact: 'i',
    challenges: ['x'], learnings: [], featured_alt: 'cover', gallery_alts: ['one'], link_labels: ['Repository'],
  };
  const [project] = parseProjects({ projects: [{ ...valid, links: [{ label: 'Repositorio', url: 'https://example.com' }], translations: { en } }] });
  const english = inLanguage(project, 'en');
  assert.equal(english.title, 'English');
  assert.deepEqual(english.gallery, [{ src: 'projects/a/1.png', alt: 'one' }]);
  assert.deepEqual(english.links, [{ label: 'Repository', url: 'https://example.com' }]);
  assert.equal(inLanguage(project, 'es'), project);
  const [partial] = parseProjects({ projects: [{ ...valid, translations: { en: { title: 'English' } } }] });
  assert.equal(inLanguage(partial, 'en').title, 'A');
});
