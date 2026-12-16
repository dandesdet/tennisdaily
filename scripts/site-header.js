// Общая навигация: кнопка слева от логотипа, на телефоне меню — шторка снизу (dialog: фокус, Escape и фон — средствами браузера).
(() => {
  const head=document.querySelector('.head');
  const row=head?.querySelector('.top,.bar'), nav=head?.querySelector('.section-nav');
  if(!row||!nav)return;
  const actions=row.querySelector('.top-r,.bar-r'), langs=actions?.querySelector('.langs'), date=row.querySelector('.date');
  const brand=document.createElement('div');brand.className='header-brand';
  let logo=row.querySelector('a.logo');
  if(!logo){logo=document.createElement('a');logo.className='logo';logo.href='/';logo.setAttribute('aria-label','Tennis Daily');logo.innerHTML='Tennis Da<span class="b" aria-hidden="true"></span><span class="i">i</span>ly';}
  const toggle=document.createElement('button');toggle.type='button';toggle.className='nav-toggle';toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-controls','site-menu');
  toggle.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg>';
  // дата стоит на месте логотипа: пока на главной виден крупный логотип — дата, после прокрутки — логотип
  const mark=document.createElement('div');mark.className='header-mark';mark.append(logo);if(date)mark.append(date);
  brand.append(toggle,mark);row.prepend(brand);
  const panel=document.createElement('dialog');panel.className='head-menu';panel.id='site-menu';
  const grip=document.createElement('button');grip.type='button';grip.className='sheet-grip';panel.append(grip,nav);head.append(panel);
  const T=(ru,uz,en)=>({uz,en})[document.documentElement.lang]||ru;
  const label=()=>{const t=T('Меню','Menyu','Menu');toggle.setAttribute('aria-label',t);panel.setAttribute('aria-label',t);grip.setAttribute('aria-label',T('Закрыть меню','Menyuni yopish','Close menu'));};
  const calm=matchMedia('(prefers-reduced-motion:reduce)'), EASE='cubic-bezier(.22,1,.36,1)';
  const shut=()=>{if(panel.open)panel.close();panel.classList.remove('closing');panel.style.transform='';toggle.setAttribute('aria-expanded','false');};
  const close=()=>{
    if(!panel.open||panel.classList.contains('closing'))return;
    if(calm.matches)return shut();
    panel.classList.add('closing');
    panel.animate([{transform:panel.style.transform||'none'},{transform:'translateY(100%)'}],{duration:240,easing:'cubic-bezier(.4,0,1,1)',fill:'forwards'}).finished.then(a=>{shut();a.cancel();});
  };
  toggle.addEventListener('click',()=>{panel.showModal();toggle.setAttribute('aria-expanded','true');if(!calm.matches)panel.animate([{transform:'translateY(100%)'},{transform:'none'}],{duration:420,easing:EASE});});
  grip.addEventListener('click',close);
  nav.addEventListener('click',e=>{if(e.target.closest('a'))close();});
  panel.addEventListener('cancel',e=>{e.preventDefault();close();});
  panel.addEventListener('click',e=>{if(e.target===panel&&e.clientY<panel.getBoundingClientRect().top)close();});
  // Шторку можно стянуть вниз пальцем.
  let from=null, dy=0, at=0;
  panel.addEventListener('pointerdown',e=>{if(e.isPrimary&&panel.scrollTop<=0){from=e.clientY;dy=0;at=e.timeStamp;}});
  panel.addEventListener('pointermove',e=>{if(from===null)return;dy=Math.max(0,e.clientY-from);if(dy>6){if(!panel.hasPointerCapture(e.pointerId))panel.setPointerCapture(e.pointerId);panel.style.transform=`translateY(${dy}px)`;}});
  const drop=e=>{if(from===null)return;from=null;if(dy<=6)return;
    const eat=c=>{c.preventDefault();c.stopPropagation();};addEventListener('click',eat,{capture:true,once:true});setTimeout(()=>removeEventListener('click',eat,true),50);
    if(dy>panel.offsetHeight/3||dy/(e.timeStamp-at)>.6)close();
    else{panel.animate([{transform:panel.style.transform},{transform:'none'}],{duration:260,easing:EASE});panel.style.transform='';}};
  panel.addEventListener('pointerup',drop);panel.addEventListener('pointercancel',drop);
  const mobile=matchMedia('(max-width:759px)');
  const layout=()=>{
    const active=document.activeElement, restore=mobile.matches&&(nav.contains(active)||langs?.contains(active));
    shut();toggle.hidden=!mobile.matches;
    if(mobile.matches){grip.after(nav);if(langs)panel.append(langs);}
    else{row.insertBefore(nav,actions);if(langs)actions.append(langs);}
    if(restore)toggle.focus({preventScroll:true});
    else if(!mobile.matches&&active===toggle)logo.focus({preventScroll:true});
  };
  layout();mobile.addEventListener('change',layout);
  new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  label();head.classList.add('nav-ready');
})();
