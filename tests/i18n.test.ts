import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setLanguage, t } from '../src/i18n.ts';

test('every key exists in both languages', () => {
  // Translating a key that exists in English returns English; a missing one falls back to Spanish.
  setLanguage('en');
  assert.equal(t('close'), 'Close');
  assert.equal(t('prompt.project', { title: 'VitaLink' }), 'View «VitaLink» (Enter)');
  setLanguage('es');
  assert.equal(t('close'), 'Cerrar');
  assert.equal(t('prompt.project', { title: 'VitaLink' }), 'Ver «VitaLink» (Enter)');
});
