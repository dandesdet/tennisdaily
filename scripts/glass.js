/* Стеклянное меню: край шапки преломляет страницу под ней.
   Прием — карта смещения по скругленному прямоугольнику, как в github.com/samasante/liquid-glass (MIT).
   Преломление умеет только Chromium; в Safari и Firefox остается матовое стекло из site-header.css. */
(() => {
  const head = document.querySelector('.head');
  const blink = navigator.userAgentData || (/\b(Chrome|Chromium|Edg)\//.test(navigator.userAgent) && !/iPhone|iPad|iPod/.test(navigator.userAgent));
  if (!head || !blink || matchMedia('(prefers-reduced-transparency:reduce)').matches) return;
  const BAND = 22, PUSH = 44; // ширина кромки и наибольший сдвиг, px
  const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
  const box = document.createElement('div');
  box.setAttribute('aria-hidden', 'true');
  box.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
  document.body.append(box);
  let n = 0, last = '';
  function build() {
    const w = Math.round(head.offsetWidth), h = Math.round(head.offsetHeight);
    if (!w || !h || last === w + 'x' + h) return;
    last = w + 'x' + h;
    const r = Math.min(parseFloat(getComputedStyle(head).borderTopLeftRadius) || 0, h / 2);
    canvas.width = w; canvas.height = h;
    const img = ctx.createImageData(w, h), d = img.data;
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i += 4) {
      const px = x + .5 - w / 2, py = y + .5 - h / 2;
      const qx = Math.abs(px) - w / 2 + r, qy = Math.abs(py) - h / 2 + r;
      let nx = 0, ny = 0, inside; // нормаль к краю и расстояние до него
      if (qx > 0 && qy > 0) { const l = Math.hypot(qx, qy); nx = qx / l; ny = qy / l; inside = r - l; }
      else if (qx > qy) { nx = 1; inside = r - qx; }
      else { ny = 1; inside = r - qy; }
      const t = Math.min(1, Math.max(0, 1 - inside / BAND)), f = inside < 0 ? 0 : t * t * .5;
      d[i] = 127.5 - Math.sign(px) * nx * f * 255 + .5;
      d[i + 1] = 127.5 - Math.sign(py) * ny * f * 255 + .5;
      d[i + 2] = 128; d[i + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
    const id = 'glass' + ++n;
    const pass = (k, m, out) => `<feDisplacementMap in="SourceGraphic" in2="map" scale="${PUSH * k}" xChannelSelector="R" yChannelSelector="G"/><feColorMatrix values="${m} 0 0 0 1 0" result="${out}"/>`;
    box.innerHTML = `<svg width="0" height="0"><filter id="${id}" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse" primitiveUnits="userSpaceOnUse" color-interpolation-filters="sRGB"><feImage href="${canvas.toDataURL()}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="map"/>`
      + pass(1.12, '1 0 0 0 0 0 0 0 0 0 0 0 0 0 0', 'r') + pass(1.06, '0 0 0 0 0 0 1 0 0 0 0 0 0 0 0', 'g') + pass(1, '0 0 0 0 0 0 0 0 0 0 0 0 1 0 0', 'b')
      + '<feBlend in="r" in2="g" mode="screen" result="rg"/><feBlend in="rg" in2="b" mode="screen"/></filter></svg>';
    head.style.setProperty('--lens', `url(#${id})`);
    head.classList.add('lens');
  }
  new ResizeObserver(build).observe(head);
})();
