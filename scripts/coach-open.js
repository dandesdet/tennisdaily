// Фото тренера переезжает из карточки в профиль и обратно (View Transitions между страницами: Safari 18.2+, Chrome 126+; в остальных — обычный переход).
// Не defer: pagereveal приходит до первой отрисовки.
(() => {
  const KEY='td-coach', SEL='.coach-glass.vt';
  const own=()=>location.pathname.match(/^\/trainers\/([^/]+)\//)?.[1];
  const unmark=()=>document.querySelectorAll(SEL).forEach(c=>c.classList.remove('vt'));
  // «Все тренеры» на странице тренера возвращает в каталог с тем же поиском и фильтрами.
  document.addEventListener('click',e=>{const a=e.target.closest?.('p a[href="/trainers/"]');if(a&&own())try{a.search=sessionStorage.getItem('td-coaches')||''}catch(e){}});
  document.addEventListener('click',e=>{const a=e.target.closest?.('.coach-hit');if(!a)return;unmark();a.closest('.coach-glass').classList.add('vt');});
  addEventListener('pageswap',e=>{
    if(!e.viewTransition)return;
    if(own())sessionStorage.setItem(KEY,own());
    else if(!document.querySelector(SEL))e.viewTransition.skipTransition();
  });
  addEventListener('pagereveal',e=>{
    if(!e.viewTransition||own())return;
    unmark();
    const id=sessionStorage.getItem(KEY), card=id&&document.querySelector(`.coach-hit[href$="trainers/${CSS.escape(id)}/"]`)?.closest('.coach-glass');
    const r=card?.getBoundingClientRect();
    if(!r||r.bottom<0||r.top>innerHeight||!r.width){e.viewTransition.skipTransition();return;}
    card.classList.add('vt');
    e.viewTransition.finished.finally(unmark);
  });
})();
