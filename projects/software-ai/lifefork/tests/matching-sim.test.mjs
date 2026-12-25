import test from 'node:test';
import assert from 'node:assert/strict';
import { findSimilarCards } from '../js/matcher.js';
import { aggregateByOption, bootstrapWeightedMeanCI } from '../js/stats.js';

function makeRng(seed = 42) {
  let s = seed;
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296;
    return s / 4294967296;
  };
}

test('Matching hides different domains and scores < 0.35', async () => {
  const cards = [
    {
      id: 'lf-2026-0101',
      status: 'active',
      situation: { domain: 'education', ageRange: '18-22', region: { country: 'IN', type: 'small-city' }, goal: 'Learn coding', budgetRange: 'INR 20000-50000', constraints: ['limited-budget'] },
      options: [{ id: 'o1', label: 'Self-taught' }, { id: 'o2', label: 'BCA' }],
      chosenOptionId: 'o1',
      outcomes: [{ checkpoint: '1m', dueAt: '2026-02', satisfaction: 8, goalReached: 'yes', wouldChooseAgain: 'yes' }]
    },
    {
      id: 'lf-2026-0102',
      status: 'active',
      situation: { domain: 'agriculture', ageRange: '18-22', region: { country: 'IN', type: 'small-city' }, goal: 'Learn coding', budgetRange: 'INR 20000-50000', constraints: ['limited-budget'] },
      options: [{ id: 'o1', label: 'Crop' }, { id: 'o2', label: 'Dairy' }],
      chosenOptionId: 'o1',
      outcomes: []
    }
  ];
  const matches = await findSimilarCards({
    domain: 'education',
    goal: 'Learn coding',
    ageRange: '18-22',
    budgetRange: 'INR 20000-50000',
    regionType: 'small-city',
    constraints: ['limited-budget']
  }, cards);

  assert.equal(matches.length, 1);
  assert.equal(matches[0].card.id, 'lf-2026-0101');
  assert.ok(matches[0].score >= 0.35);
});

test('500-card simulation: 90% bootstrap CI covers true mean in >= 85% of runs', () => {
  const rng = makeRng(12345);
  const trueMean = 6.5;
  let covered = 0;
  const runs = 50;

  for (let r = 0; r < runs; r++) {
    const items = [];
    for (let i = 0; i < 40; i++) {
      // Uniform-like discrete around 6.5 (values 3..10)
      const val = Math.max(1, Math.min(10, Math.round(trueMean + (rng() - 0.5) * 6)));
      items.push({ value: val, weight: 0.5 + rng() * 0.5 });
    }
    const ci = bootstrapWeightedMeanCI(items, 400, rng);
    if (ci.low <= trueMean && trueMean <= ci.high) covered++;
  }

  const coverage = covered / runs;
  assert.ok(coverage >= 0.85, `Expected >= 0.85 coverage, got ${coverage}`);
});

test('aggregateByOption flags small-sample and low-response-rate bias', () => {
  const matches = Array.from({ length: 5 }, (_, i) => ({
    score: 0.8,
    card: {
      id: `lf-2026-100${i}`,
      decidedAt: '2025-01',
      situation: { ageRange: '18-22' },
      options: [{ id: 'o1', label: 'Option A' }],
      chosenOptionId: 'o1',
      outcomes: i === 0 ? [{ checkpoint: '1m', dueAt: '2025-02', satisfaction: 8, goalReached: 'yes', wouldChooseAgain: 'yes' }] : []
    }
  }));
  const groups = aggregateByOption(matches, '2026-11');
  assert.equal(groups.length, 1);
  assert.equal(groups[0].smallSample, true);
  assert.equal(groups[0].likelyBiased, true);
  assert.equal(groups[0].reportedCount, 1);
  assert.equal(groups[0].dueCount, 5);
});
