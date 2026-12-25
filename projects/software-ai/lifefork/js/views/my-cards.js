/**
 * LIFEFORK My Cards Screen (Visibility, Withdraw, Export/Import, Owner Key Backup, Publish)
 */
import { saveCard, exportAll, importCards, getOrCreateOwnerKey } from '../storage.js';
import { submitPublicCard } from '../registry.js';
import { esc, downloadFile } from '../ui-helpers.js';

export async function renderMyCardsView(container, { cards, onCardsChanged, navigate }) {
  const ownerKey = await getOrCreateOwnerKey();
  const personalCards = cards.filter((c) => !c.isSample);

  container.innerHTML = `
    <section class="panel">
      <h2>My Cards &amp; Ownership</h2>
      <p style="color:var(--text-muted);">
        Your local ownership key: <code>${esc(ownerKey)}</code>. Export a JSON backup so you never lose access to your cards.
      </p>
      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.5rem;">
        <button id="export-btn" type="button" class="btn btn-primary btn-sm">Export My Cards (JSON)</button>
        <label class="btn btn-sm" style="cursor:pointer;">
          Import Cards (JSON)
          <input id="import-input" type="file" accept=".json,application/json" style="display:none;" />
        </label>
      </div>
      <div id="import-status"></div>
    </section>

    <section class="panel">
      <h3>Personal Cards (${personalCards.length})</h3>
      ${personalCards.length === 0 ? '<p style="color:var(--text-muted);">You have not created or forked any cards yet.</p>' : `
        <div class="card-grid">
          ${personalCards.map((c) => `
            <article class="decision-card">
              <div class="chips">
                <span class="chip chip-primary">${esc(c.id)}</span>
                <span class="chip">${esc(c.visibility)}</span>
                <span class="chip ${c.status === 'withdrawn' ? 'chip-bad' : 'chip-good'}">${esc(c.status)}</span>
              </div>
              <p style="font-weight:600;margin:0.4rem 0;">${esc(c.situation.goal)}</p>
              <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
                <button class="btn btn-sm" data-open="${esc(c.id)}">Open</button>
                <button class="btn btn-sm" data-toggle-vis="${esc(c.id)}">Make ${c.visibility === 'private' ? 'Public' : 'Private'}</button>
                ${c.visibility === 'public' && c.status === 'active' ? `<button class="btn btn-secondary btn-sm" data-publish="${esc(c.id)}">Publish to Registry</button>` : ''}
                ${c.status === 'active' ? `<button class="btn btn-danger btn-sm" data-withdraw="${esc(c.id)}">Withdraw</button>` : ''}
              </div>
            </article>
          `).join('')}
        </div>
      `}
    </section>
  `;

  container.querySelector('#export-btn').addEventListener('click', async () => {
    const json = await exportAll({ includeSamples: false });
    downloadFile(`lifefork-backup-${new Date().toISOString().slice(0, 10)}.json`, json);
  });

  container.querySelector('#import-input').addEventListener('change', async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    const res = await importCards(text);
    const statusEl = container.querySelector('#import-status');
    if (res.errors.length) {
      statusEl.innerHTML = `<div class="notice notice-bad">Imported ${res.imported} card(s). Errors:<br>${res.errors.map((er) => `${esc(er.id)}: ${er.errors.map((x) => esc(x.message)).join(', ')}`).join('<br>')}</div>`;
    } else {
      statusEl.innerHTML = `<div class="notice notice-good">Successfully imported ${res.imported} card(s).</div>`;
    }
    await onCardsChanged();
  });

  container.querySelectorAll('[data-open]').forEach((b) => b.addEventListener('click', () => navigate('card', { id: b.dataset.open })));

  container.querySelectorAll('[data-toggle-vis]').forEach((b) => b.addEventListener('click', async () => {
    const card = cards.find((c) => c.id === b.dataset.toggleVis);
    if (!card) return;
    card.visibility = card.visibility === 'private' ? 'public' : 'private';
    await saveCard(card);
    await onCardsChanged();
    renderMyCardsView(container, { cards: await onCardsChanged(), onCardsChanged, navigate });
  }));

  container.querySelectorAll('[data-withdraw]').forEach((b) => b.addEventListener('click', async () => {
    const card = cards.find((c) => c.id === b.dataset.withdraw);
    if (!card) return;
    card.status = 'withdrawn';
    await saveCard(card);
    const updated = await onCardsChanged();
    renderMyCardsView(container, { cards: updated, onCardsChanged, navigate });
  }));

  container.querySelectorAll('[data-publish]').forEach((b) => b.addEventListener('click', async () => {
    const card = cards.find((c) => c.id === b.dataset.publish);
    if (!card) return;
    if (!confirm('Confirm you are 18+ and want to submit this anonymized card to the public LIFEFORK registry?')) return;
    const res = await submitPublicCard(card);
    if (res.ok && res.mode === 'github-issue') {
      window.open(res.issueUrl, '_blank', 'noopener');
    } else if (res.ok) {
      alert(`Submitted (${res.mode}).`);
    } else {
      alert('Submission blocked by schema or privacy lint. Check your card fields.');
    }
  }));
}
