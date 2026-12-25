/**
 * LIFEFORK Phase 5 Public Bias Report View
 * Displays response rates, share of low outcomes (<= 4), withdrawn cards, and sample sizes by domain.
 */
import { CONFIG } from '../config.js';
import { esc } from '../ui-helpers.js';

export function computeBiasReport(cards) {
  return CONFIG.domains.map((domain) => {
    const inDomain = cards.filter((c) => c.situation?.domain === domain);
    const active = inDomain.filter((c) => c.status === 'active');
    const withdrawn = inDomain.filter((c) => c.status === 'withdrawn').length;
    const withOutcomes = active.filter((c) => c.outcomes && c.outcomes.length > 0);
    const lowOutcomes = withOutcomes.filter((c) => {
      const latest = c.outcomes[c.outcomes.length - 1];
      return latest.satisfaction <= CONFIG.thresholds.lowOutcomeMax;
    });
    const responseRate = active.length ? Math.round((withOutcomes.length / active.length) * 100) : 0;
    const lowShare = withOutcomes.length ? Math.round((lowOutcomes.length / withOutcomes.length) * 100) : 0;

    return {
      domain,
      total: active.length,
      withOutcomes: withOutcomes.length,
      responseRate,
      lowOutcomeCount: lowOutcomes.length,
      lowShare,
      withdrawn
    };
  }).filter((row) => row.total > 0 || row.withdrawn > 0);
}

export function renderBiasReportView(container, { cards }) {
  const rows = computeBiasReport(cards);
  container.innerHTML = `
    <section class="panel">
      <h2>Public Bias Report</h2>
      <p style="color:var(--text-muted);">
        If nearly all outcomes are positive, the network is biased. We publish response rates, low-outcome shares (≤ 4/10), and withdrawals openly.
      </p>
      <div style="overflow-x:auto;">
        <table style="width:100%;border-collapse:collapse;font-size:0.9rem;">
          <thead>
            <tr style="border-bottom:1px solid var(--border);text-align:left;">
              <th style="padding:0.5rem;">Domain</th>
              <th style="padding:0.5rem;">Active</th>
              <th style="padding:0.5rem;">Reported</th>
              <th style="padding:0.5rem;">Response Rate</th>
              <th style="padding:0.5rem;">Low (≤4) Share</th>
              <th style="padding:0.5rem;">Withdrawn</th>
            </tr>
          </thead>
          <tbody>
            ${rows.map((r) => `
              <tr style="border-bottom:1px solid var(--border);">
                <td style="padding:0.5rem;"><strong>${esc(r.domain)}</strong></td>
                <td style="padding:0.5rem;">${r.total}</td>
                <td style="padding:0.5rem;">${r.withOutcomes}</td>
                <td style="padding:0.5rem;">${r.responseRate}%</td>
                <td style="padding:0.5rem;">${r.lowShare}% (${r.lowOutcomeCount})</td>
                <td style="padding:0.5rem;">${r.withdrawn}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    </section>
  `;
}
