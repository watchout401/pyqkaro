/* PYQ Karo offline copy. Keeps what the visitor has opened, so a weak or missing connection does not stop the practice.
   Files with a version in their address (?v=) never change, so the saved copy is used at once. Pages come from the internet
   first, and from the saved copy when there is no answer. tools/build.py fills in the @...@ marks; a new version drops the old copies. */
const BASE = '/', NAME = 'pk-37144114', PAGES = 'pk-pages', MAX = 80;
const CORE = ['assets/style.css?v=0a3475a0', 'assets/quiz.js?v=eeb92f84', 'assets/app.js?v=a6d1af99', 'assets/fonts/hind-latin-400.woff2', 'assets/fonts/hind-latin-600.woff2', 'assets/fonts/hind-latin-700.woff2', 'offline/', 'practice/'];

self.addEventListener('install', e => e.waitUntil(caches.open(NAME).then(c => c.addAll(CORE.map(u => BASE + u))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(l => Promise.all(l.filter(k => k.startsWith('pk-') && k !== NAME && k !== PAGES).map(k => caches.delete(k)))).then(() => self.clients.claim())));

async function asset(r) {
  const had = await caches.match(r); if (had) return had;
  const a = await fetch(r);
  if (a.ok) { const c = await caches.open(NAME); c.put(r, a.clone()); }
  return a;
}
async function view(r) {
  const key = r.url.split(/[?#]/)[0], c = await caches.open(PAGES);
  try {
    const a = await fetch(r);
    if (a.ok && !a.redirected) { await c.put(key, a.clone()); const l = await c.keys(); if (l.length > MAX) await c.delete(l[0]); }
    return a;
  } catch (x) {
    return await c.match(key) || await caches.match(key) || await caches.match(BASE + 'offline/') || Response.error();
  }
}
self.addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || !u.pathname.startsWith(BASE)) return;
  if (r.mode === 'navigate') e.respondWith(view(r));
  else if (u.searchParams.has('v') || u.pathname.startsWith(BASE + 'assets/fonts/')) e.respondWith(asset(r));
});
