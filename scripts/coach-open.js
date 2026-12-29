// Фото переезжает из карточки (главная, каталог, плашка на карте) на страницу и обратно: тренеры и корты (View Transitions между страницами: Safari 18.2+, Chrome 126+; в остальных — обычный переход).
// Не defer: pagereveal приходит до первой отрисовки.
(() => {
  const KEY='td-open';  // откуда уходим: {k: раздел, id: страница или ''}
  const KINDS={
    trainers:{hit:'.coach-hit',box:a=>a.closest('.coach-glass'),page:()=>document.querySelector('.coach-portrait')},
    courts:{hit:'a.card,a.crow-open,.court-preview a',box:a=>a.querySelector('img.ph,img.cth')||a.closest('.court-preview')?.querySelector('figure:not([hidden]) img,img'),page:()=>document.querySelector('.gal figure:not([hidden]) img.ph,figure.gal img.ph')},
  };
  const parse=p=>{const m=p.match(/^\/(trainers|courts)\/([^/]+)\//);return m&&{k:m[1],id:m[2]}};
  const own=()=>parse(location.pathname);
  const save=v=>{try{sessionStorage.setItem(KEY,JSON.stringify(v))}catch(e){}};
  const load=()=>{try{return JSON.parse(sessionStorage.getItem(KEY))}catch(e){}};
  const unmark=()=>document.querySelectorAll('.vt').forEach(c=>c.classList.remove('vt'));
  let from=null;
  // «Все тренеры» на странице тренера возвращает в каталог с тем же поиском и фильтрами.
  document.addEventListener('click',e=>{const a=e.target.closest?.('p a[href="/trainers/"]');if(a&&own())try{a.search=sessionStorage.getItem('td-coaches')||''}catch(e){}});
  document.addEventListener('click',e=>{
    const a=e.target.closest?.('.coach-hit,a.card,a.crow-open,.court-preview a'), to=a&&parse(a.pathname);
    if(!to||!a.matches(KINDS[to.k].hit))return;
    unmark();from=to.k;
    const box=KINDS[to.k].box(a);
    box?.classList.add('vt');
    // Страница корта открывается на том же фото, что и карточка (зимой это зал, с фильтром — выбранный вид корта).
    if(to.k==='courts'&&box)try{sessionStorage.setItem('td-court-photo',JSON.stringify({id:to.id,src:'/'+(box.dataset.full||box.getAttribute('src')).replace(/^\//,'')}))}catch(e){}
  },true);  // раньше карты: Google не пропускает щелчки из своей плашки
  addEventListener('pageswap',e=>{
    if(!e.viewTransition)return;
    const o=own();
    if(o){KINDS[o.k].page()?.classList.add('vt');save(o);}
    else if(document.querySelector('.vt'))save({k:from,id:''});
    else e.viewTransition.skipTransition();
  });
  addEventListener('pagereveal',e=>{
    if(!e.viewTransition)return;
    unmark();
    const o=own(), f=load(); let el;
    if(o)el=f?.k===o.k&&KINDS[o.k].page();
    else if(f?.id){
      const kind=KINDS[f.k], a=[...document.querySelectorAll(kind.hit)].find(a=>parse(a.pathname)?.id===f.id);
      el=a&&kind.box(a);
      const r=el?.getBoundingClientRect();
      if(!r||r.bottom<0||r.top>innerHeight||!r.width)el=null;
    }
    if(!el){e.viewTransition.skipTransition();return;}
    el.classList.add('vt');
    e.viewTransition.finished.finally(unmark);
  });
})();
