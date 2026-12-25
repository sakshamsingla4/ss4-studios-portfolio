/**
 * LIFEFORK Phase 4 AI Card Writer ("Write my card")
 * Built behind a provider-agnostic interface.
 * Strictly enforces FR-G3: NEVER writes outcomes[] and NEVER picks chosenOptionId.
 */
import { CONFIG } from './config.js';

let activeProvider = null;

/**
 * Local zero-API heuristic parser (default offline fallback).
 */
export const LocalHeuristicProvider = {
  name: 'local-heuristic',
  async draftFromStory(storyText) {
    const text = (storyText || '').trim();
    const lower = text.toLowerCase();

    let domain = 'other';
    if (/\b(degree|college|bca|btech|study|course|exam|learn)\b/.test(lower)) domain = 'education';
    else if (/\b(job|startup|offer|salary|career|company|resign)\b/.test(lower)) domain = 'career';
    else if (/\b(shop|business|loan|kitchen|clients|agency|brand)\b/.test(lower)) domain = 'business';
    else if (/\b(crop|farm|acre|wheat|irrigation|dairy|tractor)\b/.test(lower)) domain = 'agriculture';

    const constraints = [];
    if (/\b(budget|money|fees|afford|cheap)\b/.test(lower)) constraints.push('limited-budget');
    if (/\b(family|parents)\b/.test(lower)) constraints.push('family-expectation');
    if (/\b(loan|emi|debt)\b/.test(lower)) constraints.push('debt');
    if (/\b(urgent|quickly|months)\b/.test(lower)) constraints.push('time-pressure');

    const reasons = [];
    if (/\b(cost|fees|afford|cheap)\b/.test(lower)) reasons.push({ tag: 'cost', text: '' });
    if (/\b(family|parents)\b/.test(lower)) reasons.push({ tag: 'family', text: '' });
    if (/\b(safe|stable|security)\b/.test(lower)) reasons.push({ tag: 'safety', text: '' });
    if (/\b(fast|quick|speed)\b/.test(lower)) reasons.push({ tag: 'speed', text: '' });
    if (reasons.length === 0) reasons.push({ tag: 'growth', text: '' });

    // Extract "X vs Y" or "between X and Y" if present
    let options = [{ id: 'o1', label: '' }, { id: 'o2', label: '' }];
    const vsMatch = text.match(/([A-Za-z0-9\s/-]{3,40})\s+(?:vs\.?|versus|or)\s+([A-Za-z0-9\s/-]{3,40})/i);
    if (vsMatch) {
      options = [
        { id: 'o1', label: vsMatch[1].trim().slice(0, 80) },
        { id: 'o2', label: vsMatch[2].trim().slice(0, 80) }
      ];
    }

    return {
      domain,
      goal: text.slice(0, 140),
      constraints: constraints.slice(0, 5),
      options,
      reasoning: reasons.slice(0, 5),
      // FR-G3: NEVER set chosenOptionId or outcomes
      chosenOptionId: null,
      outcomes: []
    };
  }
};

export function setAIProvider(provider) {
  activeProvider = provider;
}

export async function draftCardFromStory(storyText) {
  const provider = activeProvider || LocalHeuristicProvider;
  const draft = await provider.draftFromStory(storyText);
  // Safety guard (FR-G3): strip any chosenOptionId or outcomes even if a custom provider returned them
  return {
    ...draft,
    domain: CONFIG.domains.includes(draft.domain) ? draft.domain : 'other',
    chosenOptionId: null,
    outcomes: []
  };
}
