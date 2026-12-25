/**
 * LIFEFORK Method, Privacy, Terms & SS4 Studios About View
 */
export function renderMethodView(container, { cards }) {
  const withdrawnCount = cards.filter((c) => c.status === 'withdrawn').length;

  container.innerHTML = `
    <section class="panel">
      <h2>Method, Privacy &amp; Terms</h2>
      <div class="notice">
        LIFEFORK shows individual decision stories and outcome ranges. It is <strong>not</strong> medical, legal, financial, or career advice, and never proves that an option caused an outcome.
      </div>

      <h3>How Matching &amp; Ranges Work</h3>
      <ul>
        <li><strong>Domain Gate:</strong> Only cards from the same domain are compared.</li>
        <li><strong>Weighted Similarity:</strong> Domain (0.25), Goal text (0.20 via keywords or in-browser Transformers.js embeddings), Age band (0.15), Budget band (0.15), Region type (0.10), Constraints (0.10), and Option labels (0.05). Cards scoring below 0.35 are hidden.</li>
        <li><strong>Ranges &amp; Uncertainty:</strong> When 10+ outcomes exist, we compute a 1,000-resample 90% bootstrap confidence interval. Below 10, individual dots are shown with a small-sample warning.</li>
        <li><strong>Bias Controls:</strong> Every option shows how many due outcomes were reported, warns when fewer than 50% reported, and tracks withdrawn cards (currently <strong>${withdrawnCount}</strong>).</li>
      </ul>

      <h3>Privacy &amp; Data Protection (DPDP Act 2023)</h3>
      <ul>
        <li>No names, emails, phone numbers, exact ages, exact dates (YYYY-MM only), or exact amounts are stored in cards.</li>
        <li>Filters matching fewer than 3 cards hide individual cards to prevent re-identification.</li>
        <li>Default visibility is Private; private cards never leave your device unless you export or opt into multi-device sync.</li>
        <li>Optional Google Sign-In maps to an opaque server-side owner hash—your Google name/email is never written to any card.</li>
      </ul>

      <h3>About SS4 Studios</h3>
      <p style="color:var(--text-muted);">
        Built by <strong>SS4 Studios (Saksham)</strong> on a free, open static stack. Source and public registry run on GitHub Pages and GitHub Actions.
      </p>
    </section>
  `;
}
