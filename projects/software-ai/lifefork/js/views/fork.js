/**
 * LIFEFORK Fork Screen (Side-by-Side Parent vs New Diff Editor)
 */
import { CONFIG } from '../config.js';
import { generateCardId, validateCard } from '../schema.js';
import { lintCard } from '../privacy-lint.js';
import { saveCard } from '../storage.js';
import { esc } from '../ui-helpers.js';

export function computeForkDiff(parent, child) {
  const diffs = [];
  const compare = (field, a, b) => {
    if (JSON.stringify(a) !== JSON.stringify(b)) {
      diffs.push({ field, parentValue: a, newValue: b });
    }
  };
  compare('situation.ageRange', parent.situation.ageRange, child.situation.ageRange);
  compare('situation.region.type', parent.situation.region?.type, child.situation.region?.type);
  compare('situation.budgetRange', parent.situation.budgetRange, child.situation.budgetRange);
  compare('situation.goal', parent.situation.goal, child.situation.goal);
  compare('situation.constraints', parent.situation.constraints || [], child.situation.constraints || []);
  compare('chosenOptionId', parent.chosenOptionId, child.chosenOptionId);
  return diffs;
}

export function renderForkView(container, { cardId, cards, onCardsChanged, navigate }) {
  const parent = cards.find((c) => c.id === cardId);
  if (!parent) {
    container.innerHTML = `<div class="panel"><p>Parent card not found.</p></div>`;
    return;
  }

  const child = structuredClone(parent);
  delete child.isSample;
  child.id = generateCardId(cards.map((c) => c.id));
  child.parentId = parent.id;
  child.visibility = 'private';
  child.createdAt = new Date().toISOString().slice(0, 7);
  child.decidedAt = new Date().toISOString().slice(0, 7);
  child.outcomes = [];

  function render() {
    child.forkDiff = computeForkDiff(parent, child);
    const lint = lintCard(child);
    const check = validateCard(child);

    container.innerHTML = `
      <section class="panel">
        <h2>Forking ${esc(parent.id)} → ${esc(child.id)}</h2>
        <p style="color:var(--text-muted);">Change only what differs for your situation. Differences are highlighted.</p>

        <div class="diff-grid">
          <div class="panel panel-elevated">
            <h4>Parent (${esc(parent.id)})</h4>
            <p><strong>Goal:</strong> ${esc(parent.situation.goal)}</p>
            <p><strong>Age:</strong> ${esc(parent.situation.ageRange)}</p>
            <p><strong>Region:</strong> ${esc(parent.situation.region?.type)}</p>
            <p><strong>Budget:</strong> ${esc(parent.situation.budgetRange || 'N/A')}</p>
            <p><strong>Chosen:</strong> ${esc(parent.options.find((o) => o.id === parent.chosenOptionId)?.label)}</p>
          </div>

          <div class="panel panel-elevated">
            <h4>Your Fork (${esc(child.id)})</h4>
            <div class="field ${child.situation.goal !== parent.situation.goal ? 'diff-changed' : ''}">
              <label for="f-goal">Goal</label>
              <input id="f-goal" class="input" maxlength="140" value="${esc(child.situation.goal)}" />
            </div>
            <div class="field ${child.situation.ageRange !== parent.situation.ageRange ? 'diff-changed' : ''}">
              <label for="f-age">Age Range</label>
              <select id="f-age" class="select">
                ${CONFIG.ageRanges.map((a) => `<option value="${a}" ${child.situation.ageRange === a ? 'selected' : ''}>${a}</option>`).join('')}
              </select>
            </div>
            <div class="field ${child.situation.region.type !== parent.situation.region?.type ? 'diff-changed' : ''}">
              <label for="f-region">Region Type</label>
              <select id="f-region" class="select">
                ${CONFIG.regionTypes.map((r) => `<option value="${r}" ${child.situation.region.type === r ? 'selected' : ''}>${r}</option>`).join('')}
              </select>
            </div>
            <div class="field ${child.situation.budgetRange !== parent.situation.budgetRange ? 'diff-changed' : ''}">
              <label for="f-budget">Budget Range</label>
              <select id="f-budget" class="select">
                ${CONFIG.budgetRanges.map((b) => `<option value="${b}" ${child.situation.budgetRange === b ? 'selected' : ''}>${b}</option>`).join('')}
              </select>
            </div>
            <div class="field ${child.chosenOptionId !== parent.chosenOptionId ? 'diff-changed' : ''}">
              <label for="f-chosen">Chosen Option</label>
              <select id="f-chosen" class="select">
                ${child.options.map((o) => `<option value="${esc(o.id)}" ${child.chosenOptionId === o.id ? 'selected' : ''}>${esc(o.label)}</option>`).join('')}
              </select>
            </div>
          </div>
        </div>

        <div class="panel panel-elevated" style="margin-top:0.8rem;">
          <h4>Detected Differences (${child.forkDiff.length})</h4>
          ${child.forkDiff.length ? `<ul>${child.forkDiff.map((d) => `<li><code>${esc(d.field)}</code>: ${esc(JSON.stringify(d.parentValue))} → <strong>${esc(JSON.stringify(d.newValue))}</strong></li>`).join('')}</ul>` : '<p style="color:var(--text-muted);">No fields changed yet.</p>'}
        </div>

        ${!lint.ok ? `<div class="notice notice-bad">${lint.findings.map((f) => esc(f.message)).join('<br>')}</div>` : ''}
        ${!check.valid ? `<div class="notice notice-bad">${check.errors.map((e) => esc(e.message)).join('<br>')}</div>` : ''}

        <div style="display:flex;gap:0.5rem;margin-top:1rem;">
          <button id="cancel-fork" type="button" class="btn">Cancel</button>
          <button id="save-fork" type="button" class="btn btn-primary" ${(!check.valid || !lint.ok) ? 'disabled' : ''}>Save Forked Card</button>
        </div>
      </section>
    `;

    const sync = () => {
      child.situation.goal = container.querySelector('#f-goal').value.trim();
      child.situation.ageRange = container.querySelector('#f-age').value;
      child.situation.region.type = container.querySelector('#f-region').value;
      child.situation.budgetRange = container.querySelector('#f-budget').value;
      child.chosenOptionId = container.querySelector('#f-chosen').value;
    };

    ['#f-goal', '#f-age', '#f-region', '#f-budget', '#f-chosen'].forEach((sel) => {
      container.querySelector(sel).addEventListener('change', () => { sync(); render(); });
    });

    container.querySelector('#cancel-fork').addEventListener('click', () => navigate('card', { id: parent.id }));
    container.querySelector('#save-fork').addEventListener('click', async () => {
      sync();
      child.forkDiff = computeForkDiff(parent, child);
      await saveCard(child);
      await onCardsChanged();
      navigate('card', { id: child.id });
    });
  }

  render();
}
