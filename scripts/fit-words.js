// Переносов по слогам на сайте нет: заголовок, в котором длинное слово шире колонки, чуть уменьшается, пока слово не поместится.
(() => {
  const fit = () => document.querySelectorAll('h1,h2,h3').forEach(h => {
    if (h.closest('.coach-panel')) return; // у карточек тренеров свой подбор — coach-cards.js
    if (h.closest('.vid.wide')) return; // одна строка с многоточием, кегль у всех карточек один
    h.style.fontSize = '';
    if (!h.clientWidth || h.scrollWidth <= h.clientWidth) return;
    h.style.fontSize = Math.floor(parseFloat(getComputedStyle(h).fontSize) * h.clientWidth / h.scrollWidth * 10) / 10 + 'px';
  });
  // Факты тренера идут в две колонки: факт, в котором слово шире колонки, занимает всю строку.
  const facts = () => document.querySelectorAll('.coach-facts>div').forEach(d => {
    const dd = d.querySelector('dd');
    d.style.gridColumn = '';
    if (dd.clientWidth && dd.scrollWidth > dd.clientWidth) d.style.gridColumn = '1/-1';
  });
  let timer = 0, width = 0;
  const later = () => { clearTimeout(timer); timer = setTimeout(() => { fit(); facts(); }, 0); };
  new ResizeObserver(() => { if (innerWidth !== width) { width = innerWidth; later(); } }).observe(document.documentElement);
  new MutationObserver(later).observe(document.documentElement, {attributes: true, attributeFilter: ['lang']});
  document.fonts?.ready.then(later);
  fit(); facts();
})();
