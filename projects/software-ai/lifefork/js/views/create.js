/**
 * LIFEFORK Create Screen (5-Step Wizard + Quick Templates + AI Draft + Privacy Preview)
 */
import { CONFIG } from '../config.js';
import { validateCard, generateCardId } from '../schema.js';
import { lintCard } from '../privacy-lint.js';
import { saveCard } from '../storage.js';
import { draftCardFromStory } from '../ai-writer.js';
import { esc } from '../ui-helpers.js';

const STARTER_TEMPLATES = [
  { label: 'Course vs Self-Taught', domain: 'education', goal: 'Start a tech career on a limited budget', options: ['College degree', 'Self-taught portfolio & freelancing'] },
  { label: 'Stable Job vs Startup', domain: 'career', goal: 'Choose between a stable job and an early-stage startup', options: ['Keep stable job', 'Join early-stage startup'] },
  { label: 'Business Expansion Loan', domain: 'business', goal: 'Decide whether to take a loan to expand my shop', options: ['Take expansion loan', 'Grow slowly from profits'] }
];

export function renderCreate(container, { cards, onCardsChanged, navigate }) {
  let step = 1;
  const draft = {
    schemaVersion: CONFIG.schemaVersion,
    id: generateCardId(cards.map((c) => c.id)),
    parentId: null,
    visibility: 'private',
    createdAt: new Date().toISOString().slice(0, 7),
    decidedAt: new Date().toISOString().slice(0, 7),
    situation: {
      domain: 'education',
      ageRange: '18-22',
      region: { country: 'IN', type: 'small-city' },
      goal: '',
      budgetRange: 'INR 20000-50000',
      constraints: []
    },
    options: [
      { id: 'o1', label: '' },
      { id: 'o2', label: '' }
    ],
    chosenOptionId: 'o1',
    confidenceAtDecision: 7,
    reasoning: [{ tag: 'cost', text: '' }],
    forkDiff: [],
    outcomes: [],
    status: 'active'
  };

  function render() {
    const lint = lintCard(draft);
    const schemaCheck = validateCard(draft);

    container.innerHTML = `
      <section class="panel">
        <h2>Record a Decision Card</h2>
        <div class="stepper" aria-label="Step ${step} of 5">
          ${[1, 2, 3, 4, 5].map((s) => `<div class="step-pill ${s < step ? 'done' : s === step ? 'active' : ''}"></div>`).join('')}
        </div>

        ${step === 1 ? `
          <div class="panel panel-elevated">
            <p style="font-size:0.85rem;color:var(--text-muted);margin-top:0;">Optional: start from a template or let AI structure your plain-text story (you review every field).</p>
            <div class="chips" style="margin-bottom:0.6rem;">
              ${STARTER_TEMPLATES.map((tpl, i) => `<button type="button" class="tag-btn tpl-btn" data-tpl="${i}">${esc(tpl.label)}</button>`).join('')}
            </div>
            <details>
              <summary style="cursor:pointer;color:var(--primary);font-size:0.9rem;">Write my card from a story (AI Assist)</summary>
              <div style="margin-top:0.5rem;">
                <textarea id="ai-story" class="textarea" placeholder="Describe your decision in plain words (no names or exact numbers)..."></textarea>
                <button id="ai-draft-btn" type="button" class="btn btn-secondary btn-sm" style="margin-top:0.4rem;">Propose Structured Draft</button>
              </div>
            </details>
          </div>

          <div class="field">
            <label for="c-domain">1. Domain</label>
            <select id="c-domain" class="select">
              ${CONFIG.domains.map((d) => `<option value="${d}" ${draft.situation.domain === d ? 'selected' : ''}>${d}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label for="c-goal">Goal (max 140 chars, no names/numbers)</label>
            <input id="c-goal" class="input" maxlength="140" value="${esc(draft.situation.goal)}" placeholder="e.g., Start a tech career without debt" />
          </div>
          <div class="field">
            <label for="c-decided">Decision Month (YYYY-MM)</label>
            <input id="c-decided" class="input" type="month" value="${esc(draft.decidedAt)}" />
          </div>
        ` : ''}

        ${step === 2 ? `
          <div class="field">
            <label for="c-age">Age Range (band only)</label>
            <select id="c-age" class="select">
              ${CONFIG.ageRanges.map((a) => `<option value="${a}" ${draft.situation.ageRange === a ? 'selected' : ''}>${a}</option>`).join('')}
            </select>
          </div>
          <div class="diff-grid">
            <div class="field">
              <label for="c-country">Country (2-letter code)</label>
              <input id="c-country" class="input" maxlength="2" value="${esc(draft.situation.region.country)}" />
            </div>
            <div class="field">
              <label for="c-region">Region Type</label>
              <select id="c-region" class="select">
                ${CONFIG.regionTypes.map((r) => `<option value="${r}" ${draft.situation.region.type === r ? 'selected' : ''}>${r}</option>`).join('')}
              </select>
            </div>
          </div>
          <div class="field">
            <label for="c-budget">Budget Range</label>
            <select id="c-budget" class="select">
              ${CONFIG.budgetRanges.map((b) => `<option value="${b}" ${draft.situation.budgetRange === b ? 'selected' : ''}>${b}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label>Constraints (max 5)</label>
            <div class="chips" id="c-constraints">
              ${CONFIG.constraintTags.map((tag) => `<button type="button" class="tag-btn" data-tag="${tag}" aria-pressed="${draft.situation.constraints.includes(tag)}">${tag}</button>`).join('')}
            </div>
          </div>
        ` : ''}

        ${step === 3 ? `
          <h3>Options Considered (2 to 6)</h3>
          <div id="c-options-list">
            ${draft.options.map((opt, idx) => `
              <div class="field" style="display:flex;gap:0.5rem;align-items:center;">
                <input class="input opt-input" data-idx="${idx}" maxlength="80" value="${esc(opt.label)}" placeholder="Option ${idx + 1} (e.g., BCA degree)" />
                ${draft.options.length > 2 ? `<button type="button" class="btn btn-danger btn-sm rm-opt" data-idx="${idx}">✕</button>` : ''}
              </div>
            `).join('')}
          </div>
          ${draft.options.length < 6 ? `<button id="add-opt-btn" type="button" class="btn btn-sm">+ Add Option</button>` : ''}
        ` : ''}

        ${step === 4 ? `
          <div class="field">
            <label for="c-chosen">Option You Chose</label>
            <select id="c-chosen" class="select">
              ${draft.options.map((o) => `<option value="${esc(o.id)}" ${draft.chosenOptionId === o.id ? 'selected' : ''}>${esc(o.label || o.id)}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label for="c-conf">Confidence at Decision (1 to 10): <strong id="conf-val">${draft.confidenceAtDecision}</strong></label>
            <input id="c-conf" type="range" min="1" max="10" value="${draft.confidenceAtDecision}" style="width:100%;" />
          </div>
          <div class="field">
            <label for="c-reason-tag">Primary Reason Tag</label>
            <select id="c-reason-tag" class="select">
              ${CONFIG.reasonTags.map((rt) => `<option value="${rt}" ${draft.reasoning[0]?.tag === rt ? 'selected' : ''}>${rt}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label for="c-reason-text">One-sentence reason (optional, max 140 chars)</label>
            <input id="c-reason-text" class="input" maxlength="140" value="${esc(draft.reasoning[0]?.text || '')}" placeholder="Why this mattered most…" />
          </div>
        ` : ''}

        ${step === 5 ? `
          <h3>Privacy Preview</h3>
          <p style="font-size:0.85rem;color:var(--text-muted);">Review exactly what your card contains before saving.</p>
          ${lint.hasSelfHarm ? `<div class="notice notice-bad">${esc(lint.findings.find((f) => f.code === 'SELF_HARM').message)}</div>` : ''}
          ${lint.findings.filter((f) => f.code !== 'SELF_HARM').map((f) => `<div class="notice ${f.severity === 'error' ? 'notice-bad' : 'notice-warn'}">${esc(f.field)}: ${esc(f.message)}</div>`).join('')}
          ${!schemaCheck.valid ? `<div class="notice notice-bad">${schemaCheck.errors.map((e) => `${esc(e.field)}: ${esc(e.message)}`).join('<br>')}</div>` : ''}

          <pre class="panel panel-elevated" style="overflow-x:auto;font-size:0.78rem;">${esc(JSON.stringify(draft, null, 2))}</pre>

          <div class="field">
            <label for="c-vis">Visibility</label>
            <select id="c-vis" class="select">
              <option value="private" ${draft.visibility === 'private' ? 'selected' : ''}>Private (stays on this device only)</option>
              <option value="public" ${draft.visibility === 'public' ? 'selected' : ''}>Public (anonymized, included in Explore)</option>
            </select>
          </div>
        ` : ''}

        <div style="display:flex;justify-content:space-between;gap:0.5rem;margin-top:1rem;">
          ${step > 1 ? `<button id="prev-btn" type="button" class="btn">Back</button>` : '<span></span>'}
          ${step < 5 ? `<button id="next-btn" type="button" class="btn btn-primary">Next</button>` : `<button id="save-card-btn" type="button" class="btn btn-primary" ${(!schemaCheck.valid || !lint.ok) ? 'disabled' : ''}>Save Decision Card</button>`}
        </div>
      </section>
    `;

    bindStepEvents();
  }

  function syncCurrentStep() {
    if (step === 1) {
      draft.situation.domain = container.querySelector('#c-domain').value;
      draft.situation.goal = container.querySelector('#c-goal').value.trim();
      draft.decidedAt = container.querySelector('#c-decided').value || draft.decidedAt;
    } else if (step === 2) {
      draft.situation.ageRange = container.querySelector('#c-age').value;
      draft.situation.region.country = container.querySelector('#c-country').value.toUpperCase() || 'IN';
      draft.situation.region.type = container.querySelector('#c-region').value;
      draft.situation.budgetRange = container.querySelector('#c-budget').value;
    } else if (step === 3) {
      container.querySelectorAll('.opt-input').forEach((inp) => {
        draft.options[Number(inp.dataset.idx)].label = inp.value.trim();
      });
    } else if (step === 4) {
      draft.chosenOptionId = container.querySelector('#c-chosen').value;
      draft.confidenceAtDecision = Number(container.querySelector('#c-conf').value);
      draft.reasoning = [{
        tag: container.querySelector('#c-reason-tag').value,
        text: container.querySelector('#c-reason-text').value.trim()
      }];
    } else if (step === 5) {
      draft.visibility = container.querySelector('#c-vis').value;
    }
  }

  function bindStepEvents() {
    container.querySelectorAll('.tpl-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tpl = STARTER_TEMPLATES[Number(btn.dataset.tpl)];
        draft.situation.domain = tpl.domain;
        draft.situation.goal = tpl.goal;
        draft.options = tpl.options.map((label, i) => ({ id: `o${i + 1}`, label }));
        render();
      });
    });

    const aiBtn = container.querySelector('#ai-draft-btn');
    if (aiBtn) {
      aiBtn.addEventListener('click', async () => {
        const story = container.querySelector('#ai-story').value;
        const proposed = await draftCardFromStory(story);
        draft.situation.domain = proposed.domain;
        draft.situation.goal = proposed.goal;
        draft.situation.constraints = proposed.constraints;
        if (proposed.options.some((o) => o.label)) draft.options = proposed.options;
        if (proposed.reasoning.length) draft.reasoning = proposed.reasoning;
        render();
      });
    }

    container.querySelectorAll('#c-constraints .tag-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const tag = btn.dataset.tag;
        const list = draft.situation.constraints;
        const idx = list.indexOf(tag);
        if (idx >= 0) list.splice(idx, 1);
        else if (list.length < 5) list.push(tag);
        render();
      });
    });

    const addOpt = container.querySelector('#add-opt-btn');
    if (addOpt) {
      addOpt.addEventListener('click', () => {
        syncCurrentStep();
        draft.options.push({ id: `o${draft.options.length + 1}`, label: '' });
        render();
      });
    }

    container.querySelectorAll('.rm-opt').forEach((btn) => {
      btn.addEventListener('click', () => {
        syncCurrentStep();
        draft.options.splice(Number(btn.dataset.idx), 1);
        render();
      });
    });

    const confRange = container.querySelector('#c-conf');
    if (confRange) {
      confRange.addEventListener('input', () => {
        container.querySelector('#conf-val').textContent = confRange.value;
      });
    }

    const visSelect = container.querySelector('#c-vis');
    if (visSelect) {
      visSelect.addEventListener('change', () => {
        draft.visibility = visSelect.value;
        render();
      });
    }

    const prevBtn = container.querySelector('#prev-btn');
    if (prevBtn) prevBtn.addEventListener('click', () => { syncCurrentStep(); step--; render(); });

    const nextBtn = container.querySelector('#next-btn');
    if (nextBtn) nextBtn.addEventListener('click', () => { syncCurrentStep(); step++; render(); });

    const saveBtn = container.querySelector('#save-card-btn');
    if (saveBtn) {
      saveBtn.addEventListener('click', async () => {
        syncCurrentStep();
        await saveCard(draft);
        await onCardsChanged();
        navigate('card', { id: draft.id });
      });
    }
  }

  render();
}
