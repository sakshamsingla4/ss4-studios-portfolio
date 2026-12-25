/**
 * LIFEFORK Decision Card Schema Validator
 * Enforces PRD Section 7 rules with clear, actionable error messages.
 */
import { CONFIG } from './config.js';

const ID_RE = /^lf-\d{4}-\d{4,}$/;
const YM_RE = /^\d{4}-(0[1-9]|1[0-2])$/;
const COUNTRY_RE = /^[A-Z]{2}$/;

/**
 * Validate a Decision Card object against schema v1.0.
 * @param {object} card
 * @returns {{ valid: boolean, errors: Array<{ field: string, message: string }> }}
 */
export function validateCard(card) {
  const errors = [];
  const err = (field, message) => errors.push({ field, message });

  if (!card || typeof card !== 'object') {
    err('card', 'Card must be a JSON object.');
    return { valid: false, errors };
  }

  if (card.schemaVersion !== CONFIG.schemaVersion) {
    err('schemaVersion', `schemaVersion must be "${CONFIG.schemaVersion}".`);
  }

  if (typeof card.id !== 'string' || !ID_RE.test(card.id)) {
    err('id', 'id must match format lf-YYYY-NNNN (e.g., lf-2026-0001).');
  }

  if (card.parentId !== null && (typeof card.parentId !== 'string' || !ID_RE.test(card.parentId))) {
    err('parentId', 'parentId must be null or a valid card id (lf-YYYY-NNNN).');
  }

  if (!['private', 'public'].includes(card.visibility)) {
    err('visibility', 'visibility must be "private" or "public".');
  }

  if (typeof card.createdAt !== 'string' || !YM_RE.test(card.createdAt)) {
    err('createdAt', 'createdAt must be YYYY-MM format (no exact days).');
  }

  if (typeof card.decidedAt !== 'string' || !YM_RE.test(card.decidedAt)) {
    err('decidedAt', 'decidedAt must be YYYY-MM format (no exact days).');
  }

  // Situation profile
  const sit = card.situation;
  if (!sit || typeof sit !== 'object') {
    err('situation', 'situation object is required.');
  } else {
    const allowedDomains = card.visibility === 'public'
      ? CONFIG.domains
      : [...CONFIG.domains, ...CONFIG.publicExcludedDomains];

    if (!allowedDomains.includes(sit.domain)) {
      err('situation.domain', `domain must be one of: ${allowedDomains.join(', ')}.`);
    }
    if (card.visibility === 'public' && CONFIG.publicExcludedDomains.includes(sit.domain)) {
      err('situation.domain', `domain "${sit.domain}" is excluded from public cards in v1.`);
    }
    if (!CONFIG.ageRanges.includes(sit.ageRange)) {
      err('situation.ageRange', `ageRange must be one of: ${CONFIG.ageRanges.join(', ')}.`);
    }
    if (!sit.region || typeof sit.region !== 'object') {
      err('situation.region', 'region object with country and type is required.');
    } else {
      if (typeof sit.region.country !== 'string' || !COUNTRY_RE.test(sit.region.country)) {
        err('situation.region.country', 'country must be a 2-letter uppercase ISO code (e.g., IN).');
      }
      if (!CONFIG.regionTypes.includes(sit.region.type)) {
        err('situation.region.type', `region.type must be one of: ${CONFIG.regionTypes.join(', ')}.`);
      }
    }
    if (typeof sit.goal !== 'string' || sit.goal.trim().length < 3 || sit.goal.length > 140) {
      err('situation.goal', 'goal is required (3 to 140 characters).');
    }
    if (sit.budgetRange !== undefined && sit.budgetRange !== null && sit.budgetRange !== '' &&
        !CONFIG.budgetRanges.includes(sit.budgetRange)) {
      err('situation.budgetRange', `budgetRange must be one of the fixed bands: ${CONFIG.budgetRanges.join(', ')}.`);
    }
    if (sit.constraints !== undefined) {
      if (!Array.isArray(sit.constraints) || sit.constraints.length > 5) {
        err('situation.constraints', 'constraints must be an array of at most 5 tags.');
      } else {
        for (const tag of sit.constraints) {
          if (!CONFIG.constraintTags.includes(tag)) {
            err('situation.constraints', `Unknown constraint tag "${tag}".`);
          }
        }
      }
    }
  }

  // Options
  if (!Array.isArray(card.options) || card.options.length < 2 || card.options.length > 6) {
    err('options', 'options must have between 2 and 6 items.');
  } else {
    const optionIds = new Set();
    card.options.forEach((opt, idx) => {
      if (!opt || typeof opt.id !== 'string' || !opt.id.trim()) {
        err(`options[${idx}].id`, 'Each option requires a non-empty id.');
      } else {
        optionIds.add(opt.id);
      }
      if (typeof opt.label !== 'string' || !opt.label.trim() || opt.label.length > 80) {
        err(`options[${idx}].label`, 'Each option label must be 1 to 80 characters.');
      }
    });
    if (typeof card.chosenOptionId !== 'string' || !optionIds.has(card.chosenOptionId)) {
      err('chosenOptionId', 'chosenOptionId must match one of the option ids.');
    }
  }

  if (card.confidenceAtDecision !== undefined && card.confidenceAtDecision !== null) {
    const c = card.confidenceAtDecision;
    if (!Number.isInteger(c) || c < 1 || c > 10) {
      err('confidenceAtDecision', 'confidenceAtDecision must be an integer between 1 and 10.');
    }
  }

  // Reasoning
  if (!Array.isArray(card.reasoning) || card.reasoning.length < 1 || card.reasoning.length > 5) {
    err('reasoning', 'reasoning must contain 1 to 5 items.');
  } else {
    card.reasoning.forEach((r, idx) => {
      if (!r || !CONFIG.reasonTags.includes(r.tag)) {
        err(`reasoning[${idx}].tag`, `tag must be one of: ${CONFIG.reasonTags.join(', ')}.`);
      }
      if (r.text !== undefined && r.text !== null && (typeof r.text !== 'string' || r.text.length > 140)) {
        err(`reasoning[${idx}].text`, 'reasoning text must be at most 140 characters.');
      }
    });
  }

  if (!Array.isArray(card.forkDiff)) {
    err('forkDiff', 'forkDiff must be an array.');
  }

  // Outcomes
  if (!Array.isArray(card.outcomes)) {
    err('outcomes', 'outcomes must be an array.');
  } else {
    card.outcomes.forEach((o, idx) => {
      if (!o || !CONFIG.checkpoints.includes(o.checkpoint)) {
        err(`outcomes[${idx}].checkpoint`, 'checkpoint must be 1m, 1y, or 5y.');
      }
      if (typeof o.dueAt !== 'string' || !YM_RE.test(o.dueAt)) {
        err(`outcomes[${idx}].dueAt`, 'dueAt must be YYYY-MM.');
      }
      if (o.recordedAt !== undefined && o.recordedAt !== null && !YM_RE.test(o.recordedAt)) {
        err(`outcomes[${idx}].recordedAt`, 'recordedAt must be YYYY-MM.');
      }
      if (!Number.isInteger(o.satisfaction) || o.satisfaction < 1 || o.satisfaction > 10) {
        err(`outcomes[${idx}].satisfaction`, 'satisfaction must be an integer 1 to 10.');
      }
      if (!['yes', 'partly', 'no'].includes(o.goalReached)) {
        err(`outcomes[${idx}].goalReached`, 'goalReached must be yes, partly, or no.');
      }
      if (!['yes', 'no', 'unsure'].includes(o.wouldChooseAgain)) {
        err(`outcomes[${idx}].wouldChooseAgain`, 'wouldChooseAgain must be yes, no, or unsure.');
      }
    });
  }

  if (!['active', 'withdrawn', 'flagged'].includes(card.status)) {
    err('status', 'status must be active, withdrawn, or flagged.');
  }

  return { valid: errors.length === 0, errors };
}

/**
 * Generate a new card ID in format lf-YYYY-NNNN.
 */
export function generateCardId(existingIds = []) {
  const year = new Date().getFullYear();
  const prefix = `lf-${year}-`;
  let maxNum = 0;
  for (const id of existingIds) {
    if (typeof id === 'string' && id.startsWith(prefix)) {
      const n = parseInt(id.slice(prefix.length), 10);
      if (!Number.isNaN(n) && n > maxNum) maxNum = n;
    }
  }
  return `${prefix}${String(maxNum + 1).padStart(4, '0')}`;
}

/**
 * Add months to a YYYY-MM string.
 */
export function addMonthsYM(ym, months) {
  const [y, m] = ym.split('-').map(Number);
  const total = (y * 12 + (m - 1)) + months;
  const ny = Math.floor(total / 12);
  const nm = (total % 12) + 1;
  return `${ny}-${String(nm).padStart(2, '0')}`;
}
