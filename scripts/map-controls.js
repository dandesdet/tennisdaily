// Контролы на всех картах Google: «Спутник», «Развернуть», «+ / −». Стили — «Контролы карты» в styles/editorial.css.
function mapControls(g, map) {
  const t = (...a) => a[Math.max(0, ['ru', 'uz', 'en'].indexOf(document.documentElement.lang))];
  const div = map.getDiv(), box = div.closest('.map-frame, .cmap-wrap') || div, P = g.ControlPosition;
  const svg = d => `<svg viewBox="0 0 20 20" aria-hidden="true"><path d="${d}"/></svg>`;
  const btn = (cls, click) => { const b = document.createElement('button'); b.type = 'button'; b.className = cls; b.onclick = click; return b; };
  const full = () => box.classList.contains('map-full');

  const sat = btn('map-sat', () => { map.setMapTypeId(map.getMapTypeId() === 'hybrid' ? 'roadmap' : 'hybrid'); label(); });
  const exp = btn('map-exp', () => {
    if (!full()) small = [div.clientWidth, div.clientHeight];
    if (document.fullscreenElement) document.exitFullscreen();
    else if (!full() && box.requestFullscreen) box.requestFullscreen().catch(() => setFull(true));
    else setFull(!full());
  });
  const zoom = document.createElement('div'); zoom.className = 'map-zoom';
  const plus = btn('', () => map.setZoom(map.getZoom() + 1)), minus = btn('', () => map.setZoom(map.getZoom() - 1));
  plus.innerHTML = svg('M10 4.5v11M4.5 10h11'); minus.innerHTML = svg('M4.5 10h11');
  zoom.append(plus, minus);

  // На весь экран карта вписывает то же место крупнее: город или страна заполняют экран.
  // fit — что карта показывает сама (последний fitBounds). Человек сдвинул или приблизил — fit пуст, увеличиваем то, что он видит.
  let small = null, gain = 0, fit = null, pad = 0, fitting = false, back = null;
  const fitTo = map.fitBounds.bind(map);
  map.fitBounds = (b, p) => { fit = b; pad = p; fitting = true; fitTo(b, p); };
  map.addListener('dragstart', () => { fit = null; });
  map.addListener('zoom_changed', () => { if (!fitting) fit = null; });
  map.addListener('idle', () => { fitting = false; if (full() && fit && back) gain = map.getZoom() - back[0]; });
  // На весь экран карту двигают одним пальцем и колесом, без Ctrl
  function setFull(on) {
    const c = map.getCenter();
    // iPhone не умеет requestFullscreen: popover кладет карту в верхний слой, поверх шапки и остального сайта
    if (on && !document.fullscreenElement) { box.popover = 'manual'; box.showPopover(); }
    if (!on) box.removeAttribute('popover');
    box.classList.toggle('map-full', on);
    map.setOptions({gestureHandling: on ? 'greedy' : 'cooperative', isFractionalZoomEnabled: on});
    requestAnimationFrame(() => {
      const z = map.getZoom();
      if (on) {
        back = [z, c, fit]; gain = 0;
        if (fit) { fitting = true; fitTo(fit, Math.min(div.clientWidth, div.clientHeight) * .06); return; }
        if (small) gain = Math.max(0, Math.log2(Math.min(div.clientWidth / small[0], div.clientHeight / small[1])));
        map.setZoom(z + gain); map.setCenter(c);
      } else {
        fitting = !!fit;
        if (fit && fit !== back[2]) fitTo(fit, pad);   // пока карта была развернута, сменили город или фильтр
        else { map.setZoom(fit ? back[0] : Math.round(z - gain)); map.setCenter(fit ? back[1] : c); }
      }
    }); label();
  }
  function label() {
    sat.textContent = map.getMapTypeId() === 'hybrid' ? t('Карта', 'Xarita', 'Map') : t('Спутник', 'Sputnik', 'Satellite');
    exp.innerHTML = svg(full() ? 'M12 3.5V8h4.5M8 16.5V12H3.5' : 'M11.5 4H16v4.5M8.5 16H4v-4.5');
    exp.ariaLabel = exp.title = full() ? t('Свернуть карту', 'Xaritani kichraytirish', 'Exit full screen') : t('Развернуть карту', 'Xaritani kattalashtirish', 'Full screen');
    plus.ariaLabel = plus.title = t('Приблизить', 'Yaqinlashtirish', 'Zoom in');
    minus.ariaLabel = minus.title = t('Отдалить', 'Uzoqlashtirish', 'Zoom out');
  }
  document.addEventListener('fullscreenchange', () => { const on = document.fullscreenElement === box; if (on !== full()) setFull(on); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && full() && !document.fullscreenElement) { e.preventDefault(); setFull(false); } });
  document.addEventListener('langchange', label); label();
  map.controls[P.TOP_LEFT].push(sat); if (box.requestFullscreen || box.showPopover) map.controls[P.TOP_RIGHT].push(exp); map.controls[P.RIGHT_BOTTOM].push(zoom);
}
