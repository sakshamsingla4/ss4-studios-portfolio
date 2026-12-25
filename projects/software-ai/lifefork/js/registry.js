/**
 * LIFEFORK Registry Adapter (Phase 3+)
 * Supports both:
 *  1) GitHub Static Registry (/index.json + pre-filled GitHub Issue submission)
 *  2) Optional Free-Tier Backend (e.g., Supabase / Cloudflare Workers) with offline outbox sync.
 */
import { CONFIG } from './config.js';
import { validateCard } from './schema.js';
import { lintCard } from './privacy-lint.js';

const OUTBOX_KEY = 'lifefork_sync_outbox_v1';

export async function fetchPublicIndex() {
  try {
    const url = CONFIG.registry.mode === 'backend' && CONFIG.registry.backendUrl
      ? `${CONFIG.registry.backendUrl}/cards`
      : CONFIG.registry.indexUrl;
    const res = await fetch(url, { cache: 'no-cache' });
    if (!res.ok) return [];
    const data = await res.json();
    return Array.isArray(data) ? data : (data.cards || []);
  } catch {
    return [];
  }
}

/**
 * Build a pre-filled GitHub Issue URL for submitting a public card (Phase 3).
 */
export function buildGitHubIssueUrl(card) {
  const repo = CONFIG.registry.githubRepo;
  const title = encodeURIComponent(`[Card Submission] ${card.id} (${card.situation.domain})`);
  const body = encodeURIComponent(
    `### LIFEFORK Public Card Submission\n\n` +
    `- I confirm I am 18 or older and this card contains no personal identifying details.\n\n` +
    `\`\`\`json\n${JSON.stringify(card, null, 2)}\n\`\`\`\n`
  );
  return `https://github.com/${repo}/issues/new?title=${title}&labels=card-submission&body=${body}`;
}

/**
 * Publish a card via configured adapter, or queue in offline outbox if offline.
 */
export async function submitPublicCard(card) {
  const schemaCheck = validateCard(card);
  if (!schemaCheck.valid) {
    return { ok: false, reason: 'schema', errors: schemaCheck.errors };
  }
  const lint = lintCard(card);
  if (!lint.ok) {
    return { ok: false, reason: 'privacy', findings: lint.findings, hasSelfHarm: lint.hasSelfHarm };
  }

  if (CONFIG.registry.mode === 'backend' && CONFIG.registry.backendUrl) {
    if (typeof navigator !== 'undefined' && !navigator.onLine) {
      queueOutbox(card);
      return { ok: true, mode: 'queued-offline' };
    }
    const res = await fetch(`${CONFIG.registry.backendUrl}/cards`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(card)
    });
    if (!res.ok) {
      queueOutbox(card);
      return { ok: false, reason: 'network' };
    }
    return { ok: true, mode: 'backend' };
  }

  // Default: GitHub static registry via pre-filled Issue
  return {
    ok: true,
    mode: 'github-issue',
    issueUrl: buildGitHubIssueUrl(card)
  };
}

function queueOutbox(card) {
  try {
    const queue = JSON.parse(localStorage.getItem(OUTBOX_KEY) || '[]');
    queue.push({ card, queuedAt: new Date().toISOString() });
    localStorage.setItem(OUTBOX_KEY, JSON.stringify(queue));
  } catch { /* ignore */ }
}

export async function flushOutbox() {
  if (CONFIG.registry.mode !== 'backend' || !CONFIG.registry.backendUrl) return 0;
  try {
    const queue = JSON.parse(localStorage.getItem(OUTBOX_KEY) || '[]');
    if (!queue.length) return 0;
    let sent = 0;
    const remaining = [];
    for (const item of queue) {
      try {
        const res = await fetch(`${CONFIG.registry.backendUrl}/cards`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(item.card)
        });
        if (res.ok) sent++;
        else remaining.push(item);
      } catch {
        remaining.push(item);
      }
    }
    localStorage.setItem(OUTBOX_KEY, JSON.stringify(remaining));
    return sent;
  } catch {
    return 0;
  }
}
