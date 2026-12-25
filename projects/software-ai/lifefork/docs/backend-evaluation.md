# LIFEFORK Phase 5 — Free-Tier Backend Evaluation Report

This report compares free-tier backend options for one-tap card/outcome submissions and optional Google Sign-In (without requiring contributors to have a GitHub account).

| Option | Free Tier Limits | Google Auth Built-In | Privacy & Data Control | Key Risks |
| --- | --- | --- | --- | --- |
| **GitHub Static Registry (Current Default)** | Unlimited public repo + 2,000 Actions mins/mo | No (uses GitHub account) | Full transparency; git history | High friction for non-technical mobile users |
| **Supabase (Recommended if scaling)** | 500 MB Postgres, 50k MAUs, 5 GB bandwidth | Yes (Google OAuth) | Row-Level Security maps `auth.uid()` to opaque `owner_hash` | Project pauses after 7 days of inactivity on free tier |
| **Cloudflare Workers + D1** | 100k req/day, 5 GB D1 storage | Via Google Identity Services JWT verify | Edge-fast in India; zero cold-start | Requires custom REST endpoint & auth verification |
| **Firebase (Spark)** | 1 GB Firestore, 50k reads/day, Auth free | Yes (Google Sign-In) | Security rules isolate user keys | Vendor lock-in; harder SQL-style exports |

## Recommendation
Start with the **GitHub Static Registry** (`CONFIG.registry.mode = 'github-static'`) for Phases 1–3. When external contributor volume justifies one-tap mobile submissions and Google Sign-In, enable **Supabase** via `js/registry.js` (`CONFIG.registry.mode = 'backend'`) and `js/auth.js`, keeping `owner_hash` strictly separated from public card JSON.
