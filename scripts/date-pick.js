// Выбор дат у списка прошедших турниров: один день или период. Кнопка — [data-dates] (делает tournament_pages.py), вид — styles/editorial.css («Выбор дат»).
// Календарь раскрывается между заголовком и карточками: выдача стоит под ним и меняется сразу. Подсвечено всегда то, что показано.
// Первый клик — этот день (если турниров в нем нет — все с этого дня), второй — период. В дне с турниром — обложка в кружке.
(() => {
  const btn = document.querySelector('[data-dates]'); if (!btn) return;
  const items = [...document.querySelectorAll('.t-list:not(.t-up)>li[data-d]')], lists = [...new Set(items.map(e => e.parentNode))];
  const off = btn.nextElementSibling, none = document.querySelector('.dp-none'), label = btn.querySelector('.dp-n');
  const L = a => a[Math.max(0, ['ru', 'uz', 'en'].indexOf(document.documentElement.lang))];
  const M = [['январь', 'февраль', 'март', 'апрель', 'май', 'июнь', 'июль', 'август', 'сентябрь', 'октябрь', 'ноябрь', 'декабрь'],
    ['yanvar', 'fevral', 'mart', 'aprel', 'may', 'iyun', 'iyul', 'avgust', 'sentyabr', 'oktyabr', 'noyabr', 'dekabr'],
    ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']];
  const OF = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
  const WD = [['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'], ['Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh', 'Ya'], ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']];
  const spans = items.map(e => [e.dataset.d, e.dataset.e || e.dataset.d]);
  const first = spans.map(s => s[0]).sort()[0], today = new Date(Date.now() + 5 * 36e5).toISOString().slice(0, 10);   // Ташкент, UTC+5
  const on = s => items.filter((e, i) => spans[i][0] <= s && spans[i][1] >= s);
  const shift = (m, n) => new Date(Date.UTC(+m.slice(0, 4), m.slice(5) - 1 + n, 1)).toISOString().slice(0, 7);
  const cover = e => { const i = e.querySelector('.cv img'); return i ? (i.getAttribute('srcset') || i.getAttribute('src')).split(/[ ,]/)[0] : ''; };
  let from = '', to = '', hover = '', last = '', box = null;   // last — правый из показанных месяцев

  const day = (s, m = true) => { const d = +s.slice(8), i = s.slice(5, 7) - 1; return m ? L([`${d}\u00a0${OF[i]}`, `${d}-${M[1][i]}`, `${d}\u00a0${M[2][i]}`]) : d; };
  const range = () => !from ? null : hover ? [from, hover].sort() : to ? [from, to] : [from, on(from).length ? from : today];
  function text() {
    if (!from) return L(['Даты', 'Sanalar', 'Dates']);
    if (!to) return on(from).length ? day(from) : L([`с\u00a0${day(from)}`, `${day(from)}dan`, `from ${day(from)}`]);
    return from.slice(0, 7) === to.slice(0, 7) ? `${day(from, false)}–${day(to)}` : `${day(from)} — ${day(to)}`;
  }
  function apply() {
    hover = ''; const r = range(), ok = spans.map(([s, e]) => !r || s <= r[1] && e >= r[0]);
    items.forEach((e, i) => { e.hidden = !ok[i]; });
    lists.forEach(u => { const no = ![...u.children].some(e => !e.hidden), h = u.previousElementSibling; u.hidden = no; if (h?.matches('h2.mon')) h.hidden = no; });
    none.hidden = ok.includes(true); off.hidden = !from; btn.classList.toggle('on', !!from); paint();
  }
  function mark() {   // подсветка без перерисовки: меняется и под курсором
    const r = range();
    box.querySelectorAll('[data-day]').forEach(b => { const s = b.dataset.day, many = r && r[0] !== r[1];
      b.classList.toggle('in', !!many && s >= r[0] && s <= r[1]); b.classList.toggle('a', !!many && s === r[0]); b.classList.toggle('z', !!many && s === r[1]);
      b.setAttribute('aria-pressed', s === from || s === to || s === hover); });
    box.querySelector('p').textContent = from && !to ? L(['Выберите конец периода.', 'Davr oxirini tanlang.', 'Choose the end of the period.']) : L(['Выберите день или период.', 'Kun yoki davrni tanlang.', 'Choose a day or a period.']);
  }
  function paint() { label.textContent = text(); off.setAttribute('aria-label', L(['Сбросить даты', 'Sanalarni tozalash', 'Clear dates'])); if (box && !box.hidden) mark(); }
  function month(key) {
    const [y, m] = key.split('-').map(Number), lead = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay() + 6) % 7, n = new Date(Date.UTC(y, m, 0)).getUTCDate(), name = L(M.map(a => a[m - 1]));
    let h = '';
    for (let i = 1; i <= n; i++) {
      const s = `${key}-${String(i).padStart(2, '0')}`, e = on(s), img = e.map(cover).find(Boolean), col = (lead + i - 1) % 7;
      h += `<button type="button" data-day="${s}" aria-label="${day(s)}" class="${[e.length && 'has', (i === 1 || !col) && 'l', (i === n || col === 6) && 'r'].filter(Boolean).join(' ')}"${i === 1 ? ` style="grid-column:${lead + 1}"` : ''}${s < first || s > today ? ' disabled' : ''}><span>${img ? `<img src="${img}" alt="">` : ''}<b>${i}</b></span></button>`;
    }
    return `<div class="dp-m"><h3>${name[0].toUpperCase() + name.slice(1)} ${y}</h3><div class="dp-g dp-w" aria-hidden="true">${L(WD).map(w => `<span>${w}</span>`).join('')}</div><div class="dp-g">${h}</div></div>`;
  }
  function draw() {
    const n = box.clientWidth >= 960 ? 3 : box.clientWidth >= 620 ? 2 : 1, keys = [];
    for (let i = n - 1; i >= 0; i--) if (shift(last, -i) >= first.slice(0, 7)) keys.push(shift(last, -i));
    while (keys.length < n && last < today.slice(0, 7)) keys.push(last = shift(last, 1));
    const arrow = (k, name, dead, d) => `<button type="button" class="dp-go" data-go="${k}" aria-label="${L(name)}"${dead ? ' hidden' : ''}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg></button>`;
    box.style.setProperty('--n', n);
    box.innerHTML = arrow(-1, ['Предыдущий месяц', 'Oldingi oy', 'Previous month'], keys[0] <= first.slice(0, 7), 'm15 5-7 7 7 7') + arrow(1, ['Следующий месяц', 'Keyingi oy', 'Next month'], last >= today.slice(0, 7), 'm9 5 7 7-7 7')
      + `<div class="dp-ms">${keys.map(month).join('')}</div><p aria-live="polite"></p>`;
    mark();
  }
  function close(focus) { if (!box || box.hidden) return; box.hidden = true; btn.setAttribute('aria-expanded', 'false'); if (focus) btn.focus({preventScroll: true}); }
  function open() {
    if (!box) {
      box = document.createElement('div'); box.className = 'dp'; box.id = 'dp'; box.setAttribute('role', 'group'); btn.setAttribute('aria-controls', 'dp'); btn.closest('.dp-row,.dp-head').after(box);
      box.addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        const go = +b.dataset.go, s = b.dataset.day;
        if (go) { last = shift(last, go); draw(); (box.querySelector(`[data-go="${go}"]:not([hidden])`) || box.querySelector('[data-go]:not([hidden])'))?.focus({preventScroll: true}); return; }
        if (from && !to && s !== from) [from, to] = [from, s].sort(); else if (from && !to) from = ''; else { from = s; to = ''; }
        apply();
      });
      const over = s => { if (s !== hover) { hover = s; mark(); } };
      box.addEventListener('pointerover', e => { if (e.pointerType === 'mouse') { const s = e.target.closest('[data-day]:not(:disabled)')?.dataset.day; over(from && !to && s && s !== from ? s : ''); } });
      box.addEventListener('pointerleave', () => over(''));
    }
    last = (to || from || spans.map(s => s[0]).sort().pop()).slice(0, 7);
    box.setAttribute('aria-label', L(['Даты турниров', 'Turnir sanalari', 'Tournament dates'])); box.hidden = false; btn.setAttribute('aria-expanded', 'true'); draw();
  }
  btn.addEventListener('click', () => box && !box.hidden ? close() : open());
  off.addEventListener('click', () => { from = to = ''; apply(); btn.focus({preventScroll: true}); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') close(box?.contains(document.activeElement)); });
  let width = innerWidth; addEventListener('resize', () => { if (innerWidth !== width) { width = innerWidth; if (box && !box.hidden) draw(); } });
  document.addEventListener('langchange', () => { if (box && !box.hidden) draw(); paint(); });
  btn.parentNode.hidden = false; paint();
})();
