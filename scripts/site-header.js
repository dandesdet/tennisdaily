// Общая навигация. На телефоне меню открывается как у Apple: шапка раскрывается на весь экран, две черточки складываются в крестик, пункты появляются по очереди.
// Скрипт подключен сразу после шапки, без defer: меню видно с первого кадра и на медленной сети.
(() => {
  const head=document.querySelector('.head');
  const row=head?.querySelector('.top,.bar'), nav=head?.querySelector('.section-nav');
  if(!row||!nav)return;
  const root=document.documentElement;
  const actions=row.querySelector('.top-r,.bar-r'), langs=actions?.querySelector('.langs'), date=row.querySelector('.date');
  const brand=document.createElement('div');brand.className='header-brand';
  let logo=row.querySelector('a.logo');
  if(!logo){logo=document.createElement('a');logo.className='logo';logo.href='/';logo.setAttribute('aria-label','Tennis Daily');logo.innerHTML='Tennis Da<span class="b" aria-hidden="true"></span><span class="i">i</span>ly';}
  const toggle=document.createElement('button');toggle.type='button';toggle.className='nav-toggle';toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-controls','site-menu');
  // дата стоит на месте логотипа: пока на главной виден крупный логотип — дата, после прокрутки — логотип
  const mark=document.createElement('div');mark.className='header-mark';mark.append(logo);if(date)mark.append(date);
  brand.append(toggle,mark);row.prepend(brand);
  const panel=document.createElement('div');panel.className='head-menu';panel.id='site-menu';head.append(panel);
  const T=(ru,uz,en)=>({uz,en})[root.lang]||ru;
  let open=false;
  const label=()=>toggle.setAttribute('aria-label',open?T('Закрыть меню','Menyuni yopish','Close menu'):T('Меню','Menyu','Menu'));
  // Все, кроме шапки: пока меню открыто, туда не попадают ни касания, ни фокус.
  const rest=()=>{const out=[];for(let e=head;e&&e!==document.body;e=e.parentElement)out.push(...[...e.parentElement.children].filter(x=>x!==e&&!/^(SCRIPT|STYLE|LINK|DIALOG)$/.test(x.tagName)));return out;};
  let held=[];
  const set=on=>{
    if(on===open)return;
    if(on){
      // Панель лежит внутри парящей шапки: растягиваем ее до краев экрана, а раскрывается она от границ самой шапки.
      const r=head.getBoundingClientRect(), w=root.clientWidth;
      panel.style.cssText=`left:${-r.left}px;top:${-r.top}px;width:${w}px;--x:${r.left}px;--y:${r.top}px;--b:${r.bottom}px;--h:${r.height}px`;
      [...nav.children,langs].filter(Boolean).forEach((e,i)=>e.style.setProperty('--n',i));
      panel.offsetWidth; // начальное положение должно примениться до анимации
      held=rest().filter(e=>!e.inert);
    }
    open=on;held.forEach(e=>{e.inert=on;});
    head.classList.toggle('menu-open',on);root.classList.toggle('menu-open',on);
    toggle.setAttribute('aria-expanded',on);label();
    panel.style.touchAction=panel.scrollHeight>panel.clientHeight?'pan-y':'none';
  };
  toggle.addEventListener('click',()=>set(!open));
  nav.addEventListener('click',e=>{if(e.target.closest('a'))set(false);});
  actions?.addEventListener('click',e=>{if(e.target.closest('.ss-open'))set(false);},true);
  addEventListener('keydown',e=>{if(open&&e.key==='Escape'){set(false);toggle.focus({preventScroll:true});}});
  addEventListener('pagehide',()=>set(false));
  const mobile=matchMedia('(max-width:759px)');
  const layout=()=>{
    const active=document.activeElement, restore=mobile.matches&&(nav.contains(active)||langs?.contains(active));
    set(false);toggle.hidden=!mobile.matches;
    if(mobile.matches){panel.append(nav);if(langs)panel.append(langs);}
    else{row.insertBefore(nav,actions);if(langs)actions.append(langs);}
    if(restore)toggle.focus({preventScroll:true});
    else if(!mobile.matches&&active===toggle)logo.focus({preventScroll:true});
  };
  layout();mobile.addEventListener('change',layout);
  new MutationObserver(label).observe(root,{attributes:true,attributeFilter:['lang']});
  label();head.classList.add('nav-ready');
})();
