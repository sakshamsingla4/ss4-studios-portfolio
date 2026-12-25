/**
 * LIFEFORK Phase 2 In-Browser Text Embeddings
 * Uses Transformers.js (all-MiniLM-L6-v2) when available in browser,
 * with instant fallback to null so Phase 1 Jaccard rules seamlessly take over.
 */
let extractor = null;
let loadAttempted = false;
const embedCache = new Map();

export async function initEmbeddings() {
  if (loadAttempted) return Boolean(extractor);
  loadAttempted = true;
  if (typeof window === 'undefined') return false;
  try {
    const mod = await import('https://cdn.jsdelivr.net/npm/@xenova/transformers@2.17.2');
    extractor = await mod.pipeline('feature-extraction', 'Xenova/all-MiniLM-L6-v2', { quantized: true });
    return true;
  } catch {
    extractor = null;
    return false;
  }
}

export async function getEmbedding(text) {
  if (!text || !extractor) return null;
  if (embedCache.has(text)) return embedCache.get(text);
  try {
    const out = await extractor(text, { pooling: 'mean', normalize: true });
    const vec = Array.from(out.data);
    embedCache.set(text, vec);
    return vec;
  } catch {
    return null;
  }
}

export function cosineSimilarity(a, b) {
  if (!a || !b || a.length !== b.length) return 0;
  let dot = 0;
  for (let i = 0; i < a.length; i++) dot += a[i] * b[i];
  return Math.max(0, Math.min(1, dot));
}
