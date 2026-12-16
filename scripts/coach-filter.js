// Фильтры и сортировка тренеров: в каждой группе выбран один вариант, темная плашка переезжает к нему.
(() => {
  const box = document.getElementById('coach-tools');
  if (!box) return;
  const place = seg => {
    const on = seg.querySelector('[aria-pressed="true"]');
    seg.style.setProperty('--x', on.offsetLeft + 'px');
    seg.style.setProperty('--w', on.offsetWidth + 'px');
  };
  const segs = [...box.querySelectorAll('.seg')];
  const resize = new ResizeObserver(() => segs.forEach(place));
  segs.forEach(seg => { place(seg); seg.classList.add('on'); seg.querySelectorAll('button').forEach(b => resize.observe(b)); });
  new MutationObserver(() => segs.forEach(place)).observe(document.documentElement, {attributes: true, attributeFilter: ['lang']});
  requestAnimationFrame(() => requestAnimationFrame(() => box.classList.add('ready')));
  box.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b || b.getAttribute('aria-pressed') === 'true') return;
    const seg = b.parentNode;
    seg.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
    place(seg);
    box.dispatchEvent(new Event('coachfilter'));
  });
})();
