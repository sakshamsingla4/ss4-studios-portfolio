/**
 * LIFEFORK Admin & Curator Panel
 * Provides network health KPIs, all-cards search/filter, moderation actions (Flag/Restore/Withdraw),
 * and public dataset export.
 */
import { CONFIG } from '../config.js';
import { isAdmin } from '../auth.js';
import { saveCard } from '../storage.js';
import { esc, downloadFile } from '../ui-helpers.js';

export function renderModerationView(container, { cards, onCardsChanged, navigate }) {
  if (!isAdmin()) {
    container.innerHTML = `
      <section class="panel" style="max-width:480px;margin:1.5rem auto;">
        <h2>Admin Access Restricted</h2>
        <div class="notice notice-bad">
          The Admin Panel can only be unlocked by signing in with an authorized admin Gmail account.
        </div>
        <p style="color:var(--text-muted);font-size:0.85rem;">
          Add your admin Gmail to <code>CONFIG.admin.adminEmails</code> in <code>js/config.js</code>, then sign in with that Google account.
        </p>
        <button id="back-to-explore" type="button" class="btn btn-primary btn-sm">Back to Explore</button>
      </section>
    `;
    container.querySelector('#back-to-explore').addEventListener('click', () => navigate('explore'));
    return;
  }

  let statusFilter = 'all';
  let domainFilter = 'all';
  let searchQuery = '';

  function render() {
    const active = cards.filter((c) => c.status === 'active');
    const flagged = cards.filter((c) => c.status === 'flagged');
    const withdrawn = cards.filter((c) => c.status === 'withdrawn');
    const publicActive = active.filter((c) => c.visibility === 'public');
    const unreported = active.filter((c) => !c.outcomes || c.outcomes.length === 0);

    const filtered = cards.filter((c) => {
      if (statusFilter !== 'all' && c.status !== statusFilter) return false;
      if (domainFilter !== 'all' && c.situation?.domain !== domainFilter) return false;
      if (searchQuery) {
        const hay = `${c.id} ${c.situation?.goal || ''}`.toLowerCase();
        if (!hay.includes(searchQuery.toLowerCase())) return false;
      }
      return true;
    });

    container.innerHTML = `
      <section class="panel">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
          <h2>Admin &amp; Curator Panel</h2>
          <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
            <button id="adm-bias" type="button" class="btn btn-sm">Bias Report</button>
            <button id="adm-export-public" type="button" class="btn btn-primary btn-sm">Export Public JSON</button>
          </div>
        </div>

        <div class="chips" style="margin:0.75rem 0 1rem;">
          <span class="chip chip-primary">Total Cards: ${cards.length}</span>
          <span class="chip chip-good">Public Active: ${publicActive.length}</span>
          <span class="chip chip-warn">Flagged: ${flagged.length}</span>
          <span class="chip chip-bad">Withdrawn: ${withdrawn.length}</span>
          <span class="chip">Unreported Outcomes: ${unreported.length}</span>
        </div>

        <div class="diff-grid" style="margin-bottom:0.8rem;">
          <div class="field" style="margin-bottom:0;">
            <label for="adm-search">Search ID or Goal</label>
            <input id="adm-search" class="input" value="${esc(searchQuery)}" placeholder="e.g., lf-2026 or tech" />
          </div>
          <div style="display:flex;gap:0.5rem;">
            <div class="field" style="flex:1;margin-bottom:0;">
              <label for="adm-status">Status</label>
              <select id="adm-status" class="select">
                <option value="all" ${statusFilter === 'all' ? 'selected' : ''}>All</option>
                <option value="active" ${statusFilter === 'active' ? 'selected' : ''}>Active</option>
                <option value="flagged" ${statusFilter === 'flagged' ? 'selected' : ''}>Flagged</option>
                <option value="withdrawn" ${statusFilter === 'withdrawn' ? 'selected' : ''}>Withdrawn</option>
              </select>
            </div>
            <div class="field" style="flex:1;margin-bottom:0;">
              <label for="adm-domain">Domain</label>
              <select id="adm-domain" class="select">
                <option value="all">All</option>
                ${CONFIG.domains.map((d) => `<option value="${d}" ${domainFilter === d ? 'selected' : ''}>${d}</option>`).join('')}
              </select>
            </div>
          </div>
        </div>

        <p style="font-size:0.85rem;color:var(--text-muted);">
          Showing ${filtered.length} of ${cards.length} card(s). Registry repo: <code>${esc(CONFIG.registry.githubRepo)}</code>
        </p>

        <div class="card-grid">
          ${filtered.map((c) => `
            <article class="decision-card">
              <div class="chips" style="margin-bottom:0.35rem;">
                <span class="chip chip-primary">${esc(c.id)}</span>
                <span class="chip">${esc(c.situation?.domain)}</span>
                <span class="chip">${esc(c.visibility)}</span>
                <span class="chip ${c.status === 'active' ? 'chip-good' : c.status === 'flagged' ? 'chip-warn' : 'chip-bad'}">${esc(c.status)}</span>
                ${c.isSample ? '<span class="chip chip-secondary">sample</span>' : ''}
              </div>
              <p style="margin:0.3rem 0;font-weight:600;">${esc(c.situation?.goal)}</p>
              <div style="display:flex;gap:0.4rem;flex-wrap:wrap;margin-top:0.5rem;">
                <button class="btn btn-sm" data-open="${esc(c.id)}">Inspect</button>
                ${c.status !== 'active' ? `<button class="btn btn-sm btn-primary" data-set-status="active" data-id="${esc(c.id)}">Restore Active</button>` : ''}
                ${c.status !== 'flagged' ? `<button class="btn btn-sm btn-secondary" data-set-status="flagged" data-id="${esc(c.id)}">Flag</button>` : ''}
                ${c.status !== 'withdrawn' ? `<button class="btn btn-sm btn-danger" data-set-status="withdrawn" data-id="${esc(c.id)}">Withdraw</button>` : ''}
              </div>
            </article>
          `).join('')}
        </div>
      </section>
    `;

    container.querySelector('#adm-bias').addEventListener('click', () => navigate('bias-report'));
    container.querySelector('#adm-export-public').addEventListener('click', () => {
      downloadFile('lifefork-public-registry.json', JSON.stringify(publicActive, null, 2));
    });

    container.querySelector('#adm-search').addEventListener('input', (e) => {
      searchQuery = e.target.value;
      render();
    });
    container.querySelector('#adm-status').addEventListener('change', (e) => {
      statusFilter = e.target.value;
      render();
    });
    container.querySelector('#adm-domain').addEventListener('change', (e) => {
      domainFilter = e.target.value;
      render();
    });

    container.querySelectorAll('[data-open]').forEach((b) => {
      b.addEventListener('click', () => navigate('card', { id: b.dataset.open }));
    });
    container.querySelectorAll('[data-set-status]').forEach((b) => {
      b.addEventListener('click', async () => {
        const card = cards.find((x) => x.id === b.dataset.id);
        if (!card) return;
        card.status = b.dataset.setStatus;
        await saveCard(card);
        cards = await onCardsChanged();
        render();
      });
    });
  }

  render();
}
