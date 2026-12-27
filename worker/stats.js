// Посещаемость tennisdaily.uz. Четыре адреса:
//   GET  /geo — страна и примерные координаты сети посетителя: по ним scripts/city.js выбирает город. Ничего не записывает.
//   GET  /total — сколько всего визитов, для плашки на главной.
//   POST /    — события страницы от scripts/stat.js. IP не сохраняем; номер визита случайный и живет, пока открыта вкладка.
//   GET  /    — отчет для редакции. Вход по личной ссылке /in/<STATS_KEY>, дальше — cookie.
// Принимаем только с сайта. Локальный просмотр — только если в настройках Worker задан DEV_ORIGINS (через запятую), на боевом его нет.
import {SKIP, SESSIONS, EVENTS, total} from './report.js';
const ORIGINS = ['https://tennisdaily.uz'];
const TYPES = ['view', 'click', 'search', 'nofind', 'leave'];
// Лимит частоты: 60 отправок в минуту с одного адреса (страница шлет пачку раз в 5 с; у мобильных сетей один адрес на многих).
// Адрес не сохраняется: в счетчик идет его хэш, в базу — ничего. Счетчик — привязка LIMIT (stats.toml), без нее — память копии Worker.
const PER_MIN = 60, seen = new Map();
async function tooMany(req, env) {
  const ip = req.headers.get('CF-Connecting-IP') || '';
  if (!ip) return false;
  const key = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('td-stats:' + ip)))].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('');
  if (env.LIMIT?.limit) { try { return !(await env.LIMIT.limit({key})).success; } catch { /* привязка недоступна — считаем сами */ } }
  const now = Date.now(), m = Math.floor(now / 6e4), v = seen.get(key);
  if (seen.size > 5000) for (const [k, x] of seen) if (x.m < m) seen.delete(k);
  if (!v || v.m !== m) { seen.set(key, {m, n: 1}); return false; }
  return ++v.n > PER_MIN;
}

// Только путь на нашем сайте: «@evil.com» или «//evil.com» после https://tennisdaily.uz увели бы ссылку из отчета на чужой сайт
const PATH = /^\/(?![/\\])[^\s\\@]*$/;

let memo = {t: 0};   // итог для плашки: считаем не чаще раза в 5 минут

