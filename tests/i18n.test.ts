import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { STRINGS, setLanguage, skillTitle, t } from '../src/i18n.ts';
import { ZONES } from '../src/world.ts';

test('strings switch with the language', () => {
  // Translating a key that exists in English returns English; a missing one falls back to Spanish.
  setLanguage('en');
  assert.equal(t('close'), 'Close');
  assert.equal(t('prompt.project', { title: 'VitaLink' }), 'View «VitaLink» (Enter)');
  setLanguage('es');
  assert.equal(t('close'), 'Cerrar');
  assert.equal(t('prompt.project', { title: 'VitaLink' }), 'Ver «VitaLink» (Enter)');
});

test('both languages have the same keys and placeholders', () => {
  const { es, en } = STRINGS as Record<string, Record<string, string>>;
  assert.deepEqual(Object.keys(en).sort(), Object.keys(es).sort());
  const holes = (text: string) => (text.match(/\{\w+\}/g) ?? []).sort();
  for (const key of Object.keys(es)) assert.deepEqual(holes(en[key]), holes(es[key]), key);
});

test('every zone and every marked element of the page has its text', () => {
  for (const { id } of ZONES) for (const kind of ['zone', 'place']) assert.ok(`${kind}.${id}` in STRINGS.es);
  const page = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
  for (const [, key] of page.matchAll(/data-i18n(?:-label)?="([^"]+)"/g)) assert.ok(key in STRINGS.es, key);
  // A label with no key would stay in Spanish.
  for (const [tag] of page.matchAll(/<[^>]*aria-label=[^>]*>/g)) assert.ok(tag.includes('data-i18n-label'), tag);
});

test('known skill groups are translated; new ones keep the name from the API', () => {
  setLanguage('en');
  assert.equal(skillTitle({ modifier: 'server', title: 'Servidor' }), 'Server');
  assert.equal(skillTitle({ modifier: 'cloud', title: 'Nube' }), 'Nube');
  setLanguage('es');
  assert.equal(skillTitle({ modifier: 'server', title: 'Servidor' }), 'Servidor');
});
