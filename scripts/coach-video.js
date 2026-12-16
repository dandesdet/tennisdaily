// Ролики тренера на весь экран — как рилсы на главной (.shv в styles/editorial.css). Ролик вырастает из превью и возвращается в него.
(() => {
  const links = [...document.querySelectorAll('.coach-video-open')];
  if (!links.length) return;
  const T = (ru, uz, en) => ({uz, en})[document.documentElement.lang] || ru;
  const calm = matchMedia('(prefers-reduced-motion:reduce)'), EASE = 'cubic-bezier(.3,.8,.3,1)';
  const icon = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
  const dlg = document.createElement('dialog'); dlg.className = 'shv coach-player';
  dlg.innerHTML = `<button type="button" class="share-close">${icon('<path d="m5 5 14 14M19 5 5 19"/>')}</button><div class="shv-track"></div>
<button type="button" class="shv-arr" data-step="-1">${icon('<path d="m6 15 6-6 6 6"/>')}</button><button type="button" class="shv-arr" data-step="1">${icon('<path d="m6 9 6 6 6-6"/>')}</button>
<button type="button" class="shv-sound">${icon('<path d="M11 5 6 9H3v6h3l5 4z"/><path class="sound-waves" d="M15 8a6 6 0 0 1 0 8m3-11a10 10 0 0 1 0 14"/><path class="sound-off" d="m16 9 6 6m0-6-6 6"/>')}</button>`;
  const track = dlg.querySelector('.shv-track'), close = dlg.querySelector('.share-close'), sound = dlg.querySelector('.shv-sound'), arrows = [...dlg.querySelectorAll('.shv-arr')];
  const frames = links.map(a => {
    const slide = document.createElement('div'); slide.className = 'shv-slide';
    slide.innerHTML = '<div class="shv-frame"><video playsinline loop preload="none"></video><button type="button" class="shv-toggle"></button></div>';
    const v = slide.querySelector('video'); v.poster = a.dataset.poster; v.src = a.href;
    track.append(slide); return slide.firstChild;
  });
  document.body.append(dlg);
  const video = i => frames[i].querySelector('video');
  let cur = -1, muted = false, flying = false;
  const label = () => {
    dlg.setAttribute('aria-label', T('Видео занятий', 'Mashg‘ulot videolari', 'Lesson videos')); close.setAttribute('aria-label', T('Закрыть', 'Yopish', 'Close'));
    arrows[0].setAttribute('aria-label', T('Предыдущий ролик', 'Oldingi video', 'Previous video')); arrows[1].setAttribute('aria-label', T('Следующий ролик', 'Keyingi video', 'Next video'));
    sound.setAttribute('aria-pressed', String(!muted)); sound.setAttribute('aria-label', muted ? T('Включить звук', 'Ovozni yoqish', 'Unmute') : T('Выключить звук', 'Ovozni o‘chirish', 'Mute'));
    frames.forEach(f => f.querySelector('.shv-toggle').setAttribute('aria-label', f.classList.contains('paused') ? T('Продолжить', 'Davom ettirish', 'Play') : T('Пауза', 'Pauza', 'Pause')));
  };
  const play = i => { const v = video(i); v.muted = muted; frames[i].classList.remove('paused');
    v.play().catch(e => { if (e.name !== 'NotAllowedError' || cur !== i) return; muted = v.muted = true; label(); v.play().catch(() => { frames[i].classList.add('paused'); label(); }); }); label(); };
  const go = i => {
    if (i === cur || !frames[i]) return;
    cur = i; frames.forEach((f, k) => { if (k !== i) video(k).pause(); f.querySelector('.shv-toggle').tabIndex = k === i ? 0 : -1; });
    video(i).currentTime = 0; play(i);
    arrows[0].hidden = i === 0; arrows[1].hidden = i === frames.length - 1;
  };
  // Полет: отдельная картинка меняет размер от превью до кадра, сам плеер под ней.
  const box = el => { const r = el.getBoundingClientRect(); return {left: r.left + 'px', top: r.top + 'px', width: r.width + 'px', height: r.height + 'px'}; };
  function fly(pic, from, to, ms) { pic.className = 'shv-fly'; dlg.append(pic); return pic.animate([from, to], {duration: ms, easing: EASE, fill: 'forwards'}).finished; }
  const thumb = i => ({...box(links[i]), borderRadius: getComputedStyle(links[i]).borderTopLeftRadius});
  async function open(i) {
    frames.forEach((_, k) => { if (k !== i) video(k).load(); });   // касание разрешает Safari играть со звуком и следующие ролики
    dlg.showModal(); track.scrollTo({top: i * track.clientHeight, behavior: 'instant'}); go(i); close.focus({preventScroll: true});
    if (calm.matches) return;
    flying = true; dlg.classList.add('flying');
    const pic = links[i].querySelector('img').cloneNode(); pic.alt = ''; const from = thumb(i); links[i].style.visibility = 'hidden';
    await fly(pic, from, {...box(frames[i]), borderRadius: '0px'}, 450);
    dlg.classList.remove('flying'); flying = false;
    await pic.animate([{opacity: 1}, {opacity: 0}], {duration: 200, fill: 'forwards'}).finished; pic.remove();
  }
  async function shut() {
    if (!dlg.open || flying) return;
    const i = cur, v = video(i), a = links[i]; v.pause();
    if (calm.matches) return dlg.close();
    flying = true; links.forEach(l => l.style.visibility = ''); a.scrollIntoView({block: 'nearest', inline: 'nearest', behavior: 'instant'}); a.style.visibility = 'hidden';
    let pic = a.querySelector('img').cloneNode();
    if (v.readyState > 1) { pic = document.createElement('canvas'); pic.width = v.videoWidth; pic.height = v.videoHeight; pic.getContext('2d').drawImage(v, 0, 0); }   // летит тот кадр, на котором закрыли
    dlg.querySelectorAll('.shv-fly').forEach(p => p.remove());
    const from = {...box(frames[i]), borderRadius: '0px'}; dlg.classList.add('flying', 'closing');
    await fly(pic, from, thumb(i), 340);
    a.style.visibility = ''; await pic.animate([{opacity: 1}, {opacity: 0}], {duration: 140, fill: 'forwards'}).finished;
    dlg.close();
  }
  dlg.addEventListener('close', () => { flying = false; dlg.classList.remove('flying', 'closing'); dlg.querySelectorAll('.shv-fly').forEach(p => p.remove()); links.forEach(l => l.style.visibility = '');
    const a = links[cur]; cur = -1; frames.forEach((f, k) => { video(k).pause(); f.classList.remove('paused'); }); a?.focus({preventScroll: true}); });
  links.forEach((a, i) => a.addEventListener('click', e => { if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return; e.preventDefault(); open(i); }));
  close.addEventListener('click', shut);
  dlg.addEventListener('cancel', e => { e.preventDefault(); shut(); });
  track.addEventListener('click', e => { if (!e.target.closest('.shv-frame')) shut(); });
  frames.forEach((f, i) => f.querySelector('.shv-toggle').addEventListener('click', () => { if (f.classList.toggle('paused')) video(i).pause(); else play(i); label(); }));
  sound.addEventListener('click', () => { muted = !muted; video(cur).muted = muted; label(); });
  const step = d => track.scrollTo({top: Math.max(0, Math.min(frames.length - 1, cur + d)) * track.clientHeight, behavior: calm.matches ? 'instant' : 'smooth'});
  arrows.forEach(b => b.addEventListener('click', () => step(+b.dataset.step)));
  dlg.addEventListener('keydown', e => { const d = {ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1}[e.key]; if (d) { e.preventDefault(); step(d); } });
  let settle; track.addEventListener('scroll', () => { if (!dlg.open || flying) return; clearTimeout(settle); settle = setTimeout(() => { if (dlg.open && !flying) go(Math.round(track.scrollTop / track.clientHeight)); }, 80); }, {passive: true});
  addEventListener('resize', () => { if (dlg.open && cur >= 0) track.scrollTo({top: cur * track.clientHeight, behavior: 'instant'}); });
})();
