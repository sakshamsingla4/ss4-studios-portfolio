const CACHE_NAME = 'lifefork-shell-v5';
const ASSETS = [
  './',
  './index.html',
  './css/tokens.css',
  './css/styles.css',
  './js/app.js',
  './js/config.js',
  './js/auth.js',
  './js/schema.js',
  './js/storage.js',
  './js/privacy-lint.js',
  './js/matcher.js',
  './js/stats.js',
  './js/charts.js',
  './js/family-tree.js',
  './data/seed-cards.json',
  './i18n/en.json',
  './i18n/hi.json'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(ASSETS)).catch(() => {})
  );
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k))
    ))
  );
  self.clients.claim();
});

// Network-first with cache fallback so updates load immediately while offline still works
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET') return;
  event.respondWith(
    fetch(event.request)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy)).catch(() => {});
        return res;
      })
      .catch(() => caches.match(event.request))
  );
});
