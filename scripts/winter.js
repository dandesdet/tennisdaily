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
  button.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" aria-hidden="true"><path d="M12 2v20M3.34 7l17.32 10M3.34 17L20.66 7M9 4l3 3 3-3M9 20l3-3 3 3M4 10l4-1-1-4M17 19l-1-4 4-1M4 14l4 1-1 4M17 5l-1 4 4 1"/></svg>';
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
  const resize = () => {
    width = document.documentElement.clientWidth; height = innerHeight;
    const ratio = Math.min(devicePixelRatio || 1, 1.5);
    canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    flakes = Array.from({length:width < 600 ? 24 : 48}, () => ({x:Math.random()*width,y:Math.random()*height,r:1.4+Math.random()*2.5,v:15+Math.random()*22,p:Math.random()*Math.PI*2}));
  };
  const draw = t => {
    frame = 0;
    if (!enabled || document.hidden) return;
    if (last && t-last < 32) { frame=requestAnimationFrame(draw); return; }
    const dt = last ? Math.min((t-last)/1000, .08) : 0; last=t;
    ctx.clearRect(0,0,width,height);
    for (const f of flakes) {
      f.y += f.v*dt; f.x += Math.sin(t/1800+f.p)*7*dt;
      if(f.y>height+8) {f.y=-8;f.x=Math.random()*width;}
      if(f.x < -8) f.x=width+8; if(f.x>width+8) f.x=-8;
      ctx.beginPath();ctx.arc(f.x,f.y,f.r,0,Math.PI*2);
      ctx.fillStyle='rgba(246,251,254,.85)';ctx.strokeStyle='rgba(158,187,203,.5)';ctx.lineWidth=.65;ctx.fill();ctx.stroke();
    }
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
