// Каталог тренеров /trainers/: поиск, фильтры, сортировка. Разметку и данные (data-* карточек) ставит build_courts_json.py.
// Внутри группы условия складываются через «или», группы между собой — через «и». Выбор хранится в адресе страницы.
// Подключать сразу после списка, без defer: выбор из адреса применяется до первой отрисовки.
(() => {
  const box = document.getElementById('coach-find');
  if (!box) return;
  const $ = s => box.querySelector(s);
  const list = document.querySelector('.coach-cat'), add = list.lastElementChild, all = [...list.querySelectorAll('[data-coach]')];
  const empty = document.getElementById('coach-empty');
  const panel = $('.cf-panel'), opener = $('.cf-open'), search = $('input[type=search]'), sort = $('select'), chips = $('.cf-chips');
  const checks = [...panel.querySelectorAll('input')], groups = [...new Set(checks.map(c => c.name))];
  const T = (ru, uz, en) => `<span data-ru>${ru}</span><span data-uz>${uz}</span><span data-en>${en}</span>`;
  const one = n => n % 10 === 1 && n % 100 !== 11, few = n => [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100);
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ‘’'`ʻʼ]/g, '');
  const names = new Map(all.map(x => [x, norm(x.dataset.name)]));

  function read() {
    const p = new URLSearchParams(location.search);
    checks.forEach(c => { c.checked = (p.get(c.name) || '').split(',').includes(c.value); });
    search.value = p.get('q') || '';
    sort.value = p.get('sort') || '';
    if (sort.selectedIndex < 0) sort.value = '';
  }
  function write() {
    const u = new URL(location.href);
    const set = (k, v) => v ? u.searchParams.set(k, v) : u.searchParams.delete(k);
    groups.forEach(g => set(g, checks.filter(c => c.name === g && c.checked).map(c => c.value).join(',')));
    set('q', search.value.trim()); set('sort', sort.value);
    const s = u.search.replace(/%2C/g, ',');
    if (s !== location.search) history.replaceState(history.state, '', u.pathname + s + u.hash);
    // Ссылка «Все тренеры» на странице тренера возвращает к тому же выбору (scripts/coach-open.js).
    try { sessionStorage.setItem('td-coaches', s); } catch (e) {}
  }
  function render() {
    const on = checks.filter(c => c.checked), words = norm(search.value).split(/\s+/).filter(Boolean);
    const has = (x, c) => (x.dataset[c.name] || '').split(' ').includes(c.value);
    const found = all.filter(x => words.every(w => names.get(x).includes(w)));
    const fits = (x, skip) => groups.every(g => { const want = on.filter(c => c.name === g); return g === skip || !want.length || want.some(c => has(x, c)); });
    const show = found.filter(x => fits(x));
    // Вариант, который при текущем выборе никого не добавит, приглушен; выбранный можно снять всегда.
    checks.forEach(c => { c.disabled = !c.checked && !found.some(x => has(x, c) && fits(x, c.name)); });
    if (sort.value) show.sort((a, b) => b.dataset[sort.value] - a.dataset[sort.value]);
    const n = show.length, next = n ? [...show, add] : [];
    if (next.length !== list.children.length || next.some((x, i) => x !== list.children[i])) list.replaceChildren(...next);
    empty.hidden = n > 0;
    $('.cf-count').innerHTML = T(`${n} ${one(n) ? 'тренер' : few(n) ? 'тренера' : 'тренеров'}`, `${n} nafar murabbiy`, `${n} ${n === 1 ? 'coach' : 'coaches'}`);
    $('.cf-show').innerHTML = n ? T(`Показать ${n} ${one(n) ? 'тренера' : 'тренеров'}`, `${n} nafar murabbiyni ko‘rsatish`, `Show ${n} ${n === 1 ? 'coach' : 'coaches'}`)
      : T('Никого не нашлось', 'Hech kim topilmadi', 'No coaches found');
    $('.cf-show').disabled = !n;
    $('.cf-n').textContent = on.length || ''; $('.cf-n').hidden = !on.length;
    chips.replaceChildren(...on.map(c => {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'cf-chip'; b.value = checks.indexOf(c);
      b.innerHTML = `<span class="vh">${T('Убрать фильтр:', 'Filtrni olib tashlash:', 'Remove filter:')} </span><span class="t">${(c.parentNode.querySelector('template') || c.nextElementSibling).innerHTML}</span><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>`;
      return b;
    }));
    if (on.length) { const r = $('.cf-reset').cloneNode(true); r.hidden = false; r.classList.add('in-row'); chips.append(r); }
    panel.querySelector('.cf-reset').hidden = !on.length;
    write();
  }
  const reset = () => { checks.forEach(c => { c.checked = false; }); search.value = ''; render(); };

  // Одна панель: на телефоне — лист снизу поверх страницы, на широком и высоком экране — окно под кнопкой, карточки за ним меняются сразу.
  const wide = matchMedia('(min-width:760px) and (min-height:560px)'), calm = matchMedia('(prefers-reduced-motion:reduce)');
  const lock = v => { document.documentElement.style.overflow = v ? 'hidden' : ''; };
  function show() {
    // Окно помещается на экран целиком: кнопка внизу видна, список прокручивается внутри.
    panel.style.maxHeight = wide.matches ? Math.max(360, innerHeight - opener.getBoundingClientRect().bottom - 24) + 'px' : '';
    if (wide.matches) panel.show(); else { panel.showModal(); lock(true); }
    if (wide.matches) panel.scrollIntoView({block: 'nearest'});
    panel.focus({preventScroll: true});
    opener.setAttribute('aria-expanded', 'true');
  }
  function hide(focus = true) {
    if (!panel.open || panel.classList.contains('out')) return;
    const done = () => { panel.classList.remove('out'); panel.close(); lock(false); opener.setAttribute('aria-expanded', 'false'); if (focus) opener.focus({preventScroll: true}); };
    if (calm.matches) return done();
    panel.classList.add('out');
    setTimeout(done, 200);
  }
  opener.addEventListener('click', () => panel.open ? hide() : show());
  panel.addEventListener('cancel', e => { e.preventDefault(); hide(); });
  panel.addEventListener('click', e => {
    if (e.target === panel) return hide(); // затемнение вокруг листа
    const b = e.target.closest('button'); if (!b) return;
    if (b.matches('.cf-x,.cf-show')) hide();
    if (b.matches('.cf-more')) { const first = panel.querySelector('.cf-opts.short .far input'); b.parentNode.classList.remove('short'); b.remove(); first?.focus(); }
  });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && panel.open && wide.matches) hide(); });
  document.addEventListener('pointerdown', e => { if (panel.open && wide.matches && !panel.contains(e.target) && !opener.contains(e.target)) hide(false); });
  panel.addEventListener('focusout', e => { if (wide.matches && e.relatedTarget && !panel.contains(e.relatedTarget) && e.relatedTarget !== opener) hide(false); });
  wide.addEventListener('change', () => { if (panel.open) { panel.classList.remove('out'); panel.close(); lock(false); opener.setAttribute('aria-expanded', 'false'); } });

  panel.addEventListener('change', render);
  search.addEventListener('input', render);
  sort.addEventListener('change', render);
  box.addEventListener('submit', e => { e.preventDefault(); search.blur(); });
  chips.addEventListener('click', e => {
    const b = e.target.closest('.cf-chip'); if (!b) return;
    const i = [...chips.children].indexOf(b);
    checks[b.value].checked = false; render();
    (chips.querySelectorAll('.cf-chip')[Math.max(0, i - 1)] || opener).focus({preventScroll: true});
  });
  document.addEventListener('click', e => {
    const b = e.target.closest('.cf-reset'); if (!b) return;
    const inside = panel.contains(b); reset();
    if (!inside) opener.focus({preventScroll: true}); else panel.focus({preventScroll: true});
  });
  addEventListener('popstate', () => { read(); render(); });
  read(); render();
  document.documentElement.classList.remove('cf-wait');
})();
