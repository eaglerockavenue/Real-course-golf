// West Coast Golf offline cache.
// The page (index.html) is network-first so updates arrive whenever there's signal; everything else is
// served from the cache straight away and refreshed in the background when online.
const CORE = 'rcg-core-v1', FILES = 'rcg-files-v1';
const CORE_FILES = ['./', './index.html', './vendor/three.min.js', './manifest.webmanifest', './icon-192.png', './icon-512.png', './logo.svg',
  './assets/trees_atlas10.png', './assets/sky_fair.jpg', './assets/turf_detail.jpg', './assets/brush_noise.png'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CORE).then(c => c.addAll(CORE_FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CORE && k !== FILES).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

async function pageFirst(req) {
  const c = await caches.open(CORE);
  try {
    const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), 6000);
    const r = await fetch(req, { signal: ctl.signal, cache: 'no-cache' }); clearTimeout(t);
    if (r.ok) { c.put('./index.html', r.clone()); return r; }
    throw new Error('bad status');
  } catch (err) {
    return (await c.match('./index.html')) || (await c.match('./')) || Response.error();
  }
}
async function fileFirst(req, e) {
  const hit = await caches.match(req, { ignoreSearch: true });
  const refresh = fetch(req).then(r => { if (r.ok) caches.open(FILES).then(c => c.put(req, r.clone())); return r; }).catch(() => null);
  if (hit) { e.waitUntil(refresh); return hit; }
  return (await refresh) || Response.error();
}
self.addEventListener('fetch', e => {
  const req = e.request; if (req.method !== 'GET') return;
  const url = new URL(req.url); if (url.origin !== location.origin) return;
  if (req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('/index.html')) { e.respondWith(pageFirst(req)); return; }
  e.respondWith(fileFirst(req, e));
});
