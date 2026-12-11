/* V-Winds · service worker · v1.5.0 (11/12/2026)
   "Red primero": con conexión siempre llega la versión nueva. Solo guarda los archivos propios;
   el viento y el mapa NO se guardan acá (el último dato lo guarda la app con su hora). Subir VERSION en cada cambio. */
const VERSION = 'winds-v1.5.0';
const SHELL = ['./', './index.html', './manifest.webmanifest', './icons/icon.svg', './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(VERSION).then(c => c.addAll(SHELL)).then(() => self.skipWaiting())); });
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('winds-') && k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== self.location.origin) return;
  e.respondWith((async () => {
    const cache = await caches.open(VERSION);
    const saved = () => cache.match(req, { ignoreSearch: true }).then(r => r || (req.mode === 'navigate' ? cache.match('./index.html') : null));
    const network = fetch(req).then(res => { if (res.ok) cache.put(url.pathname, res.clone()); return res; });
    network.catch(() => {});
    const slow = new Promise(ok => setTimeout(async () => ok(await saved()), 4000));
    try { return (await Promise.race([network, slow])) || (await network); }
    catch (err) { return (await saved()) || Response.error(); }
  })());
});
