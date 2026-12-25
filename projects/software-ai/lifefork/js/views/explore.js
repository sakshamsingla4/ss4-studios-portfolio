/**
 * LIFEFORK Explore & Results View (Phases 1 & 2)
 */
import { CONFIG } from '../config.js';
import { findSimilarCards } from '../matcher.js';
import { aggregateByOption, computeReasoningInsights } from '../stats.js';
import { renderRangeChartSVG } from '../charts.js';
import { initEmbeddings } from '../embeddings.js';
import { t } from '../i18n.js';
import { esc, optionLabel } from '../ui-helpers.js';

const EXAMPLE_PROMPTS = [
  { label: 'BCA vs Self-taught (INR 20k-50k)', domain: 'education', ageRange: '18-22', budgetRange: 'INR 20000-50000', regionType: 'small-city', goal: 'Start a tech career without high college debt', constraints: ['limited-budget', 'family-expectation'] },
  { label: 'Stable job vs Startup', domain: 'career', ageRange: '23-27', budgetRange: 'INR 50000-150000', regionType: 'metro', goal: 'Weigh stable corporate job against early-stage startup', constraints: ['family-expectation'] },
  { label: 'Shop expansion loan', domain: 'business', ageRange: '28-35', budgetRange: 'INR 150000-500000', regionType: 'small-city', goal: 'Take a loan to expand neighborhood retail shop', constraints: ['debt', 'limited-budget'] }
];

