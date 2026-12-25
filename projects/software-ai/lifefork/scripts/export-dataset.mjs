/**
 * LIFEFORK Phase 5 Dataset Exporter (JSON + CSV for researchers)
 */
import fs from 'node:fs';
import path from 'node:path';

const root = process.cwd();
const indexFile = path.join(root, 'index.json');
const cards = fs.existsSync(indexFile) ? JSON.parse(fs.readFileSync(indexFile, 'utf8')) : [];
const outDir = path.join(root, 'exports');
fs.mkdirSync(outDir, { recursive: true });

fs.writeFileSync(path.join(outDir, 'lifefork-public.json'), JSON.stringify(cards, null, 2) + '\n');

const headers = ['id', 'parentId', 'domain', 'ageRange', 'country', 'regionType', 'budgetRange', 'goal', 'chosenOptionId', 'latestSatisfaction', 'goalReached', 'wouldChooseAgain', 'status'];
const csvEsc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
const rows = [headers.join(',')];

for (const c of cards) {
  const latest = c.outcomes?.[c.outcomes.length - 1];
  rows.push([
    c.id,
    c.parentId || '',
    c.situation?.domain,
    c.situation?.ageRange,
    c.situation?.region?.country,
    c.situation?.region?.type,
    c.situation?.budgetRange || '',
    c.situation?.goal,
    c.chosenOptionId,
    latest?.satisfaction ?? '',
    latest?.goalReached ?? '',
    latest?.wouldChooseAgain ?? '',
    c.status
  ].map(csvEsc).join(','));
}

fs.writeFileSync(path.join(outDir, 'lifefork-public.csv'), rows.join('\n') + '\n');
console.log(`Exported ${cards.length} card(s) to /exports/lifefork-public.{json,csv}.`);
