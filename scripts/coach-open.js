// Фото переезжает из карточки на страницу и обратно: тренеры, корты, клубы, турниры, новости (View Transitions между страницами: Safari 18.2+, Chrome 126+; в остальных — обычный переход).
// Новый раздел: добавить его в PAGE (главное фото страницы), а на страницу — FIRST из scripts/build_courts_json.py. Не defer: pagereveal приходит до первой отрисовки.
(() => {
  const KEY='td-open';  // что летит: {from: страница, с которой ушли} или {to: страница, которую открыли}
  const PAGE={
    trainers:'.coach-portrait',
    courts:'.gal figure:not([hidden]) img.ph,figure.gal img.ph',
    clubs:'.pf-pic .club-logo',
    tournaments:'.t-cover',
    post:'.news-article .nph',
  };
  const PIC='.club-logo,.cv,.ph,.pic,.nph,img', CARD='.ev,.res,.nw,.mini,.club-card,li', MAIN='.ph-link,h3 a,a.club-logo';
  const parse=u=>{try{const {origin,pathname}=new URL(u,location.href),m=origin===location.origin&&pathname.match(/^\/(trainers|courts|clubs|tournaments|post)\/([^/]+)\/$/);return m?m[1]+'/'+m[2]:''}catch(e){return ''}};
  const own=()=>parse(location.href);
  const photo=()=>document.querySelector(PAGE[own().split('/')[0]]);
  const save=v=>{try{v?sessionStorage.setItem(KEY,JSON.stringify(v)):sessionStorage.removeItem(KEY)}catch(e){}};
  const take=()=>{try{const v=JSON.parse(sessionStorage.getItem(KEY));sessionStorage.removeItem(KEY);return v||{}}catch(e){return {}}};
  const unmark=()=>document.querySelectorAll('.vt').forEach(c=>c.classList.remove('vt','vt-coach'));
  const mark=(el,id)=>el.classList.add('vt',...(id.startsWith('trainers/')?['vt-coach']:[]));
  const seen=el=>{const r=el?.getBoundingClientRect();return !!r&&r.width>0&&r.bottom>0&&r.top<innerHeight&&r.right>0&&r.left<innerWidth};
  // Фото карточки, в которой стоит ссылка. Ссылка внутри текста чужое фото не уносит: карточка должна вести на ту же страницу.
  const boxOf=a=>{
    const glass=a.closest('.coach-glass');if(glass)return a.matches('.coach-hit')?glass:null;
    const map=a.closest('.court-preview');if(map)return map.querySelector('figure:not([hidden]) img,img');
    if(a.matches('.club-logo'))return a;
    const inner=a.querySelector(PIC);if(inner)return inner;
    const card=a.closest(CARD);
    return card&&[...card.querySelectorAll(MAIN)].some(x=>x.pathname===a.pathname)?card.querySelector(PIC):null;
  };
  const cardOf=id=>{for(const a of document.querySelectorAll('a[href]'))if(parse(a.href)===id){const b=boxOf(a);if(seen(b))return b}};
  let went='';  // Safari до 26 не говорит, куда уходим: помним нажатую ссылку
  // «Все тренеры» на странице тренера возвращает в каталог с тем же поиском и фильтрами.
  document.addEventListener('click',e=>{const a=e.target.closest?.('p a[href="/trainers/"]');if(a&&own())try{a.search=sessionStorage.getItem('td-coaches')||''}catch(e){}});
  document.addEventListener('click',e=>{
    const a=e.target.closest?.('a[href]'), id=a?parse(a.href):'';
    unmark();went=id;
    const box=id&&boxOf(a);if(!seen(box||null))return;
    mark(box,id);
    // Страница корта открывается на том же фото, что и карточка (зимой это зал, с фильтром — выбранный вид корта).
    if(id.startsWith('courts/')&&box.matches('img'))try{sessionStorage.setItem('td-court-photo',JSON.stringify({id:id.slice(7),src:'/'+(box.dataset.full||box.getAttribute('src')).replace(/^\//,'')}))}catch(e){}
  },true);  // раньше карты: Google не пропускает щелчки из своей плашки
  addEventListener('pageswap',e=>{
    if(!e.viewTransition)return;
    const url=e.activation?.entry?.url, to=url?parse(url):went;
    if(to!==went)unmark();
    if(to&&!document.querySelector('.vt')){const b=cardOf(to);if(b)mark(b,to)}
    if(document.querySelector('.vt')){save({to});return}
    const o=own(), p=o&&photo();
    if(p){mark(p,o);save({from:o});return}
    save();e.viewTransition.skipTransition();
  });
  addEventListener('pagereveal',e=>{
    if(!e.viewTransition)return;
    unmark();went='';
    const f=take(), o=own(), id=f.to||f.from||'';
    const el=f.to?f.to===o&&photo():f.from&&cardOf(f.from);
    if(!el){e.viewTransition.skipTransition();return}
    mark(el,id);
    e.viewTransition.finished.finally(unmark);
  });
})();
