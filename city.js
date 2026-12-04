// Город рядом с датой: Ташкент или Фергана. Выбор хранится в localStorage («td-city»).
// Первый визит без выбора: город подсказывает IP (ipapi.co), дальше решает выбор человека.
// В Фергане пока есть только тренеры, поэтому «Тренеры» в меню ведут на /trainers/fergana/.
(() => {
  const today = document.getElementById('today');
  if (!today) return;
  const KEY = 'td-city';
  const C = {
    tashkent: {ru: 'Ташкент', uz: 'Toshkent', en: 'Tashkent', trainers: '/trainers/'},
    fergana: {ru: 'Фергана', uz: 'Farg‘ona', en: 'Fergana', trainers: '/trainers/fergana/'},
  };
  const multi = !!document.querySelector('.langs');  // главная на трёх языках, статичные страницы на русском
  const label = c => multi ? `<span data-ru>${C[c].ru}</span><span data-uz>${C[c].uz}</span><span data-en>${C[c].en}</span>` : C[c].ru;
  const path = location.pathname;
  const pageCity = path.startsWith('/trainers/fergana/') ? 'fergana' : path === '/trainers/' || path === '/trainers/index.html' ? 'tashkent' : null;
  let city = pageCity || (C[localStorage.getItem(KEY)] ? localStorage.getItem(KEY) : 'tashkent');

  const st = document.createElement('style');
  st.textContent = `#today{display:inline-flex;align-items:center}.city{position:relative;display:inline-flex;margin-left:4px}
.city>button{display:inline-flex;align-items:center;gap:2px;min-height:44px;padding:6px 8px;border:0;background:none;border-radius:999px;corner-shape:squircle;font:inherit;color:inherit;cursor:pointer;white-space:nowrap;transition:background .15s,color .15s}
.city>button:hover,.city>button[aria-expanded="true"]{background:var(--soft);color:var(--ink)}
.city>button svg{opacity:0;transition:opacity .15s}.city:hover>button svg,.city>button:focus-visible svg,.city>button[aria-expanded="true"] svg{opacity:1}@media(hover:none){.city>button svg{opacity:1}}
.city-menu{position:fixed;z-index:60;min-width:120px;padding:6px;background:#fff;border-radius:16px;corner-shape:squircle;box-shadow:0 0 0 1px #0000000f,0 8px 24px #0000001f}
.city-menu[hidden]{display:none}
.city-menu [role=menuitemradio]{display:block;width:100%;padding:10px 14px;border:0;background:none;border-radius:10px;corner-shape:squircle;font:inherit;color:var(--ink);text-align:left;white-space:nowrap;cursor:pointer}
.city-menu [role=menuitemradio]:hover,.city-menu [role=menuitemradio]:focus-visible{background:var(--soft);outline:none}
.city-menu [role=menuitemradio][aria-checked="true"]{font-weight:600}`;
  document.head.append(st);

  const box = document.createElement('span');
  box.className = 'city';
  box.innerHTML = `<button type="button" aria-haspopup="menu" aria-expanded="false"><span class="city-n"></span><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg></button>`
  ;
  today.append(box);
  // меню живёт в body: шапка обрезана clip-path и спрятала бы его
  const menu = document.createElement('div');
  menu.className = 'city-menu'; menu.setAttribute('role', 'menu'); menu.hidden = true;
  if (multi) menu.dataset.multi = '1';
  menu.innerHTML = Object.keys(C).map(c => `<button type="button" role="menuitemradio" data-city="${c}">${label(c)}</button>`).join('');
  document.body.append(menu);
  const btn = box.firstElementChild;
  const place = () => { const r = btn.getBoundingClientRect(); menu.style.top = r.bottom + 4 + 'px'; menu.style.left = Math.min(r.left, innerWidth - menu.offsetWidth - 8) + 'px'; };
  addEventListener('resize', () => menu.hidden || place()); addEventListener('scroll', () => menu.hidden || place(), {passive: true});

  const apply = () => {
    box.querySelector('.city-n').innerHTML = label(city);
    menu.querySelectorAll('[data-city]').forEach(b => b.setAttribute('aria-checked', String(b.dataset.city === city)));
    document.documentElement.dataset.city = city;
    // «Тренеры» в меню разделов: на главной это якорь #coaches (тренеры Ташкента)
    document.querySelectorAll('.section-nav a').forEach(a => {
      const h = a.getAttribute('href');
      if (h === '#coaches' || h === '/trainers/' || h === '/trainers/fergana/') {
        if (!a.dataset.home) a.dataset.home = h === '/trainers/fergana/' ? '/trainers/' : h;
        a.setAttribute('href', city === 'fergana' ? C.fergana.trainers : a.dataset.home);
      }
    });
  };
  const close = () => { menu.hidden = true; btn.setAttribute('aria-expanded', 'false'); };
  btn.addEventListener('click', () => {
    const open = menu.hidden; menu.hidden = !open; btn.setAttribute('aria-expanded', String(open)); if (open) place();
    if (open) menu.querySelector('[aria-checked="true"]')?.focus();
  });
  menu.addEventListener('click', e => {
    const b = e.target.closest('[data-city]'); if (!b) return;
    city = b.dataset.city; localStorage.setItem(KEY, city); close(); apply();
    // на странице тренеров города — сразу на страницу выбранного города
    if (pageCity && pageCity !== city) location.href = C[city].trainers;
  });
  document.addEventListener('click', e => { if (!box.contains(e.target) && !menu.contains(e.target)) close(); });
  [box, menu].forEach(el => el.addEventListener('keydown', e => {
    if (e.key === 'Escape') { close(); btn.focus(); }
    if ((e.key === 'ArrowDown' || e.key === 'ArrowUp') && !menu.hidden) {
      const items = [...menu.children], i = items.indexOf(document.activeElement);
      items[(i + (e.key === 'ArrowDown' ? 1 : items.length - 1)) % items.length].focus(); e.preventDefault();
    }
  }));
  apply();

  if (!pageCity && !localStorage.getItem(KEY)) {
    const ctl = new AbortController(); setTimeout(() => ctl.abort(), 3000);
    fetch('https://ipapi.co/json/', {signal: ctl.signal}).then(r => r.ok ? r.json() : null).then(j => {
      if (!j || j.country_code !== 'UZ') return;
      const c = /ferg|farg/i.test(`${j.region || ''} ${j.city || ''}`) ? 'fergana' : 'tashkent';
      localStorage.setItem(KEY, c);
      if (c !== city) { city = c; apply(); }
    }).catch(() => {});
  }
})();
