// Панель поиска кортов: поле, число найденных, сортировка и фильтры. Одна на главную и /courts/, стили — styles/editorial.css («Панель кортов»).
// Внутри группы условия складываются по «или», между группами — по «и». Покрытие и тип проверяет страница на одной и той же площадке.
const CourtPanel = (() => {
  const f = {now: false, h24: false, S: new Set(), K: new Set()};
  const GROUPS = [
    [['Время', 'Vaqt', 'Hours'], [['now', 'Открыто сейчас', 'Hozir ochiq', 'Open now'], ['24h', '24/7', '24/7', '24/7']]],
    [['Покрытие', 'Qoplama', 'Surface'], [['h', 'Хард', 'Hard', 'Hard'], ['c', 'Грунт', 'Grunt', 'Clay'], ['k', 'Ковер', 'Gilam', 'Carpet'], ['p', 'Паркет', 'Parket', 'Parquet']]],
    [['Тип', 'Turi', 'Type'], [['i', 'Зал', 'Zal', 'Indoor'], ['d', 'Купол', 'Gumbaz', 'Air dome'], ['r', 'Навес', 'Ayvon', 'Covered'], ['o', 'Улица', 'Ochiq', 'Outdoor']]]
  ];
  const setOf = k => 'hckp'.includes(k) ? f.S : f.K;
  const has = k => k === 'now' ? f.now : k === '24h' ? f.h24 : setOf(k).has(k);
  const put = (k, on) => { if (k === 'now') f.now = on; else if (k === '24h') f.h24 = on; else setOf(k)[on ? 'add' : 'delete'](k); };
  const keys = () => GROUPS.flatMap(([, o]) => o.map(([k]) => k)).filter(has);
  const kinds = (s, k, x = f) => (!x.S.size || x.S.has(s)) && (!x.K.size || x.K.has(k));   // одна площадка: и покрытие, и тип
  const st = {sort: '', me: null, wait: false, fail: false};
  const $ = id => document.getElementById(id);
  let o = {}, L = a => a[0], built = null, ready = false, timer = 0, failTimer = 0;
  const text = () => $('csearch').value.trim();
  const active = () => keys().length > 0;

  const km = v => v < 1 ? `${Math.max(50, Math.round(v * 20) * 50)} ${L(['м', 'm', 'm'])}` : `${(Math.round(v * 10) / 10).toLocaleString(L(['ru', 'uz', 'en']))} ${L(['км', 'km', 'km'])}`;
  const sum = p => { const n = p.toLocaleString('ru').replace(/\s/g, '\u00a0'); return L([`от ${n} сум в час`, `soatiga ${n} so‘mdan`, `from ${p.toLocaleString('en')} sum/h`]); };
  const places = n => { const ru = n % 10 === 1 && n % 100 !== 11 ? 'локация' : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'локации' : 'локаций';
    return L([`${n} ${ru}`, `${n} ta joy`, `${n} ${n === 1 ? 'location' : 'locations'}`]); };
  // Точка, от которой считаем расстояние: «рядом со мной», иначе ориентир или адрес из запроса
  const from = () => st.sort === 'near' && st.me || o.point?.() || null;
  const compare = (a, b) => { const p = from();
    return st.sort === 'price' ? (o.price(a) ?? 1e12) - (o.price(b) ?? 1e12) : p ? o.dist(a.ll, p) - o.dist(b.ll, p) : 0; };
  const extra = c => { const p = from(), t = st.sort === 'price' ? o.price(c) && sum(o.price(c)) : p && c.ll?.length && km(o.dist(c.ll, p));
    return t ? `<span class="ckm">${t}</span>` : ''; };

  let topTimer = 0;
  function toTop() {
    const list = $(o.list).getBoundingClientRect().top, edge = $('cpanel').getBoundingClientRect();
    if ($('cpanel').classList.contains('stuck') && list < edge.bottom) scrollBy({top: list - edge.bottom - 8, behavior: 'instant'});
  }
  function change() {
    clearInterval(timer);
    if (f.now) timer = setInterval(o.apply, 60e3);   // «Открыто сейчас» меняется вместе с часами
    o.apply();
    // Панель прилипла, список уже прокручен: показываем результат с начала
    toTop(); clearTimeout(topTimer); topTimer = setTimeout(toTop, 400);   // второй раз — когда выехала шапка
  }
  function reset() { keys().forEach(k => put(k, false)); $('csearch').value = ''; o.query(''); change(); }
  // Плашка вида корта в списке: остаются только эти фильтры, поиск очищен
  function only(ks) {
    keys().forEach(k => put(k, false)); ks.forEach(k => put(k, true)); $('csearch').value = ''; o.query(''); change();
    $('cfilt').querySelector('[aria-pressed="true"]')?.focus({preventScroll: true});
  }
  function setSort(s) {
    st.sort = st.sort === s ? '' : s; st.fail = false;
    if (st.sort === 'near' && !st.me) {
      const fail = () => { st.wait = false; st.fail = true; if (st.sort === 'near') st.sort = ''; clearTimeout(failTimer); failTimer = setTimeout(() => { st.fail = false; toast(); }, 8e3); change(); };
      if (!navigator.geolocation) return fail();
      st.wait = true;
      navigator.geolocation.getCurrentPosition(p => { st.me = [p.coords.latitude, p.coords.longitude]; st.wait = false; const c = City.near(st.me); if (c && c !== City.id && City.id !== 'uz') City.set(c, true, '?sort=near'); change(); }, fail, {timeout: 15000, maximumAge: 3e5});
    }
    change();
  }

  // Подсказки под полем: стрелки и Enter, касание или щелчок. Выбор подставляет название и сразу ищет по нему
  let tips = [], at = -1;
  function hints(open) {
    const el = $('chints'), input = $('csearch'), n = c => { const ru = c % 10 === 1 && c % 100 !== 11 ? 'корт' : [2, 3, 4].includes(c % 10) && ![12, 13, 14].includes(c % 100) ? 'корта' : 'кортов';
      return L([`${c} ${ru}`, `${c} ta kort`, `${c} ${c === 1 ? 'court' : 'courts'}`]); };
    tips = open && text() ? o.hints(text()).filter(h => h.t !== text()) : []; at = -1;
    el.replaceChildren(...tips.map((h, i) => {
      const li = document.createElement('li'), b = document.createElement('span'), s = document.createElement('small');
      li.id = 'chint-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
      b.textContent = h.t; s.textContent = !h.n ? L(['нет с фильтрами', 'filtrlarda yo‘q', 'none with filters']) : h.court ? L(['корт', 'kort', 'court']) : n(h.n);
      li.append(b, s); return li;
    }));
    el.setAttribute('aria-label', L(['Подсказки', 'Takliflar', 'Suggestions']));
    el.hidden = !tips.length; input.setAttribute('aria-expanded', !!tips.length); input.removeAttribute('aria-activedescendant');
  }
  function move(d) {
    at = at < 0 && d < 0 ? tips.length - 1 : (at + d + tips.length) % tips.length;
    [...$('chints').children].forEach((li, i) => { li.setAttribute('aria-selected', i === at); if (i === at) li.scrollIntoView({block: 'nearest'}); });
    $('csearch').setAttribute('aria-activedescendant', 'chint-' + at);
  }
  function pick(i) { const input = $('csearch'); input.value = tips[i].t; o.query(input.value); hints(false); input.blur(); change(); }

  function build() {
    $('cfilt').innerHTML = `<div class="cp-g">${City.button('cp-city')}</div>` + GROUPS.map(([g, opts]) => `<div class="cp-g" role="group" aria-label="${L(g)}">${opts.map(([k, ...n]) => `<button type="button" data-k="${k}">${'hckp'.includes(k) ? `<i class="${k}"></i>` : ''}${L(n)}</button>`).join('')}</div>`).join('');
    $('csort').innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 5v14m-3.5-3.5L8 19l3.5-3.5M16 19V5m-3.5 3.5L16 5l3.5 3.5"/></svg>`
      + [['near', 'Рядом со мной', 'Menga yaqin', 'Near me'], ['price', 'Дешевле', 'Arzonroq', 'Cheapest']].map(([k, ...n]) => `<button type="button" data-s="${k}">${L(n)}</button>`).join('');
    $('csort').setAttribute('aria-label', L(['Сортировка', 'Saralash', 'Sort']));
    $('csearch').placeholder = L(['Корт, район или ориентир', 'Kort, tuman yoki mo‘ljal', 'Court, district or landmark']);
    $('csearch').setAttribute('aria-label', L(['Поиск корта', 'Kort qidirish', 'Search courts']));
    $('cfindX').setAttribute('aria-label', L(['Очистить поле', 'Maydonni tozalash', 'Clear the field']));
    $('cfindShare').setAttribute('aria-label', L(['Поделиться ссылкой на поиск', 'Qidiruv havolasini ulashish', 'Share a link to this search']));
  }
  // Сообщение под панелью лежит поверх страницы, поэтому карта и список не сдвигаются
  let shown = 1, busy = false;
  function toast() {
    const el = $('cempty'), none = !shown && !busy;
    const t = st.wait ? L(['Определяем, где вы…', 'Joylashuvingiz aniqlanmoqda…', 'Finding your location…'])
      : st.fail ? L(['Не получилось узнать, где вы. Разрешите доступ к геопозиции в браузере.', 'Joylashuvni aniqlab bo‘lmadi. Brauzerda geolokatsiyaga ruxsat bering.', 'Couldn’t get your location. Allow location access in the browser.'])
      : busy ? L(['Ищем адрес…', 'Manzil qidirilmoqda…', 'Looking up the address…'])
      : none ? L(['Ничего не нашлось.', 'Hech narsa topilmadi.', 'Nothing found.']) : '';
    el.querySelector('span').textContent = t;
    el.querySelector('button').textContent = L(['Сбросить', 'Tozalash', 'Reset']);
    el.querySelector('button').hidden = !none || st.wait || st.fail;
    el.hidden = !t;
  }
  function render(n, wait = false) {
    const lang = L(['ru', 'uz', 'en']);
    if (built !== lang) { build(); built = lang; }
    shown = n; busy = wait;
    document.querySelectorAll('#cfilt [data-k]').forEach(b => b.setAttribute('aria-pressed', has(b.dataset.k)));
    // Фильтр, под который в городе подходят все корты или ни один, ничего не меняет: прячем
    const pool = o.pool(), some = f => { const m = pool.filter(f).length; return m > 0 && m < pool.length; };
    document.querySelectorAll('#cfilt [data-k]').forEach(b => { const k = b.dataset.k;
      b.hidden = !has(k) && !(k === 'now' ? pool.some(c => c.h) : k === '24h' ? some(c => c.h24) : some(c => c.t.some(t => t.includes(k)))); });
    document.querySelectorAll('#cfilt .cp-g[role]').forEach(g => { g.hidden = !g.querySelector('button:not([hidden])'); });
    $('csort').querySelector('[data-s="price"]').hidden = !pool.some(c => c.p); $('csort').hidden = pool.length < 2;
    document.querySelectorAll('#csort button').forEach(b => b.setAttribute('aria-pressed', st.sort === b.dataset.s));
    $('ccount').textContent = places(n);
    $('cfindX').hidden = !$('csearch').value;
    $('cfindShare').classList.toggle('on', !!(o.share && (text() || active() || st.sort)));
    toast();
    if (!ready) return;
    const u = new URL(location.href), set = (k, v) => v ? u.searchParams.set(k, v) : u.searchParams.delete(k);
    set('q', text()); set('f', keys().join('-')); set('sort', st.sort);
    if (u.href !== location.href) history.replaceState(history.state, '', u);
  }
  // ?q=…&f=c-i&sort=price; прежние ссылки ?f=hi («хард в зале») тоже работают
  function restore() {
    const p = new URLSearchParams(location.search), q = (p.get('q') || '').slice(0, 100), s = p.get('sort');
    (p.get('f') || '').split('-').forEach(t => { if (t === 'now' || t === '24h') put(t, true); else if (/^([hckp][idro]?|[idro])$/.test(t)) [...t].forEach(k => put(k, true)); });
    if (q) { $('csearch').value = q; o.query(q); }
    ready = true;
    if (s === 'near' || s === 'price') setTimeout(() => setSort(s)); else if (f.now) change();
    return !!(q || active() || s);
  }

  // Прилипание: панель встает под шапку, а когда шапка уезжает — под самый верх
  function stick() {
    const head = document.querySelector('.head'), panel = $('cpanel');
    const put = () => { const top = head ? Math.max(0, Math.round(head.getBoundingClientRect().bottom + 8)) : 0;
      panel.style.setProperty('--stick', top + 'px');
      panel.classList.toggle('stuck', scrollY > 0 && panel.getBoundingClientRect().top <= top + 1); };
    let run = 0; const follow = () => { put(); if (run) requestAnimationFrame(follow); };
    addEventListener('scroll', put, {passive: true}); addEventListener('resize', put);
    head?.addEventListener('transitionrun', e => { if (e.target === head && !run) { run = 1; follow(); } });
    ['transitionend', 'transitioncancel'].forEach(t => head?.addEventListener(t, e => { if (e.target === head) { run = 0; put(); } }));
    put();
  }
  function init(options) {
    o = options; L = o.tx;
    const input = $('csearch'), panel = $('cpanel'), meta = $('cmeta'), phone = matchMedia('(max-width:700px)');
    input.oninput = () => { o.query(input.value); change(); hints(true); };
    input.onfocus = () => hints(true); input.onblur = () => hints(false);
    input.onkeydown = e => {
      if (e.isComposing) return;
      if (tips.length && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) { e.preventDefault(); move(e.key === 'ArrowDown' ? 1 : -1); }
      else if (e.key === 'Enter' && at >= 0) { e.preventDefault(); pick(at); }
      else if (e.key === 'Escape' && tips.length) { e.preventDefault(); hints(false); }
      else if (e.key === 'Escape' || e.key === 'Enter') input.blur();
    };
    $('chints').onmousedown = e => e.preventDefault();   // поле не теряет фокус раньше выбора
    $('chints').onclick = e => { const li = e.target.closest('li'); if (li) pick([...li.parentNode.children].indexOf(li)); };
    $('cfindX').onclick = () => { input.value = ''; o.query(''); change(); hints(false); input.focus(); };
    $('cfindShare').onclick = e => { e.stopPropagation(); o.share?.($('cfindShare')); };
    $('cfilt').onclick = e => { const b = e.target.closest('[data-k]'); if (b) { put(b.dataset.k, !has(b.dataset.k)); change(); b.scrollIntoView({block: 'nearest', inline: 'nearest'}); } };
    $('csort').onclick = e => { const b = e.target.closest('button'); if (b) setSort(b.dataset.s); };
    $('cempty').querySelector('button').onclick = reset;
    // Телефон: прилипают только поле и фильтры, число и сортировка остаются под панелью
    const place = () => phone.matches ? panel.after(meta) : panel.querySelector('.cp-row').append(meta);
    place(); phone.addEventListener('change', place);
    stick();
  }
  return {f, st, kinds, active, compare, extra, render, restore, init, keys, only, reset};
})();
