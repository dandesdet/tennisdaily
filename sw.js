// Кеш Tennis Daily. GitHub Pages отдаёт всё с max-age=600, поэтому через 10 минут браузер переспрашивает каждый файл.
// Картинки, шрифты и обложки YouTube берём сразу из кеша и тихо обновляем в фоне (stale-while-revalidate).
// Страницы, скрипты, стили и данные — сначала из сети, чтобы новости были свежими; без сети или при ответе дольше 3 с — из кеша.
const CACHE = 'td-v1';
const STATIC = /\.(?:webp|jpe?g|png|gif|svg|ico|avif|woff2?|ttf)$/i;

self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (k !== CACHE) await caches.delete(k);
  await self.clients.claim();
})()));

const put = (req, res) => { if (res && (res.ok || res.type === 'opaque')) caches.open(CACHE).then(c => c.put(req, res)); };

const fresh = async (e) => {
  const net = fetch(e.request).then(res => { put(e.request, res.clone()); return res; });
  const late = new Promise(r => setTimeout(r, 3000)).then(() => caches.match(e.request));
  try {
    return await Promise.any([net, late.then(r => r || net)]);
  } catch (_) {
    return (await caches.match(e.request)) || Response.error();
  }
};

const quick = async (e) => {
  const hit = await caches.match(e.request);
  const net = fetch(e.request).then(res => { put(e.request, res.clone()); return res; });
  if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
  return net;
};

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET' || r.headers.has('range')) return;
  const u = new URL(r.url);
  if (u.hostname === 'i.ytimg.com') return e.respondWith(quick(e));
  if (u.origin !== location.origin) return;
  e.respondWith(STATIC.test(u.pathname) ? quick(e) : fresh(e));
});
