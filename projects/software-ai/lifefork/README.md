# LIFEFORK — Git for Decisions (SS4 Studios)

Created by **SS4 Studios** and **Saksham**, Creator & Founder.

LIFEFORK is a free, open, mobile-first PWA for recording, forking, and comparing real-life decisions and their longitudinal outcomes (1 month, 1 year, 5 years).

## Running Locally
Because LIFEFORK uses standard ES modules, serve the folder over HTTP (no build step required):

```bash
npx serve .
# or
python -m http.server 8080
```

Then open `http://localhost:8080` (or `http://localhost:3000`).

## Running Automated Tests
Requires Node.js 20+:

```bash
node --test tests/*.test.mjs
```

You can also open `tests/test-sim.html` in the browser to run the 500-card simulation harness visually.

## Deploying to GitHub Pages (Phase 3)
1. Push this repository to GitHub (e.g., `ss4studios/lifefork`).
2. Update `CONFIG.registry.githubRepo` in `js/config.js` to your `<owner>/<repo>`.
3. In GitHub **Settings → Pages**, set Source to **Deploy from a branch** (`main`, `/ (root)`).
4. Public card submissions via pre-filled GitHub Issues or PRs in `/cards/` are automatically validated by `.github/workflows/validate-submission.yml`, which rebuilds `index.json` and `/api/v1/`.

## Optional Backend & Google Sign-In
LIFEFORK runs 100% locally by default. To enable one-tap backend submissions and optional Google Sign-In (privacy-preserving via opaque owner hash), configure `CONFIG.registry.mode = 'backend'`, `CONFIG.registry.backendUrl`, and `CONFIG.auth.googleClientId` in `js/config.js`.

## Phase 1–5 Gate Checklist
- [ ] New tester creates a valid card in under 3 minutes (5/5 testers).
- [ ] Forking stores exact `forkDiff` against parent.
- [ ] Export and import restore all cards; invalid files report exact field errors.
- [ ] Explore hides scores `< 0.35`, suppresses individual cards when `< 3` match, and warns when `< 10` or `< 30`.
- [ ] 500-card simulation achieves `>= 85%` 90% CI coverage of the true mean.
- [ ] Privacy lint rejects emails, phone numbers, URLs, exact dates, and self-harm triggers.
