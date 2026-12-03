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
  const wordHit = (q, w, fuzzy = true) => w.startsWith(q) || prefixLen(q, w) >= Math.max(5, Math.ceil(q.length * .75)) ||
    (fuzzy && q.length >= 4 && (lev1(q, w.slice(0, q.length)) || lev1(q, w)));
  const css = `.ss-dialog{width:min(640px,calc(100% - 24px));max-width:none;max-height:80vh;margin:10vh auto auto;padding:20px 24px 24px;border:0;border-radius:var(--r-inner,12px);corner-shape:squircle;background:var(--paper,#fff);color:var(--ink,#111);box-shadow:0 12px 40px #0004;display:none;flex-direction:column;font:inherit}
.ss-dialog[open]{display:flex}.ss-dialog::backdrop{background:#0007}
.ss-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:8px}.ss-head h2{font-family:inherit;font-size:17px;font-weight:500;line-height:1.3;letter-spacing:normal;margin:0}
.ss-close{display:grid;place-items:center;width:44px;height:44px;margin:-8px -10px -8px 0;padding:0;border:0;border-radius:50%;background:none;color:inherit;cursor:pointer}.ss-close:hover{background:var(--soft,#F4F4F0)}.ss-close svg{width:20px;height:20px}
.ss-close:focus-visible,.ss-res a:focus-visible{outline:2px solid var(--court,#1E4D3A);outline-offset:2px}
.ss-field{display:flex;align-items:center;gap:12px;min-height:56px;margin-top:4px;padding:0 20px;border-radius:999px;background:var(--soft,#F4F4F0)}.ss-field:focus-within{box-shadow:inset 0 0 0 2px var(--court,#1E4D3A)}
.ss-field input{flex:1;min-width:0;border:0;background:none;font-family:inherit;font-size:18px;font-weight:400;line-height:1.3;color:inherit;outline:0}.ss-field input::-webkit-search-cancel-button{display:none}.ss-field svg{flex:none;color:var(--muted,#4F4F4F)}
.ss-res{overflow-y:auto;margin:12px -8px 0;padding:0 8px}.ss-res:empty{display:none}
.ss-res h3{margin:16px 0 4px;font-family:inherit;font-size:13px;font-weight:600;line-height:1.3;letter-spacing:normal;color:var(--muted,#4F4F4F)}
.ss-res a{display:flex;align-items:center;gap:12px;min-height:56px;padding:6px 8px;margin:0 -8px;border-radius:8px;color:inherit;text-decoration:none}.ss-res a:hover{background:var(--soft,#F4F4F0)}
.ss-res img,.ss-res i{flex:none;width:44px;height:44px;border-radius:8px;object-fit:cover;background:var(--soft,#F4F4F0)}
.ss-res b{display:block;font-weight:600}.ss-res small{display:block;color:var(--muted,#4F4F4F);font-size:13px}.ss-empty{margin:16px 0 4px;color:var(--muted,#4F4F4F)}
.ss-open{display:grid;place-items:center;width:44px;height:44px;padding:0;border:0;border-radius:50%;background:none;color:var(--muted,#4F4F4F);cursor:pointer;transition:background .15s,color .15s}.ss-open:hover{color:var(--ink,#111);background:var(--soft,#F4F4F0)}.ss-open:focus-visible{outline:2px solid var(--court,#1E4D3A);outline-offset:2px}`;
  const LANGS = ['ru', 'uz', 'en'];
  const li = () => Math.max(0, LANGS.indexOf(document.documentElement.lang));
  const T = (...v) => v[li()] ?? v[0];
  const esc = t => String(t ?? '').replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'})[c]);
  const ICON = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>';
  const style = document.createElement('style'); style.textContent = css; document.head.append(style);
  const dlg = document.createElement('dialog'); dlg.className = 'ss-dialog'; dlg.setAttribute('aria-labelledby', 'ss-title');
  dlg.innerHTML = `<div class="ss-head"><h2 id="ss-title"></h2><button type="button" class="ss-close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
<label class="ss-field">${ICON}<input type="search" autocomplete="off" enterkeyhint="go"></label><div class="ss-res" aria-live="polite"></div>`;
  document.body.append(dlg);
  const input = dlg.querySelector('input'), res = dlg.querySelector('.ss-res'), title = dlg.querySelector('h2'), close = dlg.querySelector('.ss-close');
  let opener = null, DATA = null, INDEX = null;
  const load = () => DATA || (DATA = fetch('/search.json').then(r => r.json()).then(d => {
    const hay = (...t) => qWords(t.flat().filter(Boolean).join(' ')).map(qFold);
    INDEX = [...d.courts.map(x => ({g: 0, x, h: hay(x.n, x.k)})), ...d.clubs.map(x => ({g: 1, x, h: hay(x.n, x.s)})),
      ...d.coaches.map(x => ({g: 2, x, h: hay(x.n, x.s, x.k)})), ...d.posts.map(x => ({g: 3, x, h: hay(x.n)})), ...(d.pages || []).map(x => ({g: 4, x, h: hay(x.n, x.s, x.k)}))];
  }).catch(() => { DATA = null; }));
  const GROUPS = [['Корты', 'Kortlar', 'Courts'], ['Клубы', 'Klublar', 'Clubs'], ['Тренеры', 'Murabbiylar', 'Coaches'], ['Публикации', 'Maqolalar', 'Posts'], ['Страницы', 'Sahifalar', 'Pages']];
  const MON = [['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'], ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentabr', 'oktabr', 'noyabr', 'dekabr'], ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']];
  const date = d => { const n = +d.slice(8), m = +d.slice(5, 7) - 1, y = d.slice(0, 4) === String(new Date().getFullYear()) ? '' : ' ' + d.slice(0, 4); return T(`${n} ${MON[0][m]}`, `${n}-${MON[1][m]}`, `${n} ${MON[2][m]}`) + y; };
  const pic = src => src ? `<img src="${esc(src)}" alt="" loading="lazy">` : '<i></i>';
  const name = n => Array.isArray(n) ? T(...n) || n[0] : n;
  function row({g, x}) {
    if (g === 3) {
      const here = document.getElementById(x.id) && location.pathname === '/';
      return `<a href="${here ? '#' + x.id : `/?post=${x.id}#${x.id}`}"${here ? ` data-post="${x.id}"` : ''}>${pic(x.img)}<span><b>${esc(name(x.n))}</b><small>${date(x.d)}</small></span></a>`;
    }
    const href = g === 4 ? x.url : ['/courts/', '/clubs/', '/trainers/'][g] + x.id + '/';
    return `<a href="${href}"${g === 0 ? ` data-court="${x.id}"` : ''}>${pic(x.img)}<span><b>${esc(name(x.n))}</b><small>${esc(name(x.s))}</small></span></a>`;
  }
  function run() {
    const words = qWords(input.value).map(qFold);
    if (!words.length || !INDEX) { res.innerHTML = ''; return; }
    const find = fuzzy => INDEX.filter(e => words.every(w => e.h.some(h => wordHit(w, h, fuzzy))));
    let hits = find(false); if (!hits.length) hits = find(true);
    if (!hits.length) { res.innerHTML = `<p class="ss-empty">${T('Ничего не нашлось. Попробуйте другое слово.', 'Hech narsa topilmadi. Boshqa so‘z bilan urinib ko‘ring.', 'Nothing found. Try another word.')}</p>`; return; }
    res.innerHTML = [4, 0, 1, 2, 3].map(i => { const gr = GROUPS[i];
      let list = hits.filter(e => e.g === i);
      if (i === 3) list = list.sort((a, b) => b.x.d.localeCompare(a.x.d)).slice(0, 8);
      return list.length ? `<h3>${T(...gr)}</h3>${list.map(row).join('')}` : '';
    }).join('');
  }
  input.addEventListener('input', run);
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
