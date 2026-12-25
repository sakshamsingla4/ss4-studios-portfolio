/**
 * LIFEFORK Editable User Profile & Account View
 * Lets users edit their local alias and default situation bands (age, region, budget, constraints)
 * while keeping public Decision Cards strictly anonymous (PR-1, PR-5).
 */
import { CONFIG } from '../config.js';
import { getAuthSession, isAdmin, signOut } from '../auth.js';
import { getOrCreateOwnerKey, exportAll, getUserProfile, saveUserProfile } from '../storage.js';
import { esc, downloadFile } from '../ui-helpers.js';

export async function renderProfileView(container, { cards, navigate, onAuthChanged }) {
  const session = getAuthSession();
  const ownerHash = session?.opaqueOwnerHash || 'default';
  const ownerKey = await getOrCreateOwnerKey();
  const profile = getUserProfile(ownerHash);

  const personal = cards.filter((c) => !c.isSample);
  const publicCount = personal.filter((c) => c.visibility === 'public' && c.status === 'active').length;
  const privateCount = personal.filter((c) => c.visibility === 'private' && c.status === 'active').length;
  const withdrawnCount = personal.filter((c) => c.status === 'withdrawn').length;
  const outcomesCount = personal.reduce((acc, c) => acc + (c.outcomes?.length || 0), 0);

  const selectedConstraints = new Set(profile.constraints || []);

  container.innerHTML = `
    <section class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
        <h2>User Profile &amp; Account</h2>
        <span class="chip chip-good">Signed in (${esc(session?.provider || 'google')})</span>
      </div>

      <div class="notice" style="margin-top:0.75rem;">
        <strong>Privacy Guarantee:</strong> Your profile alias, Google name, and email stay private and are <strong>never</strong> written into public Decision Cards.
      </div>

      <div class="panel panel-elevated">
        <p style="margin:0.25rem 0;"><strong>Anonymous Owner Hash:</strong> <code>${esc(ownerHash)}</code></p>
        <p style="margin:0.25rem 0;"><strong>Local Device Key:</strong> <code>${esc(ownerKey)}</code></p>
        <p style="margin:0.25rem 0;color:var(--text-muted);font-size:0.85rem;">Session started: ${esc(session?.signedInAt || 'N/A')}</p>
      </div>

      <h3>Edit Profile &amp; Default Situation</h3>
      <form id="profile-form">
        <div class="field">
          <label for="p-alias">Display Alias (private, shown only to you)</label>
          <input id="p-alias" class="input" maxlength="40" value="${esc(profile.alias || '')}" placeholder="e.g., Builder_01" />
        </div>

        <div class="diff-grid">
          <div class="field">
            <label for="p-domain">Default Domain</label>
            <select id="p-domain" class="select">
              ${CONFIG.domains.map((d) => `<option value="${d}" ${profile.defaultDomain === d ? 'selected' : ''}>${d}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label for="p-age">Age Range (band only)</label>
            <select id="p-age" class="select">
              ${CONFIG.ageRanges.map((a) => `<option value="${a}" ${profile.ageRange === a ? 'selected' : ''}>${a}</option>`).join('')}
            </select>
          </div>
        </div>

        <div class="diff-grid">
          <div class="field">
            <label for="p-country">Country (2-letter code)</label>
            <input id="p-country" class="input" maxlength="2" value="${esc(profile.country || 'IN')}" />
          </div>
          <div class="field">
            <label for="p-region">Region Type</label>
            <select id="p-region" class="select">
              ${CONFIG.regionTypes.map((r) => `<option value="${r}" ${profile.regionType === r ? 'selected' : ''}>${r}</option>`).join('')}
            </select>
          </div>
        </div>

        <div class="diff-grid">
          <div class="field">
            <label for="p-budget">Default Budget Range</label>
            <select id="p-budget" class="select">
              ${CONFIG.budgetRanges.map((b) => `<option value="${b}" ${profile.budgetRange === b ? 'selected' : ''}>${b}</option>`).join('')}
            </select>
          </div>
          <div class="field">
            <label for="p-vis">Default Card Visibility</label>
            <select id="p-vis" class="select">
              <option value="private" ${profile.defaultVisibility === 'private' ? 'selected' : ''}>Private</option>
              <option value="public" ${profile.defaultVisibility === 'public' ? 'selected' : ''}>Public</option>
            </select>
          </div>
        </div>

        <div class="field">
          <label>Default Constraints (max 5)</label>
          <div class="chips" id="p-constraints">
            ${CONFIG.constraintTags.map((tag) => `<button type="button" class="tag-btn" data-tag="${tag}" aria-pressed="${selectedConstraints.has(tag)}">${tag}</button>`).join('')}
          </div>
        </div>

        <div id="profile-save-msg"></div>
        <button type="submit" class="btn btn-primary" style="width:100%;">Save Profile</button>
      </form>
    </section>

    <section class="panel">
      <h3>Your Decision Activity</h3>
      <div class="chips" style="margin-bottom:1rem;">
        <span class="chip chip-primary">Personal Cards: ${personal.length}</span>
        <span class="chip">Public: ${publicCount}</span>
        <span class="chip">Private: ${privateCount}</span>
        <span class="chip chip-good">Outcomes Recorded: ${outcomesCount}</span>
        <span class="chip chip-bad">Withdrawn: ${withdrawnCount}</span>
      </div>

      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        <button id="prof-my-cards" type="button" class="btn btn-sm">Manage My Cards</button>
        <button id="prof-export" type="button" class="btn btn-sm">Export JSON Backup</button>
        ${isAdmin() ? `<button id="prof-admin" type="button" class="btn btn-secondary btn-sm">Open Admin Panel</button>` : ''}
        <button id="prof-signout" type="button" class="btn btn-danger btn-sm">Sign out</button>
      </div>
    </section>
  `;

  container.querySelectorAll('#p-constraints .tag-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const tag = btn.dataset.tag;
      if (selectedConstraints.has(tag)) {
        selectedConstraints.delete(tag);
        btn.setAttribute('aria-pressed', 'false');
      } else if (selectedConstraints.size < 5) {
        selectedConstraints.add(tag);
        btn.setAttribute('aria-pressed', 'true');
      }
    });
  });

  container.querySelector('#profile-form').addEventListener('submit', (e) => {
    e.preventDefault();
    const updated = {
      alias: container.querySelector('#p-alias').value.trim(),
      defaultDomain: container.querySelector('#p-domain').value,
      ageRange: container.querySelector('#p-age').value,
      country: (container.querySelector('#p-country').value || 'IN').toUpperCase(),
      regionType: container.querySelector('#p-region').value,
      budgetRange: container.querySelector('#p-budget').value,
      defaultVisibility: container.querySelector('#p-vis').value,
      constraints: Array.from(selectedConstraints)
    };
    saveUserProfile(ownerHash, updated);
    container.querySelector('#profile-save-msg').innerHTML = `<div class="notice notice-good">Profile saved.</div>`;
  });

  container.querySelector('#prof-my-cards').addEventListener('click', () => navigate('my-cards'));
  container.querySelector('#prof-admin')?.addEventListener('click', () => navigate('admin'));
  container.querySelector('#prof-export').addEventListener('click', async () => {
    const json = await exportAll({ includeSamples: false });
    downloadFile(`lifefork-backup-${new Date().toISOString().slice(0, 10)}.json`, json);
  });
  container.querySelector('#prof-signout').addEventListener('click', () => {
    signOut();
    onAuthChanged();
  });
}
