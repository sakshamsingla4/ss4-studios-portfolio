/**
 * LIFEFORK Registry Index & Static API Builder (Node.js)
 * Validates all /cards/*.json against schema.js + privacy-lint.js,
 * rebuilds /index.json and /api/v1/*.json.
 */
import fs from 'node:fs';
import path from 'node:path';
import { validateCard } from '../js/schema.js';
import { lintCard } from '../js/privacy-lint.js';
import { computeBiasReport } from '../js/views/bias-report.js';

const root = process.cwd();
const cardsDir = path.join(root, 'cards');
const apiDir = path.join(root, 'api', 'v1');

const files = fs.existsSync(cardsDir)
  ? fs.readdirSync(cardsDir).filter((f) => f.endsWith('.json'))
  : [];

const validCards = [];
let hasFailure = false;

for (const file of files) {
  const fullPath = path.join(cardsDir, file);
  const raw = JSON.parse(fs.readFileSync(fullPath, 'utf8'));
  const schemaRes = validateCard(raw);
  const lintRes = lintCard(raw);
  if (!schemaRes.valid || !lintRes.ok) {
    console.error(`Validation failed for ${file}:`, schemaRes.errors, lintRes.findings);
    hasFailure = true;
    continue;
  }
  if (raw.visibility === 'public' && raw.status === 'active') {
    validCards.push(raw);
  }
}

if (hasFailure) process.exit(1);

fs.writeFileSync(path.join(root, 'index.json'), JSON.stringify(validCards, null, 2) + '\n');
fs.mkdirSync(path.join(apiDir, 'stats'), { recursive: true });
fs.writeFileSync(path.join(apiDir, 'index.json'), JSON.stringify(validCards, null, 2) + '\n');

const biasRows = computeBiasReport(validCards);
for (const row of biasRows) {
  fs.writeFileSync(path.join(apiDir, 'stats', `${row.domain}.json`), JSON.stringify(row, null, 2) + '\n');
}
console.log(`Built index.json and /api/v1/ with ${validCards.length} public card(s).`);
