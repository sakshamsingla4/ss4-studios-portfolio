import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { validateCard, generateCardId, addMonthsYM } from '../js/schema.js';

test('All 30 seed cards pass schema validation', () => {
  const seeds = JSON.parse(fs.readFileSync(new URL('../data/seed-cards.json', import.meta.url), 'utf8'));
  assert.equal(seeds.length, 30);
  for (const card of seeds) {
    const res = validateCard(card);
    assert.equal(res.valid, true, `Seed card ${card.id} failed: ${JSON.stringify(res.errors)}`);
  }
});

test('Rejects public health card and invalid fields', () => {
  const bad = {
    schemaVersion: '1.0',
    id: 'bad-id',
    parentId: null,
    visibility: 'public',
    createdAt: '2026-11-29',
    decidedAt: '2026-11',
    situation: { domain: 'health', ageRange: '18-22', region: { country: 'IN', type: 'metro' }, goal: 'Ok' },
    options: [{ id: 'o1', label: 'A' }],
    chosenOptionId: 'o9',
    reasoning: [],
    forkDiff: [],
    outcomes: [],
    status: 'active'
  };
  const res = validateCard(bad);
  assert.equal(res.valid, false);
  assert.ok(res.errors.some((e) => e.field === 'id'));
  assert.ok(res.errors.some((e) => e.field === 'createdAt'));
  assert.ok(res.errors.some((e) => e.field === 'situation.domain'));
  assert.ok(res.errors.some((e) => e.field === 'options'));
});

test('generateCardId and addMonthsYM work accurately', () => {
  const year = new Date().getFullYear();
  assert.equal(generateCardId([`lf-${year}-0001`, `lf-${year}-0009`]), `lf-${year}-0010`);
  assert.equal(addMonthsYM('2026-11', 1), '2026-12');
  assert.equal(addMonthsYM('2026-11', 12), '2027-11');
  assert.equal(addMonthsYM('2026-11', 60), '2031-11');
});
