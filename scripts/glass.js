/* Стекло: меню и плашки тренеров. Кромка прозрачная и преломляет то, что под ней, середина матовая — на ней текст.
   Прием — карта смещения по скругленному прямоугольнику, как в github.com/samasante/liquid-glass (MIT).
   Преломление умеет только Chromium; в Safari и Firefox остается размытие из site-header.css и editorial.css. */
(() => {
  const blink = navigator.userAgentData || (/\b(Chrome|Chromium|Edg)\//.test(navigator.userAgent) && !/iPhone|iPad|iPod/.test(navigator.userAgent));
  if (!blink || matchMedia('(prefers-reduced-transparency:reduce)').matches) return;
  const BAND = 20, PUSH = 50, BLUR = 7; // ширина кромки, наибольший сдвиг и размытие середины, px
  const canvas = document.createElement('canvas'), ctx = canvas.getContext('2d');
  const box = document.createElement('div');
  box.setAttribute('aria-hidden', 'true');
  box.style.cssText = 'position:absolute;width:0;height:0;overflow:hidden';
  document.body.append(box);
  const lenses = new Map(), used = new WeakMap(); // один фильтр на все плашки одного размера
  let n = 0;
  function make(w, h, r) {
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
      d[i + 2] = 255 * (1 - t) ** .6; d[i + 3] = 255; // синий — где матовая середина
    }
    ctx.putImageData(img, 0, 0);
    const id = 'glass' + ++n;
    const pass = (k, m, out) => `<feDisplacementMap in="SourceGraphic" in2="map" scale="${PUSH * k}" xChannelSelector="R" yChannelSelector="G"/><feColorMatrix values="${m} 0 0 0 1 0" result="${out}"/>`;
    const el = document.createElement('div');
    el.innerHTML = `<svg width="0" height="0"><filter id="${id}" x="0" y="0" width="${w}" height="${h}" filterUnits="userSpaceOnUse" primitiveUnits="userSpaceOnUse" color-interpolation-filters="sRGB"><feImage href="${canvas.toDataURL()}" x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="map"/>`
      + pass(1.04, '1 0 0 0 0 0 0 0 0 0 0 0 0 0 0', 'r') + pass(1.02, '0 0 0 0 0 0 1 0 0 0 0 0 0 0 0', 'g') + pass(1, '0 0 0 0 0 0 0 0 0 0 0 0 1 0 0', 'b')
      + '<feBlend in="r" in2="g" mode="screen" result="rg"/><feBlend in="rg" in2="b" mode="screen" result="rim"/>'
      + `<feGaussianBlur in="SourceGraphic" stdDeviation="${BLUR}" edgeMode="duplicate" result="soft"/><feColorMatrix in="map" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0 0" result="mid"/>`
      + '<feComposite in="soft" in2="mid" operator="in" result="frost"/><feMerge><feMergeNode in="rim"/><feMergeNode in="frost"/></feMerge></filter></svg>';
    box.append(el);
    return { id, el, users: 0 };
  }
  function drop(node) {
    const key = used.get(node), lens = lenses.get(key);
    used.delete(node);
    if (lens && !--lens.users) { lens.el.remove(); lenses.delete(key); }
  }
  const sizes = new ResizeObserver(list => { for (const { target: node } of list) {
    const w = Math.round(node.offsetWidth), h = Math.round(node.offsetHeight);
    if (!w || !h) { drop(node); continue; }
    const r = Math.min(parseFloat(getComputedStyle(node).borderTopLeftRadius) || 0, h / 2), key = w + 'x' + h + 'r' + r;
    if (used.get(node) === key) continue;
    if (!lenses.has(key)) lenses.set(key, make(w, h, r));
    const lens = lenses.get(key);
    lens.users++; drop(node); used.set(node, key);
    node.style.setProperty('--lens', `url(#${lens.id})`);
    node.classList.add('lens');
  } });
  const seen = new WeakSet();
  const scan = () => document.querySelectorAll('.head,.coach-glass .coach-panel').forEach(node => { if (!seen.has(node)) { seen.add(node); sizes.observe(node); } });
  scan();
  new MutationObserver(scan).observe(document.body, { childList: true, subtree: true }); // список тренеров на главной рисуется позже
})();
