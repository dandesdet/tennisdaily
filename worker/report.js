// Утренний отчет о посещениях в бот редакции: вызывает scheduled() в reviews.js, данные собирает stats.js.
// «Вчера» — сутки по Ташкенту. По понедельникам — еще итоги недели и подсказки, что улучшить.
const DAY = 864e5, TZ = 18e6;
// Не считаем роботов (города дата-центров: Council Bluffs — Google, Luleå — Facebook) и редакцию (/preview/ видел только редактор).
// Браузеры редактора молчат сами после ?nostat (scripts/stat.js).
export const SKIP = `(SELECT s FROM sessions WHERE city IN ('Council Bluffs', 'Ashburn', 'Boardman', 'The Dalles', 'Mountain View', 'Luleå') UNION SELECT s FROM events WHERE path LIKE '/preview/%')`;
export const SESSIONS = `(SELECT * FROM sessions WHERE s NOT IN ${SKIP})`;
export const EVENTS = `(SELECT * FROM events WHERE s NOT IN ${SKIP})`;
// Всего визитов с 25 ноября: итог старого счетчика (Supabase) на момент перехода плюс визиты из D1 после него.
// Одно число для плашки на главной (GET /total), закрытого отчета и бота.
const BASE = 728, SINCE = Date.parse('2026-12-26T20:23:24+05:00');
export const total = async DB => BASE + (await DB.prepare(`SELECT COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ?`).bind(SINCE).first()).n;
const esc = v => String(v ?? '').replace(/[&<>]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;'})[c]);
const word = (n, one, few, many) => n % 10 === 1 && n % 100 !== 11 ? one : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? few : many;
const visits = n => `${n} ${word(n, 'визит', 'визита', 'визитов')}`;
const date = (t, o = {day: 'numeric', month: 'long'}) => new Intl.DateTimeFormat('ru-RU', {timeZone: 'Asia/Tashkent', ...o}).format(t);
const CITY = {Tashkent: 'Ташкент', Samarkand: 'Самарканд', Bukhara: 'Бухара', Namangan: 'Наманган', Andijan: 'Андижан', Fergana: 'Фергана', Moscow: 'Москва'};

// Полезные действия: нажатия, ради которых человек приходит. Порядок важен — берем первое совпадение.
const GOALS = [
  ['Запись на турнир', v => /записаться|резерв|yozilish|zaxira|sign up|reserve list|ещ[её] \d+ мест/i.test(v) && /→ (t\.me|playon|matchball|[^/]*\.)/.test(v) || /→ playon\.uz\/tournaments\//.test(v)],
  ['Бронь корта', v => /→ (playon\.uz\/(stadiums|korty)|booking\.playsport)/.test(v)],
  ['Звонок', v => /→ tel:/.test(v)],
  ['Как добраться', v => /→ (yandex\.\w+\/maps|t\.me\/tennisdaily_uz_bot|(www\.)?google\.\w+\/maps|maps\.)/.test(v)],
  ['Подписка на канал', v => /→ t\.me\/tennisdaily_uz$/.test(v)],
  ['Контакт в Telegram или Instagram', v => /→ (t\.me|instagram\.com)\//.test(v)]
];
const goalOf = v => GOALS.find(([, test]) => test(v))?.[0];

// Человек печатает «сма», «смаш»: оставляем самый полный вариант
const words = rows => { const all = [...new Set(rows.map(r => r.v.trim().toLowerCase()))]; return all.filter(w => !all.some(x => x !== w && x.startsWith(w))); };

// Путь на нашем сайте; старые записи в базе могли прийти без проверки
const ours = p => /^\/(?![/\\])[^\s\\@]*$/.test(p);
async function pageName(path) {
  if (!ours(path)) return path;
  if (path === '/') return 'Главная';
  try {
    const h = await fetch('https://tennisdaily.uz' + path).then(r => r.ok ? r.text() : '');
    const h1 = h.match(/<h1[^>]*>([\s\S]*?)<\/h1>/)?.[1] || '';
    return (h1.match(/<span data-ru>([\s\S]*?)<\/span>/)?.[1] || h1).replace(/<[^>]+>/g, '').replace(/&nbsp;|\u00a0/g, ' ').replace(/&amp;/g, '&').trim() || path;
  } catch { return path; }
}

async function period(DB, from, to) {
  const q = sql => DB.prepare(sql).bind(from, to).all().then(r => r.results);
  const [s, src, city, pages, clicks, found, none, one] = await Promise.all([
    q(`SELECT COUNT(*) AS n, SUM(fresh) AS f, SUM(dev = 'phone') AS p FROM ${SESSIONS} WHERE t >= ? AND t < ?`),
    q(`SELECT src AS v, COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ? AND t < ? GROUP BY src ORDER BY n DESC LIMIT 4`),
    q(`SELECT city AS v, COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ? AND t < ? GROUP BY city ORDER BY n DESC LIMIT 4`),
    q(`SELECT path AS v, COUNT(DISTINCT s) AS n FROM ${EVENTS} WHERE t >= ? AND t < ? AND type = 'view' GROUP BY path ORDER BY n DESC, COUNT(*) DESC LIMIT 5`),
    q(`SELECT s, v FROM ${EVENTS} WHERE t >= ? AND t < ? AND type = 'click'`),
    q(`SELECT DISTINCT v FROM ${EVENTS} WHERE t >= ? AND t < ? AND type = 'search'`),
    q(`SELECT DISTINCT v FROM ${EVENTS} WHERE t >= ? AND t < ? AND type = 'nofind'`),
    q(`SELECT COUNT(*) AS n FROM (SELECT s FROM ${EVENTS} WHERE t >= ? AND t < ? GROUP BY s HAVING SUM(type = 'view') = 1 AND SUM(type = 'click') = 0)`)
  ]);
  const goals = new Map(), people = new Set();
  for (const c of clicks) { const g = goalOf(c.v); if (!g) continue; people.add(c.s); goals.set(g, (goals.get(g) || new Set()).add(c.s)); }
  return {n: s[0].n, fresh: s[0].f || 0, phone: s[0].p || 0, src, city, pages, found: words(found), none: words(none), bounce: one[0].n,
          people: people.size, goals: [...goals].map(([k, v]) => [k, v.size]).sort((a, b) => b[1] - a[1])};
}

const list = rows => rows.map(([k, n]) => `${esc(k)} — ${n}`).join('\n');
const block = (title, body) => body ? `\n\n<b>${title}</b>\n${body}` : '';

async function body(p) {
  const pages = await Promise.all(p.pages.filter(r => ours(r.v)).map(async r => `<a href="https://tennisdaily.uz${encodeURI(r.v)}">${esc(await pageName(r.v))}</a> — ${r.n}`));
  return block(`Полезные действия: ${p.people} из ${p.n} визитов`, list(p.goals) || 'Никто не записался, не позвонил и не открыл контакты') +
    block('Страницы', pages.join('\n')) +
    block('Откуда', list(p.src.map(r => [r.v || 'Прямой заход', r.n]))) +
    block('Города', list(p.city.map(r => [CITY[r.v] || r.v || 'Неизвестно', r.n]))) +
    block('Искали и не нашли', p.none.slice(0, 10).map(esc).join(', ')) +
    block('Искали', p.found.slice(0, 10).map(esc).join(', '));
}

// Подсказки — только из цифр недели
function hints(w) {
  const out = [], pct = n => Math.round(n / w.n * 100);
  if (w.none.length) out.push(`Добавить то, что искали и не нашли: ${w.none.slice(0, 5).map(esc).join(', ')}.`);
  if (w.n >= 20 && pct(w.bounce) >= 40) out.push(`${pct(w.bounce)}% визитов закончились без единого нажатия. Проверить первый экран страниц, куда приходят.`);
  if (w.n >= 20 && pct(w.people) < 15) out.push(`Только ${pct(w.people)}% визитов дошли до записи, звонка или контакта. Сделать эти кнопки заметнее.`);
  if (w.n >= 20 && pct(w.phone) >= 60) out.push(`${pct(w.phone)}% визитов — с телефона. Новое проверять сначала на телефоне.`);
  const direct = w.src.find(r => r.v === 'Прямой заход')?.n || 0;
  if (w.n >= 20 && pct(direct) >= 70) out.push(`${pct(direct)}% заходов — без источника. Ставить в ссылках ?utm_source=…, чтобы видеть, что приводит людей.`);
  return out.slice(0, 3);
}

export async function dailyReport(DB, now = Date.now()) {
  const today = Math.floor((now + TZ) / DAY) * DAY - TZ, y = today - DAY;
  const first = (await DB.prepare(`SELECT MIN(t) AS t FROM ${SESSIONS}`).bind().all()).results[0].t;
  const count = async (from, to) => (await DB.prepare(`SELECT COUNT(*) AS n FROM ${SESSIONS} WHERE t >= ? AND t < ?`).bind(from, to).all()).results[0].n;
  const p = await period(DB, y, today);
  const head = `<b>Tennis Daily · ${date(y)}, ${date(y, {weekday: 'long'})}</b>`;
  const out = [];
  if (!p.n) out.push(`${head}\n\nВизитов нет. Обычно это значит, что запись посещений сломалась: проверьте вместе с Claude.`);
  else {
    // сравниваем только с днями, за которые запись уже шла целиком
    const start = first ? Math.ceil((first + TZ) / DAY) * DAY - TZ : y, days = Math.min(7, Math.round((y - start) / DAY)), cmp = [];
    if (first < y) cmp.push(`позавчера ${await count(y - DAY, y)}`);
    if (days >= 3) cmp.push(`в среднем за ${days} ${word(days, 'день', 'дня', 'дней')} — ${Math.round(await count(y - days * DAY, y) / days)}`);
    out.push(`${head}\n\n${visits(p.n)}${cmp.length ? ` (${cmp.join(', ')})` : ''}\nВпервые — ${p.fresh}, с телефона — ${p.phone}\nВсего с 25 ноября — ${await total(DB)}${await body(p)}\n\n<a href="https://tennisdaily.uz/?nostat">Не считать это устройство</a>`);
  }
  if (new Date(today + TZ).getUTCDay() === 1) {
    const from = today - 7 * DAY, w = await period(DB, from, today), before = first < from ? await count(from - 7 * DAY, from) : 0;
    if (w.n) out.push(`<b>Итоги недели · ${date(from)} — ${date(y)}</b>\n\n${visits(w.n)}${before ? ` (неделей раньше ${before})` : ''}\nВпервые — ${w.fresh}, с телефона — ${w.phone}${await body(w)}` +
      block('Что улучшить', hints(w).map((h, i) => `${i + 1}. ${h}`).join('\n')));
  }
  return out;
}
