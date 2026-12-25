/**
 * LIFEFORK Outcomes Screen (Checkpoints 1m, 1y, 5y + Neutral Outcome Form)
 */
import { buildCheckpointsForCard, requestNotificationPermission } from '../reminders.js';
import { saveCard } from '../storage.js';
import { lintText } from '../privacy-lint.js';
import { esc } from '../ui-helpers.js';

export function renderOutcomesView(container, { cards, onCardsChanged, navigate }) {
  const nowYM = new Date().toISOString().slice(0, 7);
  const myActiveCards = cards.filter((c) => !c.isSample && c.status === 'active');

  const dueItems = [];
  for (const card of myActiveCards) {
    const cps = buildCheckpointsForCard(card);
    const nextDue = cps.find((cp) => !cp.done && cp.dueAt <= nowYM);
    const nextUpcoming = cps.find((cp) => !cp.done);
    if (nextDue) dueItems.push({ card, checkpoint: nextDue, overdue: nextDue.dueAt < nowYM });
    else if (nextUpcoming) dueItems.push({ card, checkpoint: nextUpcoming, overdue: false, upcoming: true });
  }

  container.innerHTML = `
    <section class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
        <h2>Outcome Check-ins</h2>
        <button id="enable-notif-btn" type="button" class="btn btn-sm">Enable Browser Reminders</button>
      </div>
      <p style="color:var(--text-muted);">
        Recording disappointing outcomes is just as valuable as recording wins. Honest updates prevent survivorship bias.
      </p>

      ${dueItems.length === 0 ? `
        <div class="notice">No personal cards have pending checkpoints yet. Create a card first to track its 1-month, 1-year, and 5-year outcomes.</div>
      ` : `
        <div class="card-grid">
          ${dueItems.map(({ card, checkpoint, overdue, upcoming }) => `
            <article class="decision-card">
              <div class="chips">
                <span class="chip chip-primary">${esc(card.id)}</span>
                <span class="chip ${overdue ? 'chip-warn' : upcoming ? '' : 'chip-good'}">
                  ${esc(checkpoint.label)} (${esc(checkpoint.dueAt)}) ${overdue ? '· Overdue' : upcoming ? '· Upcoming' : '· Due now'}
                </span>
              </div>
              <p style="font-weight:600;margin:0.5rem 0;">${esc(card.situation.goal)}</p>

              <form class="outcome-form" data-card-id="${esc(card.id)}" data-cp="${esc(checkpoint.checkpoint)}" data-due="${esc(checkpoint.dueAt)}">
                <div class="field">
                  <label>Satisfaction so far (1 = very dissatisfied, 10 = very satisfied)</label>
                  <input name="satisfaction" type="range" min="1" max="10" value="5" style="width:100%;" />
                </div>
                <div class="diff-grid">
                  <div class="field">
                    <label>Did this reach your goal?</label>
                    <select name="goalReached" class="select">
                      <option value="yes">Yes</option>
                      <option value="partly" selected>Partly</option>
                      <option value="no">No</option>
                    </select>
                  </div>
                  <div class="field">
                    <label>Knowing what you know now, would you choose the same?</label>
                    <select name="wouldChooseAgain" class="select">
                      <option value="yes">Yes</option>
                      <option value="unsure" selected>Unsure</option>
                      <option value="no">No</option>
                    </select>
                  </div>
                </div>
                <div class="field">
                  <label>Short note (optional, no names or numbers)</label>
                  <input name="note" class="input" maxlength="200" placeholder="What happened since you decided?" />
                </div>
                <button type="submit" class="btn btn-primary btn-sm">Save Outcome</button>
              </form>
            </article>
          `).join('')}
        </div>
      `}
    </section>
  `;

  container.querySelector('#enable-notif-btn').addEventListener('click', async () => {
    const res = await requestNotificationPermission();
    alert(`Notification permission: ${res}`);
  });

  container.querySelectorAll('.outcome-form').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const cardId = form.dataset.cardId;
      const card = cards.find((c) => c.id === cardId);
      if (!card) return;

      const note = form.note.value.trim();
      const findings = lintText(note, 'outcome.note');
      if (findings.some((f) => f.severity === 'error')) {
        alert(findings.map((f) => f.message).join('\n'));
        return;
      }

      card.outcomes.push({
        checkpoint: form.dataset.cp,
        dueAt: form.dataset.due,
        recordedAt: nowYM,
        satisfaction: Number(form.satisfaction.value),
        goalReached: form.goalReached.value,
        wouldChooseAgain: form.wouldChooseAgain.value,
        note
      });

      await saveCard(card);
      await onCardsChanged();
      navigate('card', { id: card.id });
    });
  });
}
