import { test } from 'node:test';
import assert from 'node:assert/strict';
import { wrapIndex } from '../src/gallery.ts';

test('the carousel wraps around in both directions', () => {
  assert.equal(wrapIndex(0, 4), 0);
  assert.equal(wrapIndex(4, 4), 0);
  assert.equal(wrapIndex(-1, 4), 3);
  assert.equal(wrapIndex(-5, 4), 3);
});
