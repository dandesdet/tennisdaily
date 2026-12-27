// Стекло на карточках тренеров: панель сама рисует преломленную фотографию под собой на canvas.
// backdrop-filter с SVG-линзой понимает только Chromium, а canvas одинаков везде, включая Safari.
(() => {
  if(matchMedia('(prefers-reduced-transparency:reduce)').matches)return;
  const RIM=16, STRETCH=.42, FROST=.4, // матовость: 0 — прозрачное, 1 — прежняя матовая панель с размытием 23px
     dpr=1; // мельче экрана: растянутая картинка сама дает мягкость стекла, без filter
  const make=(w,h)=>{const c=document.createElement('canvas');c.width=Math.max(1,Math.round(w));c.height=Math.max(1,Math.round(h));return c;};
  // Фотография в границах карточки — так же, как ее кладет CSS (object-fit, object-position, transform).
  function photo(ctx,img,box){
    const r=img.getBoundingClientRect(), s=Math.max(r.width/img.naturalWidth,r.height/img.naturalHeight), w=img.naturalWidth*s, h=img.naturalHeight*s;
    const [px,py]=getComputedStyle(img).objectPosition.split(' ').map(v=>parseFloat(v)/100);
    ctx.drawImage(img,(r.left-box.left+(r.width-w)*px)*dpr,(r.top-box.top+(r.height-h)*py)*dpr,w*dpr,h*dpr);
  }
  function scene(card,box){
    const base=make(box.width*dpr,box.height*dpr), ctx=base.getContext('2d');
    const fill=card.querySelector('.coach-fill'), img=card.querySelector('.coach-bg:not(.coach-fill)');
    if(fill){const tiny=make(12,18);tiny.getContext('2d').drawImage(fill,0,0,12,18);ctx.imageSmoothingQuality='high';ctx.drawImage(tiny,0,0,base.width,base.height);}
    const top=make(base.width,base.height), t=top.getContext('2d');
    photo(t,img,box);
    if(img.classList.contains('coach-fade')){
      const r=img.getBoundingClientRect(), g=t.createLinearGradient(0,(r.top-box.top)*dpr,0,(r.bottom-box.top)*dpr);
      g.addColorStop(.78,'#000');g.addColorStop(1,'transparent');t.globalCompositeOperation='destination-in';t.fillStyle=g;t.fillRect(0,0,top.width,top.height);
    }
    ctx.drawImage(top,0,0);
    return base;
  }
  // Куда смотрит точка стекла: у кромки луч резко уходит наружу, в середине слегка волнится.
  const bend=(p,size)=>{const d=Math.min(p,size-p), k=d<RIM?(1-d/RIM)**2:0;return (p<size/2?-1:1)*k*RIM*1.6;};
  // Размытие тремя проходами среднего (почти гауссово): filter у canvas в Safari нет.
  function frost(img,W,H,sigma){
    const r=Math.round(sigma), n=2*r+1; let a=img.data, b=new Uint8ClampedArray(a.length);
    const pass=(len,lines,step,jump)=>{for(let l=0;l<lines;l++)for(let c=0;c<3;c++){
      const o=l*jump+c, at=i=>a[o+Math.min(len-1,Math.max(0,i))*step]; let sum=0;
      for(let i=-r;i<=r;i++)sum+=at(i);
      for(let i=0;i<len;i++){b[o+i*step]=sum/n;sum+=at(i+r+1)-at(i-r);}
    }};
    for(let k=0;k<3;k++){pass(W,H,4,W*4);[a,b]=[b,a];pass(H,W,W*4,4);[a,b]=[b,a];}
    for(let i=3;i<a.length;i+=4)a[i]=255;
    img.data.set(a);
    return img;
  }
  // Safari говорит «загружено» раньше, чем раскодирует фото, и на canvas попадает пустота: сначала decode().
  function draw(panel,tries=0){
    const card=panel.closest('.coach-glass'), imgs=[...card.querySelectorAll('.coach-bg')];
    if(!imgs.length)return;
    const wait=imgs.filter(i=>!i.complete||!i.naturalWidth);
    if(wait.length){wait.forEach(i=>i.addEventListener('load',()=>draw(panel),{once:true}));return;}
    Promise.all(imgs.map(i=>i.decode().catch(()=>{}))).then(()=>paint(panel,card,tries));
  }
  function paint(panel,card,tries){
    const box=card.getBoundingClientRect(), r=panel.getBoundingClientRect(), w=r.width, h=r.height;
    if(!w||!h)return;
    const src=scene(card,box), W=Math.round(w*dpr), H=Math.round(h*dpr), x0=(r.left-box.left)*dpr, y0=(r.top-box.top)*dpr;
    const clamp=(v,max)=>Math.min(max-1,Math.max(0,v));
    // По вертикали фотография вытянута в середине и собрана у кромки — отсюда полосы, как в толстом стекле.
    const mid=make(src.width,H), m=mid.getContext('2d');
    for(let y=0;y<H;y++){const p=y/dpr, sy=h/2+(p-h/2)*STRETCH+bend(p,h);m.drawImage(src,0,clamp(y0+sy*dpr,src.height),src.width,1,0,y,src.width,1);}
    const out=make(W,H), o=out.getContext('2d',{willReadFrequently:true});
    for(let x=0;x<W;x++){const p=x/dpr, sx=p+bend(p,w)+Math.sin(p/w*Math.PI*6)*w*.03;o.drawImage(mid,clamp(x0+sx*dpr,src.width),0,1,H,x,0,1,H);}
    // Плотность затемнения — по самой светлой части под текстом: белый текст читается и на белой футболке.
    const raw=o.getImageData(0,0,W,H);
    // Под стеклом пусто — черную панель не показываем: остается размытие из CSS, рисуем еще раз.
    let empty=0,all=0;for(let i=3;i<raw.data.length;i+=4*97){all++;if(raw.data[i]<128)empty++;}
    if(empty>all*.2){if(tries<8)setTimeout(()=>draw(panel,tries+1),150*(tries+1));return;}
    const px=frost(raw,W,H,23*FROST), d=px.data, lum=[];o.putImageData(px,0,0);
    for(let i=0;i<d.length;i+=4*97)lum.push(.2126*(d[i]/255)**2.2+.7152*(d[i+1]/255)**2.2+.0722*(d[i+2]/255)**2.2);
    lum.sort((a,b)=>a-b);
    const L=lum[Math.floor(lum.length*.95)]||0, tint=Math.min(.62,Math.max(.14,1-(.16/Math.max(L,.01))**(1/2.2)));
    o.fillStyle=`rgba(16,20,22,${tint})`;o.fillRect(0,0,W,H);
    out.className='coach-lens';out.setAttribute('aria-hidden','true');
    panel.querySelector('.coach-lens')?.remove();panel.prepend(out);panel.classList.add('lens');
  }
  const size=new ResizeObserver(list=>list.forEach(e=>draw(e.target)));
  const near=new IntersectionObserver(list=>list.forEach(e=>{if(e.isIntersecting){near.unobserve(e.target);size.observe(e.target);}}),{rootMargin:'600px'});
  const seen=new WeakSet();
  const scan=()=>document.querySelectorAll('.coach-glass .coach-panel').forEach(p=>{if(!seen.has(p)){seen.add(p);near.observe(p);}});
  scan();
  document.querySelectorAll('.coach-grid.coach-real,.grid.coach-cat').forEach(g=>new MutationObserver(scan).observe(g,{childList:true}));
})();
