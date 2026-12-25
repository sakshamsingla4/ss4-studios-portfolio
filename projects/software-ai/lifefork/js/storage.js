/**
 * LIFEFORK Local Storage Module
 * Uses IndexedDB with automatic localStorage fallback for offline-first persistence.
 * Also manages the local ownership key (no account required).
 */
import { validateCard } from './schema.js';

const DB_NAME = 'lifefork-db';
const DB_VERSION = 1;
const CARDS_STORE = 'cards';
const META_STORE = 'meta';
const LS_CARDS_KEY = 'lifefork_cards_v1';
const LS_OWNER_KEY = 'lifefork_owner_key_v1';

let dbInstance = null;
let useFallback = false;

function openDB() {
  if (dbInstance) return Promise.resolve(dbInstance);
  if (typeof indexedDB === 'undefined') {
    useFallback = true;
    return Promise.resolve(null);
  }
  return new Promise((resolve) => {
    try {
      const req = indexedDB.open(DB_NAME, DB_VERSION);
      req.onupgradeneeded = (e) => {
        const db = e.target.result;
        if (!db.objectStoreNames.contains(CARDS_STORE)) {
          db.createObjectStore(CARDS_STORE, { keyPath: 'id' });
        }
        if (!db.objectStoreNames.contains(META_STORE)) {
          db.createObjectStore(META_STORE, { keyPath: 'key' });
        }
      };
      req.onsuccess = (e) => {
        dbInstance = e.target.result;
        resolve(dbInstance);
      };
      req.onerror = () => {
        useFallback = true;
        resolve(null);
      };
    } catch {
      useFallback = true;
      resolve(null);
    }
  });
}

function lsReadCards() {
  try {
    return JSON.parse(localStorage.getItem(LS_CARDS_KEY) || '[]');
  } catch {
    return [];
  }
}

function lsWriteCards(cards) {
  localStorage.setItem(LS_CARDS_KEY, JSON.stringify(cards));
}

export async function initStorage() {
  await openDB();
}

export async function saveCard(card) {
  const db = await openDB();
  if (!db || useFallback) {
    const cards = lsReadCards();
    const idx = cards.findIndex((c) => c.id === card.id);
    if (idx >= 0) cards[idx] = card;
    else cards.push(card);
    lsWriteCards(cards);
    return card;
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(CARDS_STORE, 'readwrite');
    tx.objectStore(CARDS_STORE).put(card);
    tx.oncomplete = () => resolve(card);
    tx.onerror = () => reject(tx.error);
  });
}

export async function getCard(id) {
  const db = await openDB();
  if (!db || useFallback) {
    return lsReadCards().find((c) => c.id === id) || null;
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(CARDS_STORE, 'readonly');
    const req = tx.objectStore(CARDS_STORE).get(id);
    req.onsuccess = () => resolve(req.result || null);
    req.onerror = () => reject(req.error);
  });
}

export async function listCards() {
  const db = await openDB();
  if (!db || useFallback) {
    return lsReadCards();
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(CARDS_STORE, 'readonly');
    const req = tx.objectStore(CARDS_STORE).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function deleteCard(id) {
  const db = await openDB();
  if (!db || useFallback) {
    lsWriteCards(lsReadCards().filter((c) => c.id !== id));
    return;
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(CARDS_STORE, 'readwrite');
    tx.objectStore(CARDS_STORE).delete(id);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

/**
 * Get or create a local ownership key (PR-5) so the user can prove card ownership without an account.
 */
export async function getOrCreateOwnerKey() {
  const generate = () => {
    if (typeof crypto !== 'undefined' && crypto.randomUUID) {
      return `lfk_${crypto.randomUUID()}`;
    }
    return `lfk_${Math.random().toString(36).slice(2)}_${Date.now().toString(36)}`;
  };

  const db = await openDB();
  if (!db || useFallback) {
    let key = localStorage.getItem(LS_OWNER_KEY);
    if (!key) {
      key = generate();
      localStorage.setItem(LS_OWNER_KEY, key);
    }
    return key;
  }
  return new Promise((resolve) => {
    const tx = db.transaction(META_STORE, 'readwrite');
    const store = tx.objectStore(META_STORE);
    const req = store.get('ownerKey');
    req.onsuccess = () => {
      if (req.result?.value) {
        resolve(req.result.value);
      } else {
        const key = generate();
        store.put({ key: 'ownerKey', value: key });
        resolve(key);
      }
    };
    req.onerror = () => resolve(generate());
  });
}

/**
 * Export all local cards (excluding sample cards unless requested) + owner key as JSON string.
 */
export async function exportAll({ includeSamples = false } = {}) {
  const cards = await listCards();
  const ownerKey = await getOrCreateOwnerKey();
  const filtered = includeSamples ? cards : cards.filter((c) => !c.isSample);
  return JSON.stringify({
    exportedAt: new Date().toISOString().slice(0, 7),
    ownerKey,
    cards: filtered
  }, null, 2);
}

/**
 * Import cards from a JSON string, validating every card and reporting exact errors.
 * @param {string} jsonString
 * @returns {Promise<{ imported: number, errors: Array<{ index: number, id: string, errors: Array }> }>}
 */
export async function importCards(jsonString) {
  let parsed;
  try {
    parsed = JSON.parse(jsonString);
  } catch (e) {
    return { imported: 0, errors: [{ index: -1, id: 'file', errors: [{ field: 'json', message: e.message }] }] };
  }

  const list = Array.isArray(parsed) ? parsed : (Array.isArray(parsed?.cards) ? parsed.cards : null);
  if (!list) {
    return { imported: 0, errors: [{ index: -1, id: 'file', errors: [{ field: 'cards', message: 'Expected an array of cards or { cards: [...] }.' }] }] };
  }

  let imported = 0;
  const errors = [];
  for (let i = 0; i < list.length; i++) {
    const card = list[i];
    const check = validateCard(card);
    if (!check.valid) {
      errors.push({ index: i, id: card?.id || `item-${i}`, errors: check.errors });
    } else {
      await saveCard(card);
      imported++;
    }
  }
  return { imported, errors };
}

export function getUserProfile(ownerHash = 'default') {
  try {
    return JSON.parse(localStorage.getItem(`lifefork_profile_${ownerHash}`) || 'null') || {
      alias: '',
      defaultDomain: 'education',
      ageRange: '18-22',
      country: 'IN',
      regionType: 'small-city',
      budgetRange: 'INR 20000-50000',
      constraints: [],
      defaultVisibility: 'private'
    };
  } catch {
    return {
      alias: '',
      defaultDomain: 'education',
      ageRange: '18-22',
      country: 'IN',
      regionType: 'small-city',
      budgetRange: 'INR 20000-50000',
      constraints: [],
      defaultVisibility: 'private'
    };
  }
}

export function saveUserProfile(ownerHash = 'default', profile) {
  localStorage.setItem(`lifefork_profile_${ownerHash}`, JSON.stringify(profile));
  return profile;
}
