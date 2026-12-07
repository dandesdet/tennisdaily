/* Seasonal decoration: no dependencies, no layout changes, no intercepted clicks. */
(() => {
  const month = new Date(Date.now() + 5 * 36e5).getUTCMonth();
  if (month !== 11 && month !== 0) return;
  document.querySelectorAll('.mast h1,.bar .logo').forEach(e => e.classList.add('winter-logo'));
  document.querySelectorAll('.head').forEach(e => e.classList.add('winter-header'));
  const canvas = document.createElement('canvas');
  canvas.className = 'winter-snow'; canvas.setAttribute('aria-hidden', 'true');
  const ctx = canvas.getContext('2d'); if (!ctx) return;
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'winter-toggle';
  button.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><circle cx="7" cy="7" r="2" opacity=".55"/><circle cx="16" cy="10" r="3" opacity=".8"/><circle cx="9" cy="17" r="2.5"/></svg>';
  document.body.append(canvas, button);
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let preference;
  try { preference = localStorage.getItem('td-winter-snow'); } catch (_) {}
  let enabled = preference === 'on' || (!reduced.matches && preference !== 'off');
  let width = 0, height = 0, frame = 0, last = 0, flakes = [];
  const text = () => {
    const lang = document.documentElement.lang;
    const words = lang === 'uz' ? ['Qorni yoqish','Qorni o‘chirish'] : lang === 'en' ? ['Turn snow on','Turn snow off'] : ['Включить снег','Выключить снег'];
    button.title = words[enabled ? 1 : 0]; button.setAttribute('aria-label', button.title);
    button.setAttribute('aria-pressed', String(enabled));
  };
  // Cache three soft circular sprites: distant snow, midground and near bokeh.
  const sprites = [0, 1, 2].map(layer => {
    const sprite = document.createElement('canvas'); sprite.width = sprite.height = 64;
    const c = sprite.getContext('2d'); if (!c) return null;
    const glow = c.createRadialGradient(32, 32, 0, 32, 32, 32);
    glow.addColorStop(0, 'rgba(255,255,255,.98)');
    glow.addColorStop(layer === 0 ? .48 : layer === 1 ? .3 : .12, 'rgba(244,249,252,.86)');
    glow.addColorStop(.65, 'rgba(203,221,232,.25)');
    glow.addColorStop(1, 'rgba(203,221,232,0)');
    c.fillStyle = glow; c.fillRect(0, 0, 64, 64); return sprite;
  });
  if (sprites.some(sprite => !sprite)) { canvas.remove(); button.remove(); return; }
  const resize = () => {
    width = document.documentElement.clientWidth; height = innerHeight;
    const ratio = Math.min(devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    flakes = Array.from({length:width < 600 ? 50 : 96}, (_, i) => {
      const layer = i % 10 < 6 ? 0 : i % 10 < 9 ? 1 : 2;
      const sizes = [[1, 2.2], [2.5, 5], [7, 14]][layer];
      const speeds = [[14, 24], [30, 52], [58, 90]][layer];
      return {x:Math.random()*width,y:Math.random()*height,
        r:sizes[0]+Math.random()*(sizes[1]-sizes[0]),
        v:speeds[0]+Math.random()*(speeds[1]-speeds[0]),
        p:Math.random()*Math.PI*2,layer,alpha:[.5,.72,.46][layer]};
    });
  };
  const draw = t => {
    frame = 0;
    if (!enabled || document.hidden) return;
    if (last && t-last < 32) { frame=requestAnimationFrame(draw); return; }
    const dt = last ? Math.min((t-last)/1000, .08) : 0; last=t;
    ctx.clearRect(0,0,width,height);
    for (const f of flakes) {
      const wind = 9 + Math.sin(t/6500)*13 + Math.sin(t/2100+f.p)*5;
      f.y += f.v*dt; f.x += wind*(.5+f.layer*.45)*dt;
      if(f.y>height+f.r) {f.y=-f.r;f.x=Math.random()*width;}
      if(f.x < -f.r) f.x=width+f.r; if(f.x>width+f.r) f.x=-f.r;
      const edge = Math.max(0, Math.min(1, f.y/24, (height-f.y)/24));
      ctx.globalAlpha=f.alpha*edge*(.92+.08*Math.sin(t/1300+f.p));
      ctx.drawImage(sprites[f.layer],f.x-f.r,f.y-f.r,f.r*2,f.r*2);
    }
    ctx.globalAlpha=1;
    frame=requestAnimationFrame(draw);
  };
  const sync = () => {
    cancelAnimationFrame(frame); frame=0;last=0;
    canvas.hidden=!enabled; text();
    if(enabled && !document.hidden) frame=requestAnimationFrame(draw);
    else ctx.clearRect(0,0,width,height);
  };
  button.addEventListener('click', () => { enabled=!enabled;preference=enabled?'on':'off';try{localStorage.setItem('td-winter-snow',preference);}catch(_){}sync(); });
  reduced.addEventListener('change', () => {enabled=preference==='on'||(!reduced.matches&&preference!=='off');sync();});
  document.addEventListener('visibilitychange',sync);
  addEventListener('pagehide',()=>{cancelAnimationFrame(frame);frame=0;});
  addEventListener('pageshow',sync);
  addEventListener('resize',resize,{passive:true});
  new MutationObserver(text).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  resize();sync();
})();
