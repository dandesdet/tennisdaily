// Город или вся страна (uz): один переключатель на главную (шапка и панель кортов) и страницы кортов. Кнопка — любой [data-city-btn], меню общее.
// На /courts/<город>/ город задает адрес страницы, /courts/ — вся страна. Выбор в меню там открывает страницу другого города.
// Ссылки «Корты» (/courts/) на всех страницах ведут на город человека; data-all оставляет ссылку на всю страну.
// Первый визит: город подсказывает адрес сети через Worker (worker/stats.js, /geo), разрешение не нужно. Выбор человека хранится в localStorage («td-city») и важнее.
// Новый город: строка в LIST и city у кортов в index.html. Эти же названия читает scripts/build_courts_json.py.
const City = (() => {
  const LIST = {
    "tashkent": {"n": ["Ташкент", "Toshkent", "Tashkent"], "in": ["в Ташкенте", "Toshkentda", "in Tashkent"], "ll": [41.3113, 69.2798]},
    "samarkand": {"n": ["Самарканд", "Samarqand", "Samarkand"], "in": ["в Самарканде", "Samarqandda", "in Samarkand"], "ll": [39.6547, 66.9597]},
    "bukhara": {"n": ["Бухара", "Buxoro", "Bukhara"], "in": ["в Бухаре", "Buxoroda", "in Bukhara"], "ll": [39.7747, 64.4286]},
    "namangan": {"n": ["Наманган", "Namangan", "Namangan"], "in": ["в Намангане", "Namanganda", "in Namangan"], "ll": [40.9983, 71.6726]},
    "andijan": {"n": ["Андижан", "Andijon", "Andijan"], "in": ["в Андижане", "Andijonda", "in Andijan"], "ll": [40.7821, 72.3442]},
    "fergana": {"n": ["Фергана", "Farg‘ona", "Fergana"], "in": ["в Фергане", "Farg‘onada", "in Fergana"], "ll": [40.3864, 71.7864]},
    "karshi": {"n": ["Карши", "Qarshi", "Karshi"], "in": ["в Карши", "Qarshida", "in Karshi"], "ll": [38.8606, 65.7891]},
    "navoi": {"n": ["Навои", "Navoiy", "Navoi"], "in": ["в Навои", "Navoiyda", "in Navoi"], "ll": [40.0844, 65.3792]},
    "nukus": {"n": ["Нукус", "Nukus", "Nukus"], "in": ["в Нукусе", "Nukusda", "in Nukus"], "ll": [42.4600, 59.6166]},
    "jizzakh": {"n": ["Джизак", "Jizzax", "Jizzakh"], "in": ["в Джизаке", "Jizzaxda", "in Jizzakh"], "ll": [40.1158, 67.8422]},
    "termez": {"n": ["Термез", "Termiz", "Termez"], "in": ["в Термезе", "Termizda", "in Termez"], "ll": [37.2242, 67.2783]},
    "bekabad": {"n": ["Бекабад", "Bekobod", "Bekabad"], "in": ["в Бекабаде", "Bekobodda", "in Bekabad"], "ll": [40.2208, 69.2697]}
  };
  const ALL = {"n": ["Весь Узбекистан", "Butun O‘zbekiston", "All Uzbekistan"], "in": ["в Узбекистане", "O‘zbekistonda", "in Uzbekistan"], "ll": [41.3113, 69.2798]};
  const at = k => LIST[k] || ALL, ok = k => !!LIST[k] || k === 'uz', path = location.pathname.match(/^\/courts\/(?:([a-z]+)\/)?(?:index\.html)?$/);
  const page = path && (path[1] ? LIST[path[1]] && path[1] : 'uz');   // страница кортов: ключ города или uz
  const KEY = 'td-city', GEO = 'https://tennisdaily-stats.danya2a01.workers.dev/geo';
  const get = (s, k) => { try { return s.getItem(k); } catch (e) { return null; } }, put = (s, k, v) => { try { s.setItem(k, v); } catch (e) {} };
  const L = a => a[Math.max(0, ['ru', 'uz', 'en'].indexOf(document.documentElement.lang))];
  const asked = new URLSearchParams(location.search).get('city');
  let moved = false, id = page || (ok(asked) ? asked : ok(get(localStorage, KEY)) ? get(localStorage, KEY) : 'tashkent');

  // Ближайший город из списка, не дальше 100 км
  const near = ll => { const km = c => Math.hypot(c[0] - ll[0], (c[1] - ll[1]) * Math.cos(ll[0] * Math.PI / 180)) * 111;
    const [k, c] = Object.entries(LIST).sort((a, b) => km(a[1].ll) - km(b[1].ll))[0]; return km(c.ll) < 100 ? k : null; };
  function paint() {
    document.querySelectorAll('[data-city-btn]').forEach(b => { b.querySelector('.city-n').textContent = L(at(id).n);
      b.setAttribute('aria-label', `${L(['Город', 'Shahar', 'City'])}: ${L(at(id).n)}`); });
    document.documentElement.dataset.city = id;
    document.querySelectorAll('a[href="/courts/"]:not([data-all]),a[data-courts]').forEach(a => { a.dataset.courts = ''; a.setAttribute('href', id === 'uz' ? '/courts/' : `/courts/${id}/`); });
  }
  function set(k, keep = true, query = '') {
    if (!ok(k)) return;
    if (keep && !(page && k === 'uz')) put(localStorage, KEY, k);
    moved = true;
    if (k === id) return;
    if (page) { location.href = (k === 'uz' ? '/courts/' : `/courts/${k}/`) + query; return; }
    id = k;
    const u = new URL(location.href); if (u.searchParams.has('city')) { u.searchParams.delete('city'); history.replaceState(history.state, '', u); }
    paint(); document.dispatchEvent(new Event('citychange'));
  }

  // Меню лежит в body: шапка и строка фильтров обрезали бы его
  let menu = null, opener = null;
  const place = () => { menu.style.maxHeight = ''; const r = opener.getBoundingClientRect(), h = menu.offsetHeight, below = innerHeight - r.bottom - 16, above = r.top - 16, down = h <= below || below >= above;
    menu.style.maxHeight = Math.max(140, down ? below : above) + 'px';
    menu.style.top = (down ? r.bottom + 8 : r.top - menu.offsetHeight - 8) + 'px'; menu.style.left = Math.max(8, Math.min(r.left, innerWidth - menu.offsetWidth - 8)) + 'px'; };
  function close(focus) { if (!opener) return; menu.hidden = true; opener.setAttribute('aria-expanded', 'false'); if (focus) opener.focus({preventScroll: true}); opener = null; }
  function open(btn) {
    if (!menu) {
      menu = document.createElement('div'); menu.className = 'city-menu'; menu.setAttribute('role', 'menu'); document.body.append(menu);
      menu.addEventListener('click', e => { const b = e.target.closest('[data-city]'); if (b) { close(true); set(b.dataset.city); } });
      menu.addEventListener('keydown', e => {
        const items = [...menu.children], i = items.indexOf(document.activeElement), d = {ArrowDown: 1, ArrowUp: -1}[e.key];
        if (d) { e.preventDefault(); items[(i + d + items.length) % items.length].focus(); } else if (e.key === 'Tab') close();
      });
    }
    menu.innerHTML = [['uz', ALL], ...Object.entries(LIST)].map(([k, c]) => `<button type="button" role="menuitemradio" data-city="${k}" aria-checked="${k === id}">${L(c.n)}</button>`).join('');
    opener = btn; menu.hidden = false; btn.setAttribute('aria-expanded', 'true'); place();
    menu.querySelector('[aria-checked="true"]').focus({preventScroll: true});
  }
  document.addEventListener('click', e => {
    const b = e.target.closest('[data-city-btn]');
    if (b) { const was = opener; close(); if (was !== b) open(b); } else if (!e.target.closest('.city-menu')) close();
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && opener) close(true); });
  addEventListener('resize', () => close()); addEventListener('scroll', e => { if (opener && e.target !== menu) place(); }, {passive: true, capture: true});
  document.addEventListener('langchange', () => { close(); paint(); });

  // Город по сети спрашиваем раз за вкладку и только без выбора человека; из-за рубежа и при ошибке остается Ташкент
  if (!page && !ok(asked) && !ok(get(localStorage, KEY))) {
    const use = ll => { const k = Array.isArray(ll) && near(ll); if (k && !moved) set(k, false); };
    const ready = f => document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', f) : f();
    const saved = get(sessionStorage, 'td-geo');
    if (saved) ready(() => use(JSON.parse(saved)));
    else fetch(GEO, {signal: AbortSignal.timeout?.(4000)}).then(r => r.ok ? r.json() : null).then(j => {
      if (!j) return; const ll = j.country === 'UZ' && Number.isFinite(j.lat) ? [j.lat, j.lon] : null;
      put(sessionStorage, 'td-geo', JSON.stringify(ll)); ready(() => use(ll));
    }).catch(() => {});
  }
  document.addEventListener('DOMContentLoaded', paint);   // ссылки ниже шапки
  const button = cls => `<button type="button" class="city-btn${cls ? ' ' + cls : ''}" data-city-btn aria-haspopup="menu" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/></svg><span class="city-n">${L(at(id).n)}</span><svg class="city-v" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m7 10 5 5 5-5"/></svg></button>`;
  return {LIST, set, near, paint, button, get id() { return id; }, get home() { return id === 'tashkent'; }, get ll() { return at(id).ll; }, get name() { return L(at(id).n); }, get at() { return L(at(id).in).replace(' ', '\u00a0'); },
    atAll: i => at(id).in[i].replace(' ', '\u00a0'), has: c => id === 'uz' || (c.city || 'tashkent') === id};
})();