export default {
  async fetch(req, env) {
    const dev = String(env.DEV_ORIGINS || '').split(',').map(x => x.trim()).filter(Boolean);
    const url = new URL(req.url), origin = req.headers.get('Origin') || '', ok = ORIGINS.includes(origin) || dev.includes(origin), cf = req.cf || {};
    const cors = ok ? {'Access-Control-Allow-Origin': origin, Vary: 'Origin'} : {};
    if (url.pathname === '/geo') return Response.json({country: cf.country || null, lat: cf.latitude ? +cf.latitude : null, lon: cf.longitude ? +cf.longitude : null}, {headers: {...cors, 'Cache-Control': 'no-store'}});
    if (url.pathname === '/total' && req.method === 'GET') {
      if (Date.now() - memo.t > 3e5) memo = {t: Date.now(), n: await total(env.DB)};
      return Response.json({total: memo.n}, {headers: {'Access-Control-Allow-Origin': '*', 'Cache-Control': 'max-age=300'}});
    }
    if (req.method === 'POST') {
      if (!ok) return new Response(null, {status: 403});
      if (await tooMany(req, env)) return new Response(null, {status: 429, headers: cors});
      return new Response(null, {status: await save(req, env, cf) ? 204 : 400, headers: cors});
    }
    if (req.method !== 'GET') return new Response(null, {status: 405});
    const key = env.STATS_KEY || '', safe = {'Referrer-Policy': 'no-referrer', 'X-Robots-Tag': 'noindex', 'Cache-Control': 'no-store'};
    if (key && url.pathname === `/in/${key}`) return new Response(null, {status: 302, headers: {...safe, Location: '/', 'Set-Cookie': `k=${key}; Path=/; Max-Age=31536000; HttpOnly; Secure; SameSite=Lax`}});
    if (!key || !(req.headers.get('Cookie') || '').split(/;\s*/).includes(`k=${key}`)) return new Response('', {status: 404, headers: safe});
    const days = [1, 7, 30, 90].includes(+url.searchParams.get('d')) ? +url.searchParams.get('d') : 7;
    return new Response(await report(env.DB, days), {headers: {...safe, 'Content-Type': 'text/html; charset=utf-8', 'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'"}});
  }
};

async function save(req, env, cf) {
  const body = await req.text();
  if (body.length > 20000) return false;
  let d; try { d = JSON.parse(body); } catch { return false; }
  if (!d || !/^[a-z0-9]{12,20}$/.test(d.s) || !Array.isArray(d.e)) return false;
  const now = Date.now(), cut = (v, n) => String(v ?? '').slice(0, n);
  const ev = d.e.slice(0, 50).filter(e => Array.isArray(e) && TYPES.includes(e[0]) && PATH.test(e[1]));
  if (!ev.length) return false;
  await env.DB.batch([
    env.DB.prepare('INSERT OR IGNORE INTO sessions (s, t, fresh, country, city, src, lang, dev) VALUES (?, ?, ?, ?, ?, ?, ?, ?)')
      .bind(d.s, now, d.fresh ? 1 : 0, cut(cf.country, 2), cut(cf.city, 60), cut(d.src, 80), cut(d.lang, 2), d.dev === 'phone' ? 'phone' : 'desktop'),
    ...ev.map(([type, path, v, ago]) => env.DB.prepare('INSERT INTO events (s, t, type, path, v) VALUES (?, ?, ?, ?, ?)')
      .bind(d.s, now - Math.min(Math.max(+ago || 0, 0), 36e5), type, cut(path, 120), cut(v, 160)))
  ]);
  return true;
}

const esc = v => String(v ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
const num = n => Number(n || 0).toLocaleString('ru-RU');
const CITY = {Tashkent: 'Ташкент', Samarkand: 'Самарканд', Bukhara: 'Бухара', Namangan: 'Наманган', Andijan: 'Андижан', Andijon: 'Андижан', Fergana: 'Фергана', Karshi: 'Карши', Qarshi: 'Карши', Navoiy: 'Навои', Navoi: 'Навои', Nukus: 'Нукус', Urgench: 'Ургенч', Moscow: 'Москва'};
const country = c => { try { return c ? new Intl.DisplayNames(['ru'], {type: 'region'}).of(c) : ''; } catch { return c; } };
const place = r => [CITY[r.city] || r.city, r.country === 'UZ' ? '' : country(r.country)].filter(Boolean).join(', ') || 'Неизвестно';
const pageName = p => p === '/' ? 'Главная' : p;
const clock = (t, day = true) => new Intl.DateTimeFormat('ru-RU', {timeZone: 'Asia/Tashkent', ...(day && {day: 'numeric', month: 'short'}), hour: '2-digit', minute: '2-digit'}).format(t);
const secs = n => n < 60 ? `${n} с` : `${Math.floor(n / 60)} мин ${n % 60} с`;

async function report(DB, days) {
  const day0 = Math.floor((Date.now() + 18e6) / 864e5) * 864e5 - 18e6, from = day0 - (days - 1) * 864e5;   // с полуночи по Ташкенту
  const q = (sql, ...a) => DB.prepare(sql).bind(...a);
  const top = type => q(`SELECT v AS k, COUNT(*) AS n, COUNT(DISTINCT s) AS u FROM ${EVENTS} WHERE t >= ? AND type = ? GROUP BY v ORDER BY u DESC, n DESC LIMIT 25`, from, type);
  const by = cols => q(`SELECT ${cols}, COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ? GROUP BY ${cols} ORDER BY n DESC LIMIT 15`, from);
  // старше 13 месяцев не храним; от визита остается пустая строка, чтобы не уменьшался общий счетчик
  const old = day0 - 400 * 864e5;
  await DB.batch([
    q(`DELETE FROM sessions WHERE t < ? AND s IN ${SKIP}`, old),
    q('UPDATE sessions SET country = NULL, city = NULL, src = NULL, lang = NULL, dev = NULL WHERE t < ? AND dev IS NOT NULL', old),
    q('DELETE FROM events WHERE t < ?', old)
  ]);
  const count = (a, b) => q(`SELECT COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ? AND t < ?`, a, b).first('n');
  const [today, yesterday, ever] = await Promise.all([count(day0, day0 + 864e5), count(day0 - 864e5, day0), total(DB)]);
  const res = await DB.batch([
    q(`SELECT COUNT(*) AS n, SUM(fresh) AS f FROM ${SESSIONS} WHERE t >= ?`, from),
    q(`SELECT SUM(type = 'view') AS v, SUM(type = 'click') AS c, SUM(type IN ('search', 'nofind')) AS q FROM ${EVENTS} WHERE t >= ?`, from),
    q(`SELECT date(t / 1000 + 18000, 'unixepoch') AS d, COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ? GROUP BY d`, from),
    by('src'), by('country, city'), by('dev'), by('lang'),
    q(`SELECT path AS k, COUNT(*) AS n, COUNT(DISTINCT s) AS u FROM ${EVENTS} WHERE t >= ? AND type = 'view' GROUP BY path ORDER BY u DESC, n DESC LIMIT 25`, from),
    top('click'), top('search'), top('nofind'),
    q(`SELECT * FROM ${SESSIONS} WHERE t >= ? ORDER BY t DESC LIMIT 40`, from),
    q(`SELECT * FROM events WHERE s IN (SELECT s FROM ${SESSIONS} WHERE t >= ? ORDER BY t DESC LIMIT 40) ORDER BY t, id`, from)
  ]);
  const [[all], [ev], perDay, src, cities, dev, lang, pages, clicks, found, none, last, steps] = res.map(r => r.results);
  const counts = new Map(perDay.map(r => [r.d, r.n])), week = Array.from({length: days}, (_, i) => new Date(from + 18e6 + i * 864e5).toISOString().slice(0, 10));
  const max = Math.max(1, ...week.map(d => counts.get(d) || 0));
  const short = d => new Intl.DateTimeFormat('ru-RU', {day: 'numeric', month: 'short', timeZone: 'UTC'}).format(new Date(d));
  const chart = days > 1 && all.n ? `<section class="wide"><h2>Визиты по дням</h2><div class="days">${week.map((d, i) => { const n = counts.get(d) || 0, tag = days <= 7 || i % Math.ceil(days / 6) === 0;
    return `<div title="${short(d)}: ${num(n)}"><b>${days <= 7 || n === max ? num(n) : ''}</b><i style="height:${n ? Math.max(2, n / max * 140) : 0}px"></i><small>${tag ? short(d) : ''}</small></div>`; }).join('')}</div></section>` : '';
  const list = (title, rows, name, total, cls = '') => { if (!rows.length) return ''; const m = Math.max(...rows.map(r => r.u ?? r.n));
    return `<section class="${cls}"><h2>${title}</h2><ol>${rows.map(r => { const n = r.u ?? r.n; return `<li style="--w:${n / m * 100}%"><span>${esc(name(r))}</span><b>${num(n)}${total ? ` <small>${Math.round(n / total * 100)}%</small>` : ''}</b></li>`; }).join('')}</ol></section>`; };
  const of = new Map(last.map(r => [r.s, []])); steps.forEach(e => of.get(e.s)?.push(e));
  const say = e => e.type === 'view' ? `Страница: ${pageName(e.path)}` : e.type === 'click' ? `Нажатие: ${e.v}` : e.type === 'search' ? `Поиск: «${e.v}»` : e.type === 'nofind' ? `Поиск: «${e.v}» — ничего не нашлось` : `Время на странице: ${secs(parseInt(e.v) || 0)}`;
  const feed = last.map(r => `<details><summary><span>${clock(r.t)}</span><b>${esc(place(r))}</b><span>${esc(r.src)}</span><span>${r.dev === 'phone' ? 'телефон' : 'компьютер'}${r.fresh ? '' : ' · не первый раз'}</span><span>действий: ${num(of.get(r.s).filter(e => e.type !== 'leave').length)}</span></summary><ul>${of.get(r.s).map(e => `<li><time>${clock(e.t, false)}</time> ${esc(say(e))}</li>`).join('')}</ul></details>`).join('');
  const tile = (n, t) => `<div><b>${num(n)}</b><span>${t}</span></div>`;
  return `<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Посещаемость · Tennis Daily</title><style>
*{box-sizing:border-box}body{margin:0;font:400 16px/1.45 'Golos Text',-apple-system,'Segoe UI',sans-serif;color:#111;background:#fff}main{max-width:1240px;margin:0 auto;padding:32px 20px 80px}
h1{margin:0;font:500 48px/1.1 Literata,Georgia,serif;letter-spacing:-.02em}h2{margin:0 0 12px;font:500 24px/1.2 Literata,Georgia,serif}.lead{margin:8px 0 16px;color:#4F4F4F}.now{margin:0 0 24px;color:#4F4F4F}.now b{color:#111;font-weight:500}.now b:not(:first-child){margin-left:16px}
nav{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:32px}nav a{display:flex;align-items:center;min-height:44px;padding:0 18px;border-radius:999px;background:#F4F4F0;color:#111;text-decoration:none;font-weight:500}nav a:hover{background:#E4E4E0}nav a[aria-current]{background:#111;color:#fff}
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:16px;margin-bottom:48px}.tiles b{display:block;font:500 44px/1.1 Literata,Georgia,serif;font-variant-numeric:lining-nums}.tiles span{color:#4F4F4F}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,360px),1fr));gap:48px 40px}.wide{grid-column:1/-1}section{min-width:0}
.days{display:flex;align-items:flex-end;gap:2px;overflow:hidden}.days div{flex:1;min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:200px}.days i{width:100%;max-width:56px;border-radius:4px 4px 0 0;background:#1E4D3A}.days div:hover i{background:#B5432A}.days b{font-size:14px;font-variant-numeric:tabular-nums}.days small{height:24px;padding-top:6px;border-top:1px solid #E4E4E0;width:100%;text-align:center;font-size:12px;color:#4F4F4F;white-space:nowrap}
ol,ul{margin:0;padding:0;list-style:none}ol li{position:relative;display:flex;justify-content:space-between;gap:16px;padding:8px 0 10px}ol li::after{content:"";position:absolute;left:0;bottom:3px;width:var(--w);height:3px;border-radius:0 4px 4px 0;background:#1E4D3A}ol span{min-width:0;overflow-wrap:anywhere}ol b{white-space:nowrap;font-variant-numeric:tabular-nums}ol small{color:#4F4F4F;font-weight:400}
details{border-top:1px solid #E4E4E0}summary{display:grid;grid-template-columns:130px 1.2fr 1fr 1.3fr auto;gap:16px;padding:12px 0;cursor:pointer}summary:hover b{color:#B5432A}summary span{color:#4F4F4F}details ul{padding:0 0 16px 146px}details li{padding:3px 0;overflow-wrap:anywhere}time{color:#4F4F4F;font-variant-numeric:tabular-nums}
@media(max-width:700px){h1{font-size:36px}.tiles{grid-template-columns:1fr 1fr}.days small{font-size:11px}summary{grid-template-columns:1fr auto;gap:2px 12px}details ul{padding-left:0}}
</style></head><body><main><h1>Посещаемость</h1><p class="lead">Кто приходит на tennisdaily.uz, что делает и что ищет. Время — по Ташкенту. Роботы и редакция не считаются.</p>
<p class="now"><b>${num(today)}</b> сегодня <b>${num(yesterday)}</b> вчера <b>${num(ever)}</b> всего с 25 ноября</p>
<nav>${[[1, 'Сегодня'], [7, '7 дней'], [30, '30 дней'], [90, '90 дней']].map(([d, t]) => `<a href="/?d=${d}"${d === days ? ' aria-current="page"' : ''}>${t}</a>`).join('')}</nav>
${all.n ? `<div class="tiles">${tile(all.n, 'Визиты')}${tile(all.f, 'Пришли впервые')}${tile(ev.v, 'Просмотры страниц')}${tile(ev.c, 'Нажатия')}${tile(ev.q, 'Поиски')}</div>
<div class="grid">${chart}${list('Откуда приходят', src, r => r.src, all.n)}${list('Города', cities, place, all.n)}${list('Что искали', found, r => r.k)}${list('Искали и не нашли', none, r => r.k)}${list('Страницы', pages, r => pageName(r.k))}${list('Что нажимали', clicks, r => r.k)}${list('Устройства', dev, r => r.dev === 'phone' ? 'Телефон' : 'Компьютер', all.n)}${list('Языки', lang, r => ({ru: 'Русский', uz: 'Узбекский', en: 'Английский'})[r.lang] || r.lang, all.n)}
<section class="wide"><h2>Последние визиты</h2>${feed}</section></div>` : '<p>За этот период визитов нет.</p>'}</main></body></html>`;
}