export function renderExplore(container, { cards, navigate }) {
  const publicCards = cards.filter((c) => c.visibility === 'public' && c.status !== 'withdrawn');

  container.innerHTML = `
    <section class="panel">
      <h2>${esc(t('explore.title', 'Explore Similar Decisions'))}</h2>
      <p style="color:var(--text-muted);margin-top:-0.4rem;">${esc(t('explore.subtitle'))}</p>

      <div class="chips" style="margin-bottom:0.8rem;">
        ${EXAMPLE_PROMPTS.map((p, i) => `<button type="button" class="tag-btn example-btn" data-idx="${i}">${esc(p.label)}</button>`).join('')}
      </div>

      <form id="explore-form">
        <div class="field">
          <label for="q-domain">Domain</label>
          <select id="q-domain" class="select">
            ${CONFIG.domains.map((d) => `<option value="${d}">${d}</option>`).join('')}
          </select>
        </div>
        <div class="field">
          <label for="q-goal">Your goal (1 sentence)</label>
          <input id="q-goal" class="input" type="text" maxlength="140" placeholder="e.g., Start a tech career without debt" required />
        </div>
        <div class="diff-grid">
          <div class="field">
            <label for="q-age">Age band</label>
            <select id="q-age" class="select">
              ${CONFIG.ageRanges.map((a) => `<option value="${a}" ${a === '18-22' ? 'selected' : ''}>${a}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label for="q-budget">Budget band</label>
            <select id="q-budget" class="select">
              ${CONFIG.budgetRanges.map((b) => `<option value="${b}">${b}</option>`).join('')}
            </select>
          </div>
        </div>
        <div class="field">
          <label for="q-region">Region type</label>
          <select id="q-region" class="select">
            ${CONFIG.regionTypes.map((r) => `<option value="${r}">${r}</option>`).join('')}
          </select>
        </div>
        <div class="field">
          <label>Constraints</label>
          <div class="chips" id="q-constraints">
            ${CONFIG.constraintTags.slice(0, 6).map((c) => `<button type="button" class="tag-btn" data-tag="${c}" aria-pressed="false">${c}</button>`).join('')}
          </div>
        </div>
        <button type="submit" class="btn btn-primary" style="width:100%;">${esc(t('explore.searchBtn', 'Find Similar Cards'))}</button>
      </form>
    </section>

    <div id="explore-results"></div>

    <section class="panel">
      <h3>Recent Public Cards (${publicCards.length})</h3>
      <div class="card-grid">
        ${publicCards.slice(0, 6).map((c) => renderCardSummary(c)).join('')}
      </div>
    </section>
  `;

  const selectedConstraints = new Set();
  container.querySelectorAll('#q-constraints .tag-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const tag = btn.dataset.tag;
      const pressed = btn.getAttribute('aria-pressed') === 'true';
      btn.setAttribute('aria-pressed', String(!pressed));
      if (pressed) selectedConstraints.delete(tag);
      else selectedConstraints.add(tag);
    });
  });

  container.querySelectorAll('.example-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const ex = EXAMPLE_PROMPTS[Number(btn.dataset.idx)];
      container.querySelector('#q-domain').value = ex.domain;
      container.querySelector('#q-goal').value = ex.goal;
      container.querySelector('#q-age').value = ex.ageRange;
      container.querySelector('#q-budget').value = ex.budgetRange;
      container.querySelector('#q-region').value = ex.regionType;
      selectedConstraints.clear();
      container.querySelectorAll('#q-constraints .tag-btn').forEach((tb) => {
        const on = ex.constraints.includes(tb.dataset.tag);
        tb.setAttribute('aria-pressed', String(on));
        if (on) selectedConstraints.add(tb.dataset.tag);
      });
      container.querySelector('#explore-form').requestSubmit();
    });
  });

  container.querySelector('#explore-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    const resultsEl = container.querySelector('#explore-results');
    resultsEl.innerHTML = `<div class="panel"><p>Matching similar situations…</p></div>`;

    const useEmbeddings = await initEmbeddings();
    const query = {
      domain: container.querySelector('#q-domain').value,
      goal: container.querySelector('#q-goal').value,
      ageRange: container.querySelector('#q-age').value,
      budgetRange: container.querySelector('#q-budget').value,
      regionType: container.querySelector('#q-region').value,
      constraints: Array.from(selectedConstraints)
    };

    const matches = await findSimilarCards(query, publicCards, { useEmbeddings });
    renderResults(resultsEl, matches, navigate);
  });

  container.addEventListener('click', (e) => {
    const cardBtn = e.target.closest('[data-open-card]');
    if (cardBtn) navigate('card', { id: cardBtn.dataset.openCard });
  });
}

function renderResults(el, matches, navigate) {
  const n = matches.length;
  const notice = `<div class="notice">${esc(t('explore.honestNotice'))}</div>`;

  // PR-8: Fewer than 3 cards -> hide individual cards, show only count
  if (n < CONFIG.thresholds.minGroupVisibility) {
    el.innerHTML = `
      <section class="panel">
        <h3>Results (${n} matched)</h3>
        ${notice}
        <div class="notice notice-warn">${esc(t('explore.privacySuppressed'))}</div>
      </section>
    `;
    return;
  }

  const groups = aggregateByOption(matches);
  const insights = computeReasoningInsights(matches.map((m) => m.card));

  el.innerHTML = `
    <section class="panel">
      <h3>Results (${n} similar cards)</h3>
      ${notice}
      ${n < CONFIG.thresholds.smallSample ? `<div class="notice notice-warn">${esc(t('explore.smallSample'))}</div>` : ''}
      ${n >= CONFIG.thresholds.smallSample && n < CONFIG.thresholds.lowConfidence ? `<div class="notice notice-warn">${esc(t('explore.lowConfidence'))}</div>` : ''}

      <div class="card-grid">
        ${groups.map((g) => `
          <div class="panel panel-elevated" style="margin-bottom:0;">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
              <strong>${esc(g.label)}</strong>
              <span class="chip chip-primary">n = ${g.totalCards}</span>
            </div>
            ${renderRangeChartSVG(g)}
            <div class="chips" style="margin-top:0.35rem;">
              <span class="chip">${g.reportedCount} of ${g.dueCount} due outcomes reported</span>
              <span class="chip chip-good">Goal reached: ${g.goalReachedShare}%</span>
              <span class="chip">Choose again: ${g.wouldChooseAgainShare}%</span>
              ${g.likelyBiased ? `<span class="chip chip-warn">Likely biased toward positive reports</span>` : ''}
              ${g.adjustedMeanSatisfaction !== null ? `<span class="chip" title="Experimental inverse-response-rate adjusted mean">Adjusted mean: ${g.adjustedMeanSatisfaction}</span>` : ''}
            </div>
          </div>
        `).join('')}
      </div>

      ${insights.length ? `
        <div class="panel panel-elevated" style="margin-top:1rem;margin-bottom:0;">
          <h4>Reasoning Insights (associated with outcomes)</h4>
          <p style="font-size:0.85rem;color:var(--text-muted);">Tags appearing in at least 5 matched cards. "Associated with" does not mean "causes".</p>
          ${insights.map((ins) => `
            <div style="margin-bottom:0.5rem;">
              <strong>${esc(ins.tag)}</strong> (n = ${ins.total}) —
              <span class="chip chip-good">High (≥7): ${ins.high}</span>
              <span class="chip chip-bad">Low (≤4): ${ins.low}</span>
            </div>
          `).join('')}
        </div>
      ` : ''}
    </section>

    <section class="panel">
      <h3>Matched Cards (${n})</h3>
      <div class="card-grid">
        ${matches.map((m) => renderMatchCard(m)).join('')}
      </div>
    </section>
  `;

  el.querySelectorAll('[data-open-card]').forEach((btn) => {
    btn.addEventListener('click', () => navigate('card', { id: btn.dataset.openCard }));
  });
}

function renderCardSummary(card) {
  const latest = card.outcomes?.[card.outcomes.length - 1];
  return `
    <article class="decision-card">
      <div class="chips" style="margin-bottom:0.4rem;">
        <span class="chip chip-primary">${esc(card.situation.domain)}</span>
        <span class="chip">${esc(card.situation.ageRange)}</span>
        ${card.isSample ? '<span class="chip chip-secondary">sample</span>' : ''}
        ${card.parentId ? `<span class="chip chip-secondary">fork of ${esc(card.parentId)}</span>` : ''}
      </div>
      <p style="margin:0.35rem 0;font-weight:600;">${esc(card.situation.goal)}</p>
      <p style="margin:0.25rem 0;font-size:0.85rem;color:var(--text-muted);">
        Chose: <strong>${esc(optionLabel(card, card.chosenOptionId))}</strong>
        ${latest ? ` · Outcome (${latest.checkpoint}): <strong>${latest.satisfaction}/10</strong>` : ' · No outcome yet'}
      </p>
      <button class="btn btn-sm" type="button" data-open-card="${esc(card.id)}">Open Card</button>
    </article>
  `;
}

function renderMatchCard(match) {
  const { card, score, matchedFields, breakdown } = match;
  const pct = Math.round(score * 100);
  const latest = card.outcomes?.[card.outcomes.length - 1];
  return `
    <article class="decision-card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
        <span class="chip chip-primary">Match ${pct}%</span>
        <span class="chip">${esc(card.id)}</span>
      </div>
      <p style="margin:0.5rem 0;font-weight:600;">${esc(card.situation.goal)}</p>
      <p style="font-size:0.85rem;color:var(--text-muted);">
        Chose: <strong>${esc(optionLabel(card, card.chosenOptionId))}</strong>
        ${latest ? ` · Satisfaction: <strong>${latest.satisfaction}/10</strong>` : ''}
      </p>
      <details style="margin:0.5rem 0;font-size:0.85rem;">
        <summary style="cursor:pointer;color:var(--primary);">Why this match (${matchedFields.length} fields)</summary>
        <ul style="margin:0.4rem 0 0 1.1rem;padding:0;color:var(--text-muted);">
          ${Object.entries(breakdown).map(([k, v]) => `<li>${esc(k)}: sim ${Math.round(v.sim * 100)}% × weight ${v.weight}</li>`).join('')}
        </ul>
      </details>
      <button class="btn btn-sm" type="button" data-open-card="${esc(card.id)}">View &amp; Fork</button>
    </article>
  `;
}
