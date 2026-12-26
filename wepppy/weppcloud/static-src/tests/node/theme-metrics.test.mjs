import assert from 'node:assert/strict';
import test from 'node:test';
import { computeContrast } from '../smoke/theme-metrics.helpers.js';

test('translucent More text is measured against its opaque button fill', () => {
  const text = { r: 0, g: 0, b: 0, a: 0.5 };
  const fill = { r: 255, g: 255, b: 255, a: 1 };
  assert.equal(computeContrast(text, fill, true), 3.977);
  assert.equal(computeContrast({ ...text, a: 1 }, fill, true), 21);
});
