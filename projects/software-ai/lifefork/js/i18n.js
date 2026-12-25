/**
 * LIFEFORK Internationalization (i18n) Module
 * Loads /i18n/<lang>.json and translates [data-i18n] elements.
 */
let currentLang = 'en';
let dict = {};

export async function loadLanguage(lang = 'en') {
  currentLang = lang;
  try {
    const res = await fetch(`./i18n/${lang}.json`);
    if (!res.ok) throw new Error('Language file missing');
    dict = await res.json();
  } catch {
    if (lang !== 'en') {
      const fallback = await fetch('./i18n/en.json');
      dict = await fallback.json();
    }
  }
  applyTranslations();
  return dict;
}

export function t(path, fallback = '') {
  const parts = path.split('.');
  let cur = dict;
  for (const p of parts) {
    if (cur && typeof cur === 'object' && p in cur) cur = cur[p];
    else return fallback || path;
  }
  return typeof cur === 'string' ? cur : (fallback || path);
}

export function getLang() {
  return currentLang;
}

export function applyTranslations() {
  if (typeof document === 'undefined') return;
  document.querySelectorAll('[data-i18n]').forEach((el) => {
    const key = el.getAttribute('data-i18n');
    const val = t(key, el.textContent);
    if (val) el.textContent = val;
  });
}
