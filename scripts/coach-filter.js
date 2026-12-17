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
  // Поиск: имя, корт, клуб и строка карточки (data-find) плюс условия фильтра обычными словами. Слово совпадает с начала.
  const WORDS = {
    for: {kids: 'для детей | дети | детям | ребенок | ребенка | детский | bolalar uchun | for kids | children', adults: 'для взрослых | взрослые | взрослым | kattalar uchun | for adults',
      men: 'для мужчин | мужчины | мужчинам | erkaklar uchun | for men', women: 'для женщин | женщины | женщинам | ayollar uchun | for women'},
    fmt: {private: 'индивидуально | индивидуальные | индивидуальная | персональные | персональная | личные | yakka | shaxsiy | private | personal | individual',
      group: 'в группе | группа | группы | группах | групповые | групповая | guruh | guruhda | group', sparring: 'спарринг | спаринг | sparring'},
    speaks: {ru: 'на русском | русский язык | rus tilida | rus tili | ruscha | in Russian', uz: 'на узбекском | узбекский язык | o‘zbek tilida | o‘zbek tili | o‘zbekcha | in Uzbek',
      en: 'на английском | английский язык | ingliz tilida | ingliz tili | inglizcha | in English'},
    visit: {1: 'с выездом | выезд на корт | выезжает | kortga boradi | travels to you'},
    any: 'тренер по теннису | тренировки | занятия | корт | клуб | для | на | и | в Ташкенте | tennis murabbiyi | mashg‘ulotlar | kort | klub | va | Toshkentda | tennis coach | trainer | lessons | training | court | club | and | in Tashkent'
  };
  const norm = s => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ‘’'`ʻʼ]/g, '').replace(/[^\p{L}\p{N}|]+/gu, ' ').trim();
  const names = new Map(all.map(x => [x, ' ' + norm(x.dataset.find.split('||')[0])]));
  const text = new Map(all.map(x => [x, ' ' + norm([x.dataset.find, ...groups.flatMap(g => (x.dataset[g] || '').split(' ').map(v => WORDS[g]?.[v] || '')), WORDS.any].join(' | '))]));
  // Эти слова подходят каждому тренеру и ничего не уточняют: «тренировки для детей» — то же, что «для детей».
  const COMMON = /^(тренер(ы|а|ов)?|тренировк[аи]|тренировок|заняти[еяи]|теннис[ау]?|корты?|клуб|tennis|murabbiy(lar|i)?|mashgulot(lar|i|lari)?|kort|klub|coach(es)?|trainers?|lessons?|training|court|club)$/;
  // Название из нескольких слов ищем целиком («Tennis for All»), остальное — все слова в любом порядке.
  // У длинных русских слов последняя буква не важна: «юниоры» находит «юниоров».
  function find(q) {
    const said = norm(q).replace(/\|/g, ' ').split(/\s+/).filter(Boolean), words = said.filter(w => !COMMON.test(w));
    if (!words.length) return all;
    const whole = said.length > 1 ? all.filter(x => names.get(x).includes(' ' + said.join(' '))) : [];
    if (whole.length) return whole;
    return all.filter(x => words.every(w => text.get(x).includes(' ' + (/^[а-я]{5,}$/.test(w) ? w.slice(0, -1) : w))));
  }
  // Примеры запросов: под полем, пока оно пустое, и там, где никого не нашлось.
  const tips = $('.cf-hints');
  empty.querySelector('p').after(tips.cloneNode(true));
  const hints = [...document.querySelectorAll('.cf-hint')];
  const hintText = (b, l) => (b.querySelector(`[data-${l}]`) || b.firstChild).textContent.replace(/\xa0/g, ' ').trim();
  const tipsShow = on => { tips.hidden = !on || !!search.value.trim() || !tips.querySelector('.cf-hint:not([hidden])'); };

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
    const on = checks.filter(c => c.checked);
    const has = (x, c) => (x.dataset[c.name] || '').split(' ').includes(c.value);
    const found = find(search.value);
    const fits = (x, skip) => groups.every(g => { const want = on.filter(c => c.name === g); return g === skip || !want.length || want.some(c => has(x, c)); });
    const show = found.filter(x => fits(x));
    // Вариант, который при текущем выборе никого не добавит, приглушен; выбранный можно снять всегда.
    checks.forEach(c => { c.disabled = !c.checked && !found.some(x => has(x, c) && fits(x, c.name)); });
    hints.forEach(b => {
      const k = find(hintText(b, 'ru')).filter(x => fits(x)).length;
      b.hidden = !k; b.lastElementChild.textContent = k;
    });
    empty.querySelector('.cf-hints').hidden = hints.every(b => b.hidden);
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
  // Сортировка на компьютере: карточка переезжает со старого места на новое. Издалека — только от края экрана.
  function move() {
    if (calm.matches || innerWidth < 760) return render();
    const from = new Map([...list.children].map(x => [x, x.getBoundingClientRect()]));
    [...list.children].forEach(x => { x.style.zIndex = ''; x.getAnimations().forEach(a => a.id === 'move' && a.cancel()); });
    render();
    const edge = y => Math.max(-500, Math.min(innerHeight + 100, y));
    [...list.children].forEach((x, i, {length}) => {
      const a = from.get(x), b = x.getBoundingClientRect(); if (!a) return;
      const dx = a.left - b.left, dy = edge(a.top) - edge(b.top);
      if (!dx && !dy || Math.max(a.bottom, b.bottom) < 0 || Math.min(a.top, b.top) > innerHeight) return;
      x.style.zIndex = length - i;
      const run = x.animate([{transform: `translate(${dx}px,${dy}px)`}, {transform: 'none'}], {id: 'move', duration: 600, easing: 'cubic-bezier(.3,0,.1,1)'});
      run.onfinish = () => { x.style.zIndex = ''; };
    });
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
  search.addEventListener('input', () => { render(); tipsShow(true); });
  search.addEventListener('focus', () => tipsShow(true));
  box.addEventListener('focusout', e => { if (e.relatedTarget !== search && !tips.contains(e.relatedTarget)) tipsShow(false); });
  box.addEventListener('keydown', e => { if (e.key === 'Escape' && !tips.hidden) { search.focus(); tipsShow(false); } });
  tips.addEventListener('mousedown', e => e.preventDefault()); // поле не теряет фокус раньше нажатия
  document.addEventListener('click', e => {
    const b = e.target.closest('.cf-hint'); if (!b) return;
    search.value = hintText(b, document.documentElement.lang || 'ru');
    render(); search.focus({preventScroll: true}); tipsShow(false);
    if (matchMedia('(pointer:coarse)').matches) search.blur(); // клавиатура не закрывает найденных
  });
  sort.addEventListener('change', move);
  // Фотографии дальних карточек нужны до переезда, иначе они едут пустыми.
  sort.addEventListener('pointerenter', () => list.querySelectorAll('img[loading]').forEach(i => { i.loading = 'eager'; }), {once: true});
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
