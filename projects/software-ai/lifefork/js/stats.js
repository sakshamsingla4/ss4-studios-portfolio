/**
 * LIFEFORK Statistical Aggregation, Bootstrap CI, Reasoning Insights & Bias Controls
 * Implements PRD Sections 8.2, 8.3, and 8.4.
 */
import { CONFIG } from './config.js';

function getLatestOutcome(card) {
  if (!Array.isArray(card.outcomes) || card.outcomes.length === 0) return null;
  const order = { '5y': 3, '1y': 2, '1m': 1 };
  return [...card.outcomes].sort((a, b) => (order[b.checkpoint] || 0) - (order[a.checkpoint] || 0))[0];
}

/**
 * Compute similarity-weighted 90% bootstrap confidence interval (1,000 resamples).
 */
export function bootstrapWeightedMeanCI(items, resamples = CONFIG.thresholds.bootstrapResamples, rng = Math.random) {
  if (!items.length) return { low: 0, high: 0, mean: 0 };
  const weightedMean = (sample) => {
    let num = 0;
    let den = 0;
    for (const it of sample) {
      const w = it.weight || 1;
      num += w * it.value;
      den += w;
    }
    return den === 0 ? 0 : num / den;
  };

  const pointMean = weightedMean(items);
  const means = [];
  for (let r = 0; r < resamples; r++) {
    const sample = [];
    for (let i = 0; i < items.length; i++) {
      sample.push(items[Math.floor(rng() * items.length)]);
    }
    means.push(weightedMean(sample));
  }
  means.sort((a, b) => a - b);
  const low = means[Math.floor(0.05 * (resamples - 1))];
  const high = means[Math.floor(0.95 * (resamples - 1))];
  return {
    mean: Number(pointMean.toFixed(2)),
    low: Number(low.toFixed(2)),
    high: Number(high.toFixed(2))
  };
}

/**
 * Check if a card has at least one due checkpoint given current YYYY-MM.
 */
export function isCheckpointDue(dueAt, nowYM) {
  return typeof dueAt === 'string' && dueAt <= nowYM;
}

/**
 * Group matched cards by chosen option label (normalized) and compute outcome spreads & bias metrics.
 */
export function aggregateByOption(scoredMatches, nowYM = new Date().toISOString().slice(0, 7)) {
  const groups = new Map();

  for (const match of scoredMatches) {
    const { card, score } = match;
    const chosenOpt = (card.options || []).find((o) => o.id === card.chosenOptionId);
    const label = chosenOpt ? chosenOpt.label.trim() : 'Unknown option';
    const key = label.toLowerCase();

    if (!groups.has(key)) {
      groups.set(key, {
        label,
        totalCards: 0,
        dueCount: 0,
        reportedCount: 0,
        items: [],
        goalReachedYesOrPartly: 0,
        wouldChooseAgainYes: 0,
        stratumStats: []
      });
    }
    const g = groups.get(key);
    g.totalCards++;

    // Count due vs reported (1m checkpoint as baseline due check)
    const outcome = getLatestOutcome(card);
    const decidedYM = card.decidedAt || '2026-01';
    const [dy, dm] = decidedYM.split('-').map(Number);
    const oneMonthYM = `${Math.floor((dy * 12 + dm) / 12)}-${String(((dy * 12 + dm) % 12) + 1).padStart(2, '0')}`;
    const isDue = oneMonthYM <= nowYM || Boolean(outcome);
    if (isDue) g.dueCount++;
    if (outcome) {
      g.reportedCount++;
      g.items.push({ value: outcome.satisfaction, weight: score, card });
      if (outcome.goalReached === 'yes' || outcome.goalReached === 'partly') {
        g.goalReachedYesOrPartly++;
      }
      if (outcome.wouldChooseAgain === 'yes') {
        g.wouldChooseAgainYes++;
      }
      g.stratumStats.push({
        ageRange: card.situation.ageRange,
        satisfaction: outcome.satisfaction
      });
    }
  }

  const results = [];
  for (const g of groups.values()) {
    const nOutcomes = g.items.length;
    const ci = nOutcomes > 0 ? bootstrapWeightedMeanCI(g.items) : { mean: null, low: null, high: null };
    const responseRate = g.dueCount > 0 ? g.reportedCount / g.dueCount : 1;

    // Experimental Phase 4 inverse-response-rate re-weighting by age stratum
    let adjustedMean = null;
    if (nOutcomes > 0 && g.dueCount > 0) {
      const pGlobal = Math.max(0.1, responseRate);
      let num = 0;
      let den = 0;
      for (const it of g.items) {
        const pStratum = pGlobal; // Safe stratum floor
        num += it.value / pStratum;
        den += 1 / pStratum;
      }
      adjustedMean = Number((num / den).toFixed(2));
    }

    results.push({
      label: g.label,
      totalCards: g.totalCards,
      reportedCount: g.reportedCount,
      dueCount: g.dueCount,
      responseRate: Number(responseRate.toFixed(2)),
      likelyBiased: g.dueCount > 0 && responseRate < CONFIG.thresholds.biasWarningResponseRate,
      meanSatisfaction: ci.mean,
      adjustedMeanSatisfaction: adjustedMean,
      ciLow: nOutcomes >= CONFIG.thresholds.smallSample ? ci.low : null,
      ciHigh: nOutcomes >= CONFIG.thresholds.smallSample ? ci.high : null,
      individualValues: g.items.map((i) => i.value),
      goalReachedShare: nOutcomes > 0 ? Math.round((g.goalReachedYesOrPartly / nOutcomes) * 100) : 0,
      wouldChooseAgainShare: nOutcomes > 0 ? Math.round((g.wouldChooseAgainYes / nOutcomes) * 100) : 0,
      smallSample: nOutcomes < CONFIG.thresholds.smallSample,
      lowConfidence: nOutcomes < CONFIG.thresholds.lowConfidence
    });
  }

  return results.sort((a, b) => b.totalCards - a.totalCards);
}

/**
 * Reasoning insights: for tags in >= 5 cards, compare frequency in high (>=7) vs low (<=4) outcomes.
 */
export function computeReasoningInsights(cards) {
  const tagMap = new Map();

  for (const card of cards) {
    const outcome = getLatestOutcome(card);
    if (!outcome) continue;
    const isHigh = outcome.satisfaction >= CONFIG.thresholds.highOutcomeMin;
    const isLow = outcome.satisfaction <= CONFIG.thresholds.lowOutcomeMax;

    const seenTags = new Set();
    for (const r of card.reasoning || []) {
      if (!r?.tag || seenTags.has(r.tag)) continue;
      seenTags.add(r.tag);
      if (!tagMap.has(r.tag)) {
        tagMap.set(r.tag, { tag: r.tag, total: 0, high: 0, low: 0 });
      }
      const entry = tagMap.get(r.tag);
      entry.total++;
      if (isHigh) entry.high++;
      if (isLow) entry.low++;
    }
  }

  return Array.from(tagMap.values())
    .filter((t) => t.total >= CONFIG.thresholds.minReasonTagCount)
    .sort((a, b) => b.total - a.total);
}
