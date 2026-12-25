/**
 * LIFEFORK Card Detail View (with Family Tree SVG & Fork Action)
 */
import { renderFamilyTreeSVG } from '../family-tree.js';
import { buildCheckpointsForCard, generateICSForCard } from '../reminders.js';
import { esc, optionLabel, downloadFile } from '../ui-helpers.js';

export function renderCardView(container, { cardId, cards, navigate }) {
  const card = cards.find((c) => c.id === cardId);
  if (!card) {
    container.innerHTML = `<div class="panel"><p>Card not found.</p><button class="btn" id="back-explore">Back to Explore</button></div>`;
    container.querySelector('#back-explore').addEventListener('click', () => navigate('explore'));
    return;
  }

  const checkpoints = buildCheckpointsForCard(card);

  container.innerHTML = `
    <section class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
        <span class="chip chip-primary">${esc(card.id)}</span>
        <div class="chips">
          <span class="chip">${esc(card.situation.domain)}</span>
          <span class="chip">${esc(card.visibility)}</span>
          ${card.isSample ? '<span class="chip chip-secondary">sample</span>' : ''}
        </div>
      </div>

      <h2 style="margin-top:0.75rem;">${esc(card.situation.goal)}</h2>

      <div class="chips" style="margin-bottom:0.8rem;">
        <span class="chip">Age: ${esc(card.situation.ageRange)}</span>
        <span class="chip">Region: ${esc(card.situation.region?.country)} · ${esc(card.situation.region?.type)}</span>
        ${card.situation.budgetRange ? `<span class="chip">Budget: ${esc(card.situation.budgetRange)}</span>` : ''}
        ${(card.situation.constraints || []).map((c) => `<span class="chip">${esc(c)}</span>`).join('')}
      </div>

      <h3>Options Considered</h3>
      <ul>
        ${card.options.map((o) => `
          <li>
            ${o.id === card.chosenOptionId ? `<strong style="color:var(--primary);">${esc(o.label)} (Chosen)</strong>` : esc(o.label)}
          </li>
        `).join('')}
      </ul>

      <h3>Reasoning</h3>
      <ul>
        ${card.reasoning.map((r) => `<li><span class="chip">${esc(r.tag)}</span> ${esc(r.text || '')}</li>`).join('')}
      </ul>

      ${card.forkDiff?.length ? `
        <h3>Differences from Parent (${esc(card.parentId)})</h3>
        <ul>
          ${card.forkDiff.map((d) => `<li><code>${esc(d.field)}</code>: ${esc(JSON.stringify(d.parentValue))} → <strong>${esc(JSON.stringify(d.newValue))}</strong></li>`).join('')}
        </ul>
      ` : ''}

      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-top:1rem;">
        <button id="fork-this-btn" type="button" class="btn btn-secondary">Fork This Card</button>
        <button id="ics-btn" type="button" class="btn">Download .ics Reminders</button>
      </div>
    </section>

    <section class="panel">
      <h3>Decision Graph (Family Tree)</h3>
      ${renderFamilyTreeSVG(card, cards)}
    </section>

    <section class="panel">
      <h3>Outcome Timeline</h3>
      <div class="chips" style="margin-bottom:0.6rem;">
        ${checkpoints.map((cp) => `<span class="chip ${cp.done ? 'chip-good' : ''}">${cp.checkpoint} (${cp.dueAt}) ${cp.done ? '✓' : '·'}</span>`).join('')}
      </div>
      ${card.outcomes?.length ? card.outcomes.map((o) => `
        <div class="panel panel-elevated" style="margin-bottom:0.5rem;">
          <div class="chips">
            <span class="chip chip-primary">${esc(o.checkpoint)}</span>
            <span class="chip">Satisfaction: ${o.satisfaction}/10</span>
            <span class="chip">Goal reached: ${esc(o.goalReached)}</span>
            <span class="chip">Choose again: ${esc(o.wouldChooseAgain)}</span>
          </div>
          ${o.note ? `<p style="margin:0.4rem 0 0;">${esc(o.note)}</p>` : ''}
        </div>
      `).join('') : '<p style="color:var(--text-muted);">No outcomes recorded yet.</p>'}
    </section>
  `;

  container.querySelector('#fork-this-btn').addEventListener('click', () => navigate('fork', { id: card.id }));
  container.querySelector('#ics-btn').addEventListener('click', () => {
    downloadFile(`${card.id}-reminders.ics`, generateICSForCard(card), 'text/calendar');
  });
  container.querySelectorAll('.tree-node').forEach((node) => {
    node.addEventListener('click', () => navigate('card', { id: node.dataset.cardId }));
  });
}
