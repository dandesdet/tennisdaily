// Выбор дат у списка прошедших турниров: один день или период. Кнопка — [data-dates] (делает tournament_pages.py), вид — styles/editorial.css («Выбор дат»).
// Первый клик по дню показывает этот день, второй — весь период. Дни с турнирами отмечены точкой. Карточки — li[data-d] после кнопки.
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
  const hit = (a, b) => spans.map(([s, e]) => s <= b && e >= a);
  let from = '', to = '', month = '', box = null;

  const day = (s, m = true) => { const d = +s.slice(8), i = s.slice(5, 7) - 1; return m ? L([`${d}\u00a0${OF[i]}`, `${d}-${M[1][i]}`, `${d}\u00a0${M[2][i]}`]) : d; };
  const text = () => !from ? L(['Даты', 'Sanalar', 'Dates']) : from === to ? day(from) : from.slice(0, 7) === to.slice(0, 7) ? `${day(from, false)}–${day(to)}` : `${day(from)} — ${day(to)}`;
  function apply() {
    const ok = hit(from || '0', to || '9');
    items.forEach((e, i) => { e.hidden = !ok[i]; });
    lists.forEach(u => { const no = ![...u.children].some(e => !e.hidden), h = u.previousElementSibling; u.hidden = no; if (h?.matches('h2.mon')) h.hidden = no; });
    none.hidden = ok.includes(true); off.hidden = !from; btn.classList.toggle('on', !!from); paint();
  }
  function paint() { label.textContent = text(); off.setAttribute('aria-label', L(['Сбросить даты', 'Sanalarni tozalash', 'Clear dates'])); if (box && !box.hidden) draw(); }
  function draw() {
    const [y, m] = month.split('-').map(Number), lead = (new Date(Date.UTC(y, m - 1, 1)).getUTCDay() + 6) % 7, n = new Date(Date.UTC(y, m, 0)).getUTCDate();
    const arrow = (k, name, dead, d) => `<button type="button" data-go="${k}" aria-label="${L(name)}"${dead ? ' disabled' : ''}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg></button>`;
    let h = '';
    for (let i = 1; i <= n; i++) {
      const s = `${month}-${String(i).padStart(2, '0')}`, has = hit(s, s).includes(true), end = s === from || s === to;
      h += `<button type="button" data-day="${s}" aria-label="${day(s)}" aria-pressed="${end}" class="${has ? 'has' : ''}${from && s > from && s < to ? ' in' : ''}"${i === 1 ? ` style="grid-column:${lead + 1}"` : ''}${s < first || s > today ? ' disabled' : ''}>${i}</button>`;
    }
    const name = L(M.map(a => a[m - 1]));
    box.innerHTML = `<div class="dp-top">${arrow(-1, ['Предыдущий месяц', 'Oldingi oy', 'Previous month'], month <= first.slice(0, 7), 'm15 5-7 7 7 7')}<b aria-live="polite">${name[0].toUpperCase() + name.slice(1)} ${y}</b>${arrow(1, ['Следующий месяц', 'Keyingi oy', 'Next month'], month >= today.slice(0, 7), 'm9 5 7 7-7 7')}</div>`
      + `<div class="dp-g dp-w" aria-hidden="true">${L(WD).map(w => `<span>${w}</span>`).join('')}</div><div class="dp-g">${h}</div><p>${L(['Выберите день или начало и конец периода.', 'Kunni yoki davr boshi va oxirini tanlang.', 'Choose a day, or the start and end of a period.'])}</p>`;
  }
  const place = () => { const r = btn.getBoundingClientRect(), h = box.offsetHeight, up = r.bottom + 8 + h > innerHeight && r.top - 8 - h >= 0;
    box.style.top = (up ? r.top - h - 8 : r.bottom + 8) + 'px'; box.style.left = Math.max(8, Math.min(r.right - box.offsetWidth, innerWidth - box.offsetWidth - 8)) + 'px'; };
  function close(focus) { if (!box || box.hidden) return; box.hidden = true; btn.setAttribute('aria-expanded', 'false'); if (focus) btn.focus({preventScroll: true}); }
  function open() {
    if (!box) {
      box = document.createElement('div'); box.className = 'city-menu dp'; box.setAttribute('role', 'dialog'); document.body.append(box);
      box.addEventListener('click', e => {
        const b = e.target.closest('button'); if (!b) return;
        const go = +b.dataset.go, s = b.dataset.day;
        if (go) { const [y, m] = month.split('-').map(Number); month = new Date(Date.UTC(y, m - 1 + go, 1)).toISOString().slice(0, 7); draw(); (box.querySelector(`[data-go="${go}"]:not(:disabled)`) || box.querySelector('[data-go]:not(:disabled)'))?.focus({preventScroll: true}); return; }
        if (from && from === to && s !== from) { [from, to] = [from, s].sort(); apply(); close(true); return; }
        from = to = from === to && s === from ? '' : s; apply(); box.querySelector(`[data-day="${s}"]`).focus({preventScroll: true});
      });
    }
    month = (to || spans.map(s => s[0]).sort().pop()).slice(0, 7);
    box.setAttribute('aria-label', L(['Даты турниров', 'Turnir sanalari', 'Tournament dates'])); box.hidden = false; btn.setAttribute('aria-expanded', 'true'); draw(); place();
    (box.querySelector('[aria-pressed="true"]') || [...box.querySelectorAll('.has')].pop())?.focus({preventScroll: true});
  }
  btn.addEventListener('click', () => box && !box.hidden ? close() : open());
  off.addEventListener('click', () => { from = to = ''; apply(); close(); btn.focus({preventScroll: true}); });
  // composedPath: после перерисовки нажатого дня уже нет в документе
  document.addEventListener('click', e => { const p = e.composedPath(); if (!p.includes(box) && !p.includes(btn)) close(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') close(true); });
  addEventListener('resize', () => close()); addEventListener('scroll', () => { if (box && !box.hidden) place(); }, {passive: true});
  document.addEventListener('langchange', paint);
  btn.parentNode.hidden = false; paint();
})();
