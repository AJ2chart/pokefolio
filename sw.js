// Gleamvault service worker: makes the app installable and opens it even offline.
// The page opens at once from the cache and is refreshed in the background: an update shows on the next launch
// (the network was awaited at every launch before, several seconds on a poor connection). First launch: network.
// The libraries and font served by CDNs are kept too, so the app works offline and does not wait for them.
// The app's code and styles are in versioned files (js/*.js, boot.js, i18n.js, icons.js, styles.css ?v=…, named in the page by
// <script src> and <link rel="stylesheet">): a cached page is only replaced once the files it names are cached, so an offline
// launch never finds a page without its code or its styles.
const CACHE = 'gleamvault-v23';
// OpenCV (gradation, js/trouver.js, about 4 MB compressed): kept from its first use, in a cache of its own so that a new CACHE number
// does not download it again. Its name must not start with « gleamvault- »: js/demarrage.js takes the first such cache as the app's.
const OPENCV = 'https://cdn.jsdelivr.net/npm/@techstark/opencv-js@4.11.0-release.1/dist/opencv.js', OPENCV_CACHE = 'gv-opencv-4.11.0-release.1';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png'];
const LIBS = /^https:\/\/(cdn\.jsdelivr\.net\/npm\/(@supabase\/supabase-js@2[\d.]*\/|tesseract\.js@5[\d.]*\/dist\/tesseract\.min\.js)|cdnjs\.cloudflare\.com\/ajax\/libs\/Chart\.js\/|fonts\.googleapis\.com\/css2|fonts\.gstatic\.com\/)/;

// the app's own files only (relative address): the Google font, also a <link rel="stylesheet">, is left to the LIBS rule
const scriptsOf = html => [...html.matchAll(/<(?:script src|link rel="stylesheet" href)="([^":]+)"/g)].map(m => new URL(m[1], self.registration.scope).href);
async function cacheScripts(c, html) {
  for (const u of scriptsOf(html)) {
    if (await c.match(u)) continue;
    const r = await fetch(u);
    if (!r.ok) throw new Error('script ' + r.status);
    await c.put(u, r);
  }
}
async function storePage(res) {          // fresh page: its code files first, then the page itself
  const c = await caches.open(CACHE), html = await res.clone().text();
  await cacheScripts(c, html);
  await c.put('./index.html', res);
  // older versions of the code files are no longer named by the page
  const keep = new Set(scriptsOf(html));
  for (const k of await c.keys()) { const u = new URL(k.url); if (u.origin === self.location.origin && /\.(js|css)$/.test(u.pathname) && u.search && !keep.has(k.url)) await c.delete(k); }
}
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(async c => {
    await c.addAll(SHELL.filter(u => u !== './index.html'));
    const res = await fetch('./index.html', { cache: 'no-cache' });
    if (res.ok) await storePage(res);
  }).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE && k !== OPENCV_CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// cached copy right away, fresh copy fetched and stored for next time
function staleWhileRevalidate(e, key, fetchReq, page) {
  const fresh = fetch(fetchReq).then(res => {
    if (res && (res.ok || res.type === 'opaque')) {
      const copy = res.clone();
      e.waitUntil((page ? storePage(copy) : caches.open(CACHE).then(c => c.put(key, copy))).catch(() => {}));
    }
    return res;
  });
  e.waitUntil(fresh.catch(() => {}));
  return caches.match(key).then(hit => hit || fresh);
}

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin === self.location.origin) {
    // labo de gradation (labo.html, page de test à part) : servi tel quel, jamais remplacé par l'app ni gardé en cache
    if (url.pathname.endsWith('/labo.html') || url.pathname.includes('/labo/')) return;
    if (req.mode === 'navigate') {
      e.respondWith(staleWhileRevalidate(e, './index.html', new Request(req.url, { cache: 'no-cache' }), true).catch(() => caches.match('./index.html')));
      return;
    }
    if (url.pathname.includes('/hashes/')) return; // fingerprint tables: kept by the app itself (IndexedDB, 24 h)
    if (url.pathname.includes('/data/')) return; // produits scellés (data/scelle-pk.json) : gardés par l'app elle-même (IndexedDB, 24 h)
    if (/\.(js|css)$/.test(url.pathname) && url.search) {   // versioned code / styles file: never changes, kept once fetched
      e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => { if (res.ok) { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(req, copy))); } return res; })));
      return;
    }
    // dessins des produits scellés, dos Pokémon (gradation) : gardés dès la 1re vue, pour le hors ligne
    if (url.pathname.includes('/scelle-svg/') || url.pathname.endsWith('/icons/dos-pokemon.webp')) {
      e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
        if (res.ok) { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then(c => c.put(req, copy))); }
        return res;
      })));
      return;
    }
    e.respondWith(caches.match(req).then(hit => hit || fetch(req)));
    return;
  }
  if (req.url === OPENCV) {   // exact version, never changes: no refresh in the background
    e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); e.waitUntil(caches.open(OPENCV_CACHE).then(c => c.put(req, copy)).catch(() => {})); }
      return res;
    })));
    return;
  }
  if (LIBS.test(req.url)) { e.respondWith(staleWhileRevalidate(e, req, req)); return; }
  // APIs, images, Supabase: straight to network
});

// Price notifications sent by the server (daily check of the wishlist good deals and bell thresholds).
// The payload is {title, body, url, tag}; only this app's own addresses are opened. The badge (status bar, notification
// header) is a white silhouette on transparent: Android paints it plain white, so a colour logo became a white square.
const safeUrl = u => { try { const x = new URL(u || './', self.registration.scope); return x.href.startsWith(self.registration.scope) ? x.href : self.registration.scope; } catch (_) { return self.registration.scope; } };
self.addEventListener('push', e => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { body: e.data ? e.data.text() : '' }; }
  const title = String(d.title || 'Gleamvault').slice(0, 80), body = String(d.body || '').slice(0, 300);
  e.waitUntil(self.registration.showNotification(title, { body, icon: 'icons/icon-192.png', badge: 'icons/badge-96.png', tag: String(d.tag || 'gv-prices').slice(0, 40), renotify: true, data: { url: safeUrl(d.url) } }));
});
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = safeUrl(e.notification.data && e.notification.data.url);
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(list => {
    const w = list.find(c => c.url.startsWith(self.registration.scope));
    if (w) { w.postMessage({ gvOpen: url }); return w.focus(); }
    return self.clients.openWindow(url);
  }));
});
