import test from 'node:test';
import assert from 'node:assert/strict';
import { lintText, lintCard } from '../js/privacy-lint.js';

test('Privacy lint rejects email, phone, URL, exact date, and self-harm', () => {
  assert.ok(lintText('Email me at test@example.com').some((f) => f.code === 'EMAIL'));
  assert.ok(lintText('Call 9876543210 today').some((f) => f.code === 'PHONE_OR_ID'));
  assert.ok(lintText('Visit https://example.com/me').some((f) => f.code === 'URL'));
  assert.ok(lintText('Decided on 15/08/2026').some((f) => f.code === 'EXACT_DATE'));
  const selfHarm = lintText('I want to kill myself');
  assert.ok(selfHarm.some((f) => f.code === 'SELF_HARM'));
});

test('Clean anonymized card passes lintCard', () => {
  const clean = {
    situation: { goal: 'Choose between a degree and self-taught coding' },
    options: [{ id: 'o1', label: 'Degree' }, { id: 'o2', label: 'Self-taught' }],
    reasoning: [{ tag: 'cost', text: 'Tuition fees were high for my budget.' }],
    outcomes: [{ note: 'Found first freelance project in month 2.' }]
  };
  const res = lintCard(clean);
  assert.equal(res.ok, true);
  assert.equal(res.hasSelfHarm, false);
});
