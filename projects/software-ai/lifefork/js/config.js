/**
 * LIFEFORK Central Configuration
 * Single source of truth for matching weights, thresholds, schema enums, and optional integrations.
 */
export const CONFIG = {
  appVersion: '1.0.0',
  schemaVersion: '1.0',

  // Matching weights (must sum to 1.0)
  weights: {
    domain: 0.25,
    goal: 0.20,
    ageRange: 0.15,
    budgetRange: 0.15,
    regionType: 0.10,
    constraints: 0.10,
    options: 0.05
  },

  // Statistical & privacy thresholds
  thresholds: {
    minScore: 0.35,
    minGroupVisibility: 3,      // PR-8: hide individual cards if filter matches < 3
    smallSample: 10,            // FR-E3: < 10 shows dots + small-sample warning
    lowConfidence: 30,          // FR-E3: < 30 shows low-confidence label
    bootstrapResamples: 1000,   // 90% bootstrap CI
    minReasonTagCount: 5,       // Section 8.3
    highOutcomeMin: 7,
    lowOutcomeMax: 4,
    biasWarningResponseRate: 0.5
  },

  // Schema enumerations
  domains: ['education', 'career', 'business', 'agriculture', 'money', 'relocation', 'skills', 'other'],
  publicExcludedDomains: ['health'],
  ageRanges: ['under-18', '18-22', '23-27', '28-35', '36-50', '51-plus'],
  regionTypes: ['village', 'small-city', 'metro'],
  budgetRanges: [
    'INR 0-10000',
    'INR 10000-20000',
    'INR 20000-50000',
    'INR 50000-150000',
    'INR 150000-500000',
    'INR 500000-plus'
  ],
  constraintTags: [
    'limited-budget',
    'family-expectation',
    'no-degree',
    'relocation-hard',
    'time-pressure',
    'first-gen',
    'caregiver',
    'debt',
    'language-barrier',
    'part-time-only'
  ],
  reasonTags: [
    'cost',
    'family',
    'passion',
    'safety',
    'speed',
    'growth',
    'location',
    'mentorship',
    'autonomy',
    'risk'
  ],
  checkpoints: ['1m', '1y', '5y'],

  // Optional Phase 3+ integrations (safe defaults for local/GitHub static mode)
  registry: {
    mode: 'github-static', // 'github-static' | 'backend'
    githubRepo: 'ss4studios/lifefork',
    indexUrl: './index.json',
    backendUrl: '' // Set when using Supabase / Cloudflare Workers / PocketBase
  },
  auth: {
    googleClientId: '174611394420-7ed7a3umihtv0nro6fjdrpekcq0dbj4k.apps.googleusercontent.com',
    backendAuthEnabled: false
  },
  admin: {
    // Add your admin Gmail address(es) here, e.g. ['you@gmail.com']
    adminEmails: ['singlabsaksham2014@gmail.com']
  }
};
