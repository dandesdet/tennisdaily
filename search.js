// Поиск по сайту — одинаковый на всех страницах. Данные: /search.json (собирает scripts/build_courts_json.py).
(() => {
  if (window.__siteSearch) return; window.__siteSearch = true;
  const TR = {а:'a',б:'b',в:'v',г:'g',д:'d',е:'e',ё:'yo',ж:'j',з:'z',и:'i',й:'y',к:'k',л:'l',м:'m',н:'n',о:'o',п:'p',р:'r',с:'s',т:'t',у:'u',ф:'f',х:'h',ц:'ts',ч:'ch',ш:'sh',щ:'sh',ъ:'',ы:'y',ь:'',э:'e',ю:'yu',я:'ya',қ:'q',ғ:'g',ҳ:'h',ў:'o'};
  const qNorm = t => t.toLowerCase().replace(/[а-яёқғҳў]/g, ch => TR[ch]).replace(/[‘’ʻʼ'`]/g, '')
    .replace(/kh/g, 'h').replace(/zh/g, 'j').replace(/№/g, ' ');
  const qWords = t => qNorm(t).split(/[^a-z0-9]+/).filter(Boolean);
  // Звучание вместо написания: «ажу» — AJOU, «цска» — CSKA, «хадра» — Xadra
  const qFold = w => w.replace(/ou|oo/g, 'u').replace(/^ts/, 'c').replace(/c(?!h)/g, 'k').replace(/q/g, 'k').replace(/x/g, 'h').replace(/w/g, 'v').replace(/(.)\1/g, '$1');
  function lev1(a, b) {   // расстояние не больше одной правки
    if (Math.abs(a.length - b.length) > 1) return false;
    let i = 0; while (i < a.length && a[i] === b[i]) i++;
    return a.slice(i + 1) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || a.slice(i) === b.slice(i + 1);
  }
  const prefixLen = (a, b) => { let i = 0; while (i < a.length && a[i] === b[i]) i++; return i; };
  // Начало слова или другое окончание («олимпийский» — «олимпийского»); с fuzzy — ещё и опечатка в одну букву
  // Окончания: «Uchqunda», «Chilonzordagi», «Акмаля», «Учкуном»
  const SUF = /^(da|dagi|dan|ga|ning|lar|lari|s|a|ya|u|yu|e|y|i|om|em|oy|ey|ov|ev)$/;
  const wordHit = (q, w, fuzzy = true) => w.startsWith(q) || (w.length > 2 && q.startsWith(w) && SUF.test(q.slice(w.length)) && (w.length > 3 || /^d/.test(q.slice(w.length)))) || prefixLen(q, w) >= Math.max(5, Math.ceil(q.length * .75)) ||
    (fuzzy && q.length >= 4 && (lev1(q, w.slice(0, q.length)) || lev1(q, w)));
  // Появление — как у Spotlight: строка на всю ширину садится на место, от нее отделяется кнопка, снизу раскрывается окно.
  // Скругления — те же, что у шапки и карточек (--r-card), внутри окна — концентричные.
  const css = `.ss-dialog{--r:var(--r-card,24px);--p:12px;width:min(760px,calc(100% - 24px));max-width:none;max-height:80vh;max-height:80dvh;margin:10vh auto auto;padding:0;border:0;background:none;color:var(--ink,#111);overflow:visible;display:none;flex-direction:column;gap:8px;font:inherit}
.ss-dialog[open]{display:flex}.ss-dialog::backdrop{background:rgba(17,17,17,.16)}
.ss-title{position:absolute;width:1px;height:1px;margin:0;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.ss-bar{--h:64px;flex:none;display:flex;gap:8px;height:var(--h)}
.ss-field{position:relative;z-index:1;flex:1;min-width:0;display:flex;align-items:center;gap:12px;padding:0 20px;cursor:text}
.ss-field::before,.ss-close,.ss-box{border-radius:var(--r);corner-shape:squircle;background:var(--paper,#fff);box-shadow:0 0 0 1px rgba(17,17,17,.06),0 12px 40px rgba(17,17,17,.2)}
.ss-field::before{content:"";position:absolute;inset:0}.ss-field>*{position:relative}
.ss-field input{flex:1;min-width:0;padding:0;border:0;background:none;font-family:inherit;font-size:24px;font-weight:400;line-height:1.3;color:inherit;outline:0}.ss-field input::-webkit-search-cancel-button{display:none}.ss-field svg{flex:none;color:var(--muted,#4F4F4F)}
.ss-close{flex:none;display:grid;place-items:center;width:var(--h);height:var(--h);padding:0;border:0;color:inherit;cursor:pointer}.ss-close:hover{color:var(--court,#1E4D3A)}.ss-close:active svg{opacity:.6}.ss-close svg{width:20px;height:20px}
.ss-close:focus-visible,.ss-res a:focus-visible{outline:2px solid var(--court,#1E4D3A);outline-offset:2px}.ss-res a:focus-visible{outline-offset:-2px}.ss-res h3:first-child{margin-top:4px}
.ss-box{min-height:0;display:flex;flex-direction:column;padding:var(--p);transform-origin:top}
@media(prefers-reduced-motion:no-preference){
.ss-dialog[open]::backdrop{animation:ss-fade .2s both}
.ss-dialog[open] .ss-bar{animation:ss-land .22s cubic-bezier(.2,.8,.2,1) both}
.ss-dialog[open] .ss-field::before{animation:ss-split .32s .1s cubic-bezier(.3,1.25,.5,1) both}
.ss-dialog[open] .ss-close{animation:ss-bud .32s .1s cubic-bezier(.3,1.25,.5,1) both}
.ss-dialog[open] .ss-close svg{animation:ss-fade .16s .3s both}
.ss-dialog[open] .ss-box{animation:ss-drop .28s .16s cubic-bezier(.2,.8,.2,1) both}}
@keyframes ss-fade{from{opacity:0}}
@keyframes ss-land{from{opacity:0;transform:scale(1.05)}}
@keyframes ss-split{from{right:calc(-8px - var(--h))}}
@keyframes ss-bud{0%{transform:translateX(calc(-8px - var(--h)));box-shadow:none}50%{box-shadow:none}}
@keyframes ss-drop{0%{opacity:0;transform:translateY(-16px) scaleY(.9)}35%{opacity:1}}
.ss-res{overflow-y:auto;overscroll-behavior:contain;border-radius:calc(var(--r) - var(--p))}.ss-res:empty{display:none}
.ss-res h3{margin:16px 8px 4px;font-family:inherit;font-size:13px;font-weight:600;line-height:1.3;letter-spacing:normal;color:var(--muted,#4F4F4F)}
.ss-res a{display:flex;align-items:center;gap:12px;min-height:56px;padding:6px 8px;border-radius:calc(var(--r) - var(--p));corner-shape:squircle;color:inherit;text-decoration:none}.ss-res a:hover{background:var(--soft,#F4F4F0)}
.ss-res img,.ss-res i{flex:none;width:44px;height:44px;border-radius:6px;corner-shape:squircle;object-fit:cover;background:var(--soft,#F4F4F0)}
.ss-res a{border-bottom:0!important}.ss-res b{display:block;width:fit-content;font-weight:600;border-bottom:var(--hair,1px) solid color-mix(in srgb,currentColor 20%,transparent)}.ss-res small{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;color:var(--muted,#4F4F4F);font-size:13px}.ss-empty{margin:4px 8px 12px;color:var(--muted,#4F4F4F)}
.ss-tips{display:flex;flex-wrap:wrap;gap:8px;order:1}.ss-tips[hidden]{display:none}
.ss-tips button{min-height:44px;padding:8px 18px;border:0;border-radius:999px;corner-shape:squircle;background:var(--soft,#F4F4F0);color:inherit;font:inherit;font-size:16px;cursor:pointer;transition:background .15s,color .15s}
.ss-tips button:hover{background:var(--ink,#111);color:#fff}.ss-tips button:active{transform:scale(.97)}.ss-tips button:focus-visible,.ss-res .ss-ct a:focus-visible{outline:2px solid var(--court,#1E4D3A);outline-offset:2px}
.ss-ct{display:flex;flex-wrap:wrap;gap:8px;margin:0 8px 12px 64px}.ss-res .ss-ct a{min-height:44px;margin:0;padding:8px 16px;border-radius:999px;background:var(--court-soft,#E1ECE4);color:var(--court,#1E4D3A);font-weight:600;white-space:nowrap}.ss-res .ss-ct a:hover{background:var(--court,#1E4D3A);color:#fff}
@media(max-width:520px){.ss-dialog{margin-top:12px;max-height:calc(100dvh - 24px)}.ss-bar{--h:56px}.ss-field{padding:0 16px;gap:10px}.ss-field input{font-size:17px}.ss-ct{margin-left:8px}}`;
  const LANGS = ['ru', 'uz', 'en'];
  const li = () => Math.max(0, LANGS.indexOf(document.documentElement.lang));
  const T = (...v) => v[li()] ?? v[0];
  const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  const ICON = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>';
  const style = document.createElement('style'); style.textContent = css; document.head.append(style);
  const dlg = document.createElement('dialog'); dlg.className = 'ss-dialog'; dlg.setAttribute('aria-labelledby', 'ss-title');
  dlg.innerHTML = `<h2 id="ss-title" class="ss-title"></h2><div class="ss-bar"><label class="ss-field">${ICON}<input type="search" autocomplete="off" enterkeyhint="go" autofocus></label><button type="button" class="ss-close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
<div class="ss-box"><div class="ss-tips"></div><div class="ss-res" aria-live="polite"></div></div>`;
  document.body.append(dlg);
  const input = dlg.querySelector('input'), res = dlg.querySelector('.ss-res'), title = dlg.querySelector('h2'), tips = dlg.querySelector('.ss-tips'), close = dlg.querySelector('.ss-close');
  let opener = null, DATA = null, INDEX = null, DATA_PAGES = [];
  const load = () => DATA || (DATA = fetch('/search.json').then(r => r.json()).then(d => {
    DATA_PAGES = d.pages || [];
    // «Ёшлик» пишут и через «е»: слово с «yo» ищется и как «e»
    const hay = (...t) => qWords(t.flat().filter(Boolean).join(' ')).flatMap(w => w.includes('yo') ? [w, w.replace(/yo/g, 'e')] : [w]).map(qFold);
    INDEX = [...d.courts.map(x => ({g: 0, x, h: hay(x.n, x.k), n: hay(x.n, x.id)})), ...d.clubs.map(x => ({g: 1, x, h: hay(x.n, x.s, x.k)})),
      ...d.coaches.map(x => ({g: 2, x, h: hay(x.n, x.s, x.k), n: hay(x.n)})), ...d.posts.map(x => ({g: 3, x, h: hay(x.n)})), ...(d.pages || []).map(x => ({g: 4, x, h: hay(x.n, x.s, x.k)}))];
  }).catch(() => { DATA = null; }));
  const GROUPS = [['Корты', 'Kortlar', 'Courts'], ['Клубы', 'Klublar', 'Clubs'], ['Тренеры', 'Murabbiylar', 'Coaches'], ['Публикации', 'Maqolalar', 'Posts'], ['Страницы', 'Sahifalar', 'Pages'], ['Турниры', 'Turnirlar', 'Tournaments']];
  const MON = [['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'], ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'], ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']];
  const date = d => { const n = +d.slice(8), m = +d.slice(5, 7) - 1, y = d.slice(0, 4) === String(new Date().getFullYear()) ? '' : ' ' + d.slice(0, 4); return T(`${n} ${MON[0][m]}`, `${n}-${MON[1][m]}`, `${n} ${MON[2][m]}`) + y; };
  const pic = (src, alt) => src ? `<img src="${esc(src)}" alt="${esc(alt)}" loading="lazy">` : '<i></i>';
  const name = n => Array.isArray(n) ? T(...n) || n[0] : n;
  function row({g, x}) {
    if (g === 3) {
      const here = document.getElementById(x.id) && location.pathname === '/';
      return `<a href="${here ? '#' + x.id : `/?post=${x.id}#${x.id}`}"${here ? ` data-post="${x.id}"` : ''}>${pic(x.img, name(x.n))}<span><b>${esc(name(x.n))}</b><small>${date(x.d)}</small></span></a>`;
    }
    const href = g === 4 ? x.url : ['/courts/', '/clubs/', '/trainers/'][g] + x.id + '/';
    return `<a href="${href}"${g === 0 ? ` data-court="${x.id}"` : ''}>${pic(x.img, name(x.n))}<span><b>${esc(name(x.n))}</b><small>${esc(name(x.s))}</small></span></a>`;
  }
  // Плашки: готовые запросы, на каждый из которых есть ответ
  const TIPS = [['Корты на Чиланзаре', 'Тренер на Учкуне', 'Бронь на AJOU', 'Телефон Учкуна', 'Турниры для мужчин', 'Микст-турниры', 'Детский тренер', 'Крытые корты', 'Где натянуть струны'],
    ['Chilonzordagi kortlar', 'Uchqunda murabbiy', 'AJOUda bron', 'Uchqun telefoni', 'Erkaklar turnirlari', 'Aralash turnirlar', 'Bolalar murabbiyi', 'Yopiq kortlar', 'Raketkaga tor tortish'],
    ['Courts in Chilanzar', 'Coach at Uchqun', 'Book AJOU', 'Uchqun phone', 'Men’s tournaments', 'Mixed tournaments', 'Kids coach', 'Indoor courts', 'Restring a racket']];
  // Слово-намерение говорит, что искать, остальные слова — где и для кого
  const STOP = /^(na|v|vo|dlya|u|po|s|i|gde|kak|in|at|for|the|a|to|of|on|uchun|qayerda|kaki[a-z]*|est|qanday|bor|what|are|is|there|how|mne|mojno|tashkent.*|toshkent.*)$/;
  const INTENT = [['contact', /^(bron|zabron|telefon|phone|nomer|kontakt|contact|book|pozvon|svyaz|aloqa)/], ['coach', /^(trener|murabbiy|coach|trenir)/], ['tour', /^(turnir|tournament)/], ['court', /^(kort|court)/], ['club', /^(klub|club)/]];
  // Слова о времени у турниров — не название, а отбор по дате: «текущие», «ближайшие», «прошедшие»
  const SOON = /^(idut|budut|tekush|seychas|seichas|blija|predstoya|budush|aktualn|skoro|segodnya|joriy|hozir|yaqin|bugun|kelgusi|kelayotgan|current|now|upcoming|next|nearest|soon|today)/, PAST = /^(proshed|proshl|zaversh|otgan|past|previous|finished)/;
  const today = () => new Date(Date.now() + 5 * 36e5).toISOString().slice(0, 10);
  const byDate = list => {   // турниры: сначала ближайшие, потом прошедшие от новых к старым
    const now = today(), up = e => e.x.t >= now;
    return [...list.filter(up).sort((a, b) => a.x.t.localeCompare(b.x.t)), ...list.filter(e => !up(e)).sort((a, b) => b.x.t.localeCompare(a.x.t))];
  };
  // Вопросы о часах и цене ведут к списку кортов с нужным фильтром: «24/7», «круглосуточно», «открыто сейчас», «сколько стоит», «РТШОР цена», «где поиграть»
  const H24 = /24\s*[\/хx]\s*7|24\s*(час|ч(?![а-я])|soat|hour|h\b)|круглосуточ|kecha.?kunduz|round.?the.?clock|non.?stop|нон.?стоп/i, H24W = /^(24|7|chas|ch|soat|hours?|h|kruglosutoch.*|kecha|kunduz|round|the|clock|nonstop|non|stop)$/;
  const OPEN = /^(otkryt|rabota|open|ochiq|ishla)/, NOW = /^(seychas|seichas|now|hozir)/;
  const PRICE = /^(tseny?$|tsen[auey]$|tsenoy$|tsenni|stoim|stoit|pochy?[eo]m|narx|narh|qancha|price|prices|cost|much|tarif|prays|deshev|arzon|cheap)/, PRICE_W = /^(skolk|turadi)/, PLAY = /^(poigr|sygr|igrat|arend|oynash|oynay|play|rent)$|^(poigr|sygr|arend)/;
  const topic = (text, raw) => {
    const words = raw.filter(w => !STOP.test(w));
    if (words.some(w => /^(turnir|tournament|trener|murabbiy|coach)/.test(w))) return null;   // «сколько стоит турнир» — к турнирам
    const kind = H24.test(text) ? 'h24' : words.some(w => NOW.test(w)) && words.some(w => OPEN.test(w)) ? 'now' : words.some(w => PRICE.test(w)) ? 'price' : words.some(w => PLAY.test(w)) ? 'play' : '';
    if (!kind) return null;
    const rest = words.filter(w => !INTENT.some(([, re]) => re.test(w)) && !OPEN.test(w) && !NOW.test(w) && !PRICE.test(w) && !PRICE_W.test(w) && !PLAY.test(w) && !(kind === 'h24' && H24W.test(w)) && !/^(kort|court)/.test(w)).map(qFold);
    const by = (list, fuzzy) => list.filter(e => rest.every(w => e.h.some(h => wordHit(w, h, fuzzy))));
    let pool = INDEX.filter(e => e.g === 0 && !e.x.off);
    if (kind === 'h24') pool = pool.filter(e => e.x.h24);
    if (kind === 'price') pool = pool.filter(e => e.x.p);
    if (kind === 'play') pool = pool.filter(e => e.x.c?.length);
    let list = by(pool, false); if (!list.length) list = by(pool, true);
    if (kind === 'price') list.sort((a, b) => a.x.pm - b.x.pm);
    if (rest.length && !list.length) return null;
    const base = typeof City !== 'undefined' && City.id && City.id !== 'uz' ? `/courts/${City.id}/` : '/courts/';   // город человека, как ссылки «Корты» в city.js
    const LINK = {h24: [base + '?f=24h', ['Корты 24/7', '24/7 kortlar', 'Courts open 24/7'], ['Открыты круглосуточно', 'Kecha-kunduz ochiq', 'Open around the clock']],
      now: [base + '?f=now', ['Корты, открытые сейчас', 'Hozir ochiq kortlar', 'Courts open now'], ['Список по часам работы на сегодня', 'Bugungi ish vaqti bo‘yicha ro‘yxat', 'Listed by today’s opening hours']],
      price: [base + '?sort=price', ['Корты по цене', 'Kortlar narx bo‘yicha', 'Courts by price'], ['Сначала дешевле', 'Avval arzonroq', 'Cheapest first']],
      play: [base, ['Корты', 'Kortlar', 'Courts'], ['Адреса, фото, карта и бронь', 'Manzillar, suratlar, xarita va bron', 'Addresses, photos, map and booking']]}[kind];
    return {kind, list: kind === 'now' ? [] : list.slice(0, rest.length ? 8 : 6), link: rest.length && kind !== 'now' ? null : LINK};
  };
  const bare = raw => raw.filter(w => !STOP.test(w) && !INTENT.some(([, re]) => re.test(w)) && !PRICE.test(w) && !PRICE_W.test(w)).map(qFold);   // без слов-намерений и предлогов
  function ask(raw) {
    const words = raw.filter(w => !STOP.test(w)), hit = INTENT.find(([, re]) => words.some(w => re.test(w)));
    if (!hit) return null;
    const kind = hit[0], when = kind === 'tour' && (words.some(w => SOON.test(w)) ? 1 : words.some(w => PAST.test(w)) ? -1 : 0);
    const rest = bare(when ? raw.filter(w => !SOON.test(w) && !PAST.test(w)) : raw);
    const all = (list, key, fuzzy) => list.filter(e => rest.every(w => e[key].some(h => wordHit(w, h, fuzzy))));
    const first = (...tries) => { for (const f of tries) { const r = f(); if (r.length) return r; } return []; };
    const g = {contact: [0, 2], coach: [2], tour: [4], court: [0], club: [1]}[kind];
    let pool = INDEX.filter(e => g.includes(e.g) && (kind !== 'tour' || e.x.t) && (kind !== 'contact' || e.x.c?.length));
    if (kind === 'contact' && !rest.length) pool = pool.filter(e => e.g === 0);
    if (when) pool = pool.filter(e => when > 0 ? e.x.t >= today() : e.x.t < today());
    let list = kind === 'contact' ? first(() => all(pool, 'n', false), () => all(pool, 'n', true), () => all(pool.filter(e => e.g === 0), 'h', false)) : first(() => all(pool, 'h', false), () => all(pool, 'h', true));
    if (kind === 'tour') list = byDate(list).slice(0, 8); else list.sort((a, b) => (a.x.off || 0) - (b.x.off || 0));
    return list.length ? {kind, list} : null;
  }
  const contacts = x => `<div class="ss-ct">${x.c.map(([u, t]) => `<a href="${esc(u)}"${u.startsWith('tel:') ? '' : ' target="_blank" rel="noopener"'}>${esc(t || 'Telegram')}</a>`).join('')}</div>`;
  function run() {
    const raw = qWords(input.value), words = raw.map(qFold);
    tips.hidden = !!words.length;
    if (!words.length || !INDEX) { res.innerHTML = ''; return; }
    const t = topic(input.value.toLowerCase(), raw);
    if (t) {
      const img = (DATA_PAGES.find(x => x.url === '/courts/') || {}).img;
      const link = t.link ? `<a href="${t.link[0]}">${pic(img, T(...t.link[1]))}<span><b>${esc(T(...t.link[1]))}</b><small>${esc(T(...t.link[2]))}</small></span></a>` : '';
      res.innerHTML = link + (t.list.length ? `<h3>${T(...GROUPS[0])}</h3>` + t.list.map(e => t.kind === 'price' ? row(e).replace(/<small>.*?<\/small>/, `<small>${esc(name(e.x.p))}</small>`) : row(e)).join('') : '');
      return;
    }
    const a = ask(raw);
    if (a) {
      const part = (i, h) => { const l = a.list.filter(e => e.g === i); return l.length ? `<h3>${h}</h3>` + l.map(e => row(e) + (a.kind === 'contact' ? contacts(e.x) : '')).join('') : ''; };
      res.innerHTML = a.kind === 'tour' ? part(4, T(...GROUPS[5])) : part(0, T(...GROUPS[0])) + part(1, T(...GROUPS[1])) + part(2, T(...GROUPS[2]));
      return;
    }
    const find = (q, fuzzy) => q.length ? INDEX.filter(e => q.every(w => e.h.some(h => wordHit(w, h, fuzzy)))) : [];
    let hits = []; for (const q of [words, bare(raw)]) for (const fuzzy of [false, true]) if (!hits.length) hits = find(q, fuzzy);
    if (!hits.length) { tips.hidden = false; res.innerHTML = `<p class="ss-empty">${T('Ничего не нашлось. Попробуйте другое слово.', 'Hech narsa topilmadi. Boshqa so‘z bilan urinib ko‘ring.', 'Nothing found. Try another word.')}</p>`; return; }
    res.innerHTML = [4, 0, 1, 2, 5, 3].map(i => { const gr = GROUPS[i];
      let list = hits.filter(e => (e.x.t ? 5 : e.g) === i);
      if (i === 5) list = byDate(list).slice(0, 5);
      if (i === 3) list = list.sort((a, b) => b.x.d.localeCompare(a.x.d)).slice(0, 8);
      return list.length ? `<h3>${T(...gr)}</h3>${list.map(row).join('')}` : '';
    }).join('');
  }
  input.addEventListener('input', run);
  tips.addEventListener('click', e => { const b = e.target.closest('button'); if (b) { input.value = b.textContent; input.focus(); load()?.then(run); run(); res.scrollTop = 0; } });
  input.addEventListener('keydown', e => { if (e.key === 'Enter') { e.preventDefault(); res.querySelector('a')?.click(); } });
  res.addEventListener('click', e => {
    const a = e.target.closest('a'); if (!a) return;
    // На главной корт открывается в своей карточке, публикация — прокруткой к ней.
    if (a.dataset.court && typeof openCourtDetails === 'function' && typeof COURTS !== 'undefined') {
      const c = COURTS.find(c => c.id === a.dataset.court); if (c) { e.preventDefault(); dlg.close(); openCourtDetails(c); }
    } else if (a.dataset.post) {
      e.preventDefault(); dlg.close(); document.getElementById(a.dataset.post).scrollIntoView({behavior: 'smooth', block: 'start'}); history.replaceState(history.state, '', '#' + a.dataset.post);
    }
  });
  const open = btn => {
    opener = btn || null;
    title.textContent = T('Поиск по сайту', 'Saytdan qidirish', 'Search the site');
    close.setAttribute('aria-label', T('Закрыть', 'Yopish', 'Close'));
    input.placeholder = T('Корт, клуб, тренер, турнир', 'Kort, klub, murabbiy, turnir', 'Court, club, coach, tournament');
    tips.innerHTML = T(...TIPS).map(t => `<button type="button">${esc(t)}</button>`).join(''); tips.hidden = !!input.value.trim();
    dlg.showModal(); input.focus(); input.select();
    load()?.then(run);
  };
  close.onclick = () => dlg.close();
  // Safari: поле type=search забирает Esc себе, и окно не закрывается — закрываем явно.
  dlg.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); dlg.close(); } });
  dlg.addEventListener('close', () => opener?.focus({preventScroll: true}));
  dlg.addEventListener('click', e => { if (e.target !== dlg) return; const r = dlg.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) dlg.close(); });
  document.querySelectorAll('.ss-open').forEach(b => { b.setAttribute('aria-haspopup', 'dialog'); b.addEventListener('click', () => open(b)); });
  document.addEventListener('keydown', e => {
    if (document.querySelector('dialog[open]')) return;
    if ((e.key === 'k' && (e.metaKey || e.ctrlKey)) || (e.key === '/' && !e.target.closest('input, textarea, select, [contenteditable]'))) { e.preventDefault(); open(document.querySelector('.ss-open')); }
  });
  document.addEventListener('langchange', () => { if (dlg.open) run(); });
})();
