// Общая навигация: кнопка слева от логотипа, доступное раскрытие без ловушки фокуса.
(() => {
  const head=document.querySelector('.head');
  const row=head?.querySelector('.top,.bar'), nav=head?.querySelector('.section-nav');
  if(!row||!nav)return;
  const actions=row.querySelector('.top-r,.bar-r'), langs=actions?.querySelector('.langs'), date=row.querySelector('.date');
  const brand=document.createElement('div');brand.className='header-brand';
  let logo=row.querySelector('a.logo');
  if(!logo){logo=document.createElement('a');logo.className='logo';logo.href='/';logo.setAttribute('aria-label','Tennis Daily');logo.innerHTML='Tennis Da<span class="b" aria-hidden="true"></span><span class="i">i</span>ly';}
  const toggle=document.createElement('button');toggle.type='button';toggle.className='nav-toggle';toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-controls','site-menu');
  toggle.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path class="nav-bars" d="M4 6h16M4 12h16M4 18h16"/><path class="nav-cross" d="m5 5 14 14M19 5 5 19"/></svg>';
  // дата стоит на месте логотипа: пока на главной виден крупный логотип — дата, после прокрутки — логотип
  const mark=document.createElement('div');mark.className='header-mark';mark.append(logo);if(date)mark.append(date);
  brand.append(toggle,mark);row.prepend(brand);
  const panel=document.createElement('div');panel.className='head-menu';panel.id='site-menu';panel.hidden=true;panel.append(nav);head.append(panel);
  const T=(ru,uz,en)=>({uz,en})[document.documentElement.lang]||ru;
  const label=()=>toggle.setAttribute('aria-label',panel.hidden?T('Меню','Menyu','Menu'):T('Закрыть меню','Menyuni yopish','Close menu'));
  const close=(focus=false)=>{panel.hidden=true;toggle.setAttribute('aria-expanded','false');head.classList.remove('menu-open');label();if(focus)toggle.focus({preventScroll:true});};
  toggle.addEventListener('click',()=>{const open=panel.hidden;panel.hidden=!open;toggle.setAttribute('aria-expanded',String(open));head.classList.toggle('menu-open',open);label();});
  nav.addEventListener('click',e=>{if(e.target.closest('a'))close();});
  document.addEventListener('click',e=>{if(!head.contains(e.target))close();});
  head.addEventListener('keydown',e=>{if(e.key==='Escape'&&!panel.hidden){e.preventDefault();close(true);}});
  head.addEventListener('focusout',()=>requestAnimationFrame(()=>{if(!head.contains(document.activeElement))close();}));
  const mobile=matchMedia('(max-width:759px)');
  const layout=()=>{
    const active=document.activeElement, restore=mobile.matches&&(nav.contains(active)||langs?.contains(active));
    close();toggle.hidden=!mobile.matches;
    if(mobile.matches){panel.prepend(nav);if(langs)panel.append(langs);}
    else{row.insertBefore(nav,actions);if(langs)actions.append(langs);}
    if(restore)toggle.focus({preventScroll:true});
    else if(!mobile.matches&&active===toggle)logo.focus({preventScroll:true});
  };
  layout();mobile.addEventListener('change',layout);
  new MutationObserver(label).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  label();head.classList.add('nav-ready');
})();
