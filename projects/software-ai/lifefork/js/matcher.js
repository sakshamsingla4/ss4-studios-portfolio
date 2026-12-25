/**
 * LIFEFORK Matching Engine
 * Implements PRD Section 8.1 weighted similarity, Phase 1 Jaccard + Phase 2 cosine embeddings.
 */
import { CONFIG } from './config.js';
import { getEmbedding, cosineSimilarity } from './embeddings.js';

const STOPWORDS = new Set(['a', 'an', 'the', 'to', 'of', 'in', 'on', 'for', 'and', 'or', 'with', 'my', 'i', 'is', 'vs']);

export function tokenize(text) {
  if (!text || typeof text !== 'string') return new Set();
  return new Set(
    text.toLowerCase()
      .replace(/[^a-z0-9\s]/g, ' ')
      .split(/\s+/)
      .filter((w) => w.length > 1 && !STOPWORDS.has(w))
  );
}

export function jaccard(setA, setB) {
  if (!setA.size && !setB.size) return 0;
  let inter = 0;
  for (const item of setA) {
    if (setB.has(item)) inter++;
  }
  const union = setA.size + setB.size - inter;
  return union === 0 ? 0 : inter / union;
}

function bandSimilarity(valA, valB, orderedList) {
  if (!valA || !valB) return 0;
  if (valA === valB) return 1;
  const idxA = orderedList.indexOf(valA);
  const idxB = orderedList.indexOf(valB);
  if (idxA >= 0 && idxB >= 0 && Math.abs(idxA - idxB) === 1) return 0.5;
  return 0;
}

/**
 * Score a single card against a query situation.
 * Returns null if domain differs or status is withdrawn.
 */
export async function scoreCard(query, card, { useEmbeddings = false } = {}) {
  if (!card || card.status === 'withdrawn') return null;
  if (!query?.domain || card.situation?.domain !== query.domain) return null;

  const w = CONFIG.weights;
  const breakdown = {};

  // 1. Domain (required, 0.25)
  breakdown.domain = { sim: 1, weight: w.domain, matched: true };

  // 2. Goal text (0.20): Phase 2 embedding cosine or Phase 1 Jaccard
  let goalSim = jaccard(tokenize(query.goal || ''), tokenize(card.situation.goal || ''));
  let goalMethod = 'keywords';
  if (useEmbeddings && query.goal && card.situation.goal) {
    const [qVec, cVec] = await Promise.all([
      getEmbedding(query.goal),
      getEmbedding(card.situation.goal)
    ]);
    if (qVec && cVec) {
      goalSim = cosineSimilarity(qVec, cVec);
      goalMethod = 'embedding';
    }
  }
  breakdown.goal = { sim: goalSim, weight: w.goal, matched: goalSim > 0.15, method: goalMethod };

  // 3. Age range (0.15)
  const ageSim = bandSimilarity(query.ageRange, card.situation.ageRange, CONFIG.ageRanges);
  breakdown.ageRange = { sim: ageSim, weight: w.ageRange, matched: ageSim > 0 };

  // 4. Budget range (0.15)
  const budgetSim = bandSimilarity(query.budgetRange, card.situation.budgetRange, CONFIG.budgetRanges);
  breakdown.budgetRange = { sim: budgetSim, weight: w.budgetRange, matched: budgetSim > 0 };

  // 5. Region type (0.10)
  const regionSim = (query.regionType && query.regionType === card.situation.region?.type) ? 1 : 0;
  breakdown.regionType = { sim: regionSim, weight: w.regionType, matched: regionSim > 0 };

  // 6. Constraints (0.10)
  const qConstraints = new Set(query.constraints || []);
  const cConstraints = new Set(card.situation.constraints || []);
  const constraintSim = jaccard(qConstraints, cConstraints);
  breakdown.constraints = { sim: constraintSim, weight: w.constraints, matched: constraintSim > 0 };

  // 7. Option labels (0.05)
  const qOptTokens = tokenize((query.optionsText || ''));
  const cOptTokens = tokenize((card.options || []).map((o) => o.label).join(' '));
  const optSim = jaccard(qOptTokens, cOptTokens);
  breakdown.options = { sim: optSim, weight: w.options, matched: optSim > 0 };

  const totalScore = Object.values(breakdown).reduce((acc, item) => acc + item.sim * item.weight, 0);

  return {
    card,
    score: Number(totalScore.toFixed(4)),
    breakdown,
    matchedFields: Object.entries(breakdown)
      .filter(([, v]) => v.matched)
      .map(([k]) => k)
  };
}

/**
 * Find and rank matching cards above CONFIG.thresholds.minScore (0.35).
 */
export async function findSimilarCards(query, cards, options = {}) {
  const scored = [];
  for (const card of cards) {
    const res = await scoreCard(query, card, options);
    if (res && res.score >= CONFIG.thresholds.minScore) {
      scored.push(res);
    }
  }
  scored.sort((a, b) => b.score - a.score);
  return scored;
}
