// Use one readable name size for a whole coach grid, without breaking names into fragments.
(() => {
  const grids=[...document.querySelectorAll('.coach-grid.coach-real,.grid.coach-cat')];
  if(!grids.length)return;
  const desktop=matchMedia('(min-width:760px)');
  let frame=0;
  const fit=()=>{
    frame=0;
    for(const grid of grids){
      if(!desktop.matches){grid.style.removeProperty('--coach-name-size');continue;}
      const names=[...grid.querySelectorAll('.coach-glass .coach-panel h3')].filter(h=>h.clientWidth>0);
      if(!names.length)continue;
      const set=size=>grid.style.setProperty('--coach-name-size',size+'px');
      const fits=()=>names.every(h=>h.scrollWidth<=h.clientWidth+1);
      set(24);if(fits())continue;
      let low=16,high=24;
      for(let i=0;i<5;i++){const mid=(low+high)/2;set(mid);if(fits())low=mid;else high=mid;}
      set(Math.floor(low*2)/2);
    }
  };
  const schedule=()=>{if(!frame)frame=requestAnimationFrame(fit);};
  let widths=new WeakMap();
  const resize=new ResizeObserver(entries=>{for(const e of entries){const width=e.contentRect.width;if(widths.get(e.target)!==width){widths.set(e.target,width);schedule();}}});
  grids.forEach(grid=>{resize.observe(grid);new MutationObserver(schedule).observe(grid,{childList:true,subtree:true,characterData:true});});
  desktop.addEventListener('change',schedule);
  new MutationObserver(schedule).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
  document.fonts?.ready.then(schedule);schedule();
})();
