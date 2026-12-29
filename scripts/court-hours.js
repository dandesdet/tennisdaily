// Страница корта: «Открыто сейчас» и отметка времени на шкале (разметка — hours_board() в scripts/build_courts_json.py), кнопка «Поделиться».
(() => {
  const say = (el, t) => { el.innerHTML = ['ru', 'uz', 'en'].map((l, i) => `<span data-${l}>${t[i]}</span>`).join(''); };
  const hb = document.querySelector('.hb[data-hours]');
  if (hb) {
    const d = JSON.parse(hb.dataset.hours), out = hb.querySelector('.hb-now'), mark = hb.querySelector('.hb-bar u');
    let rain = 0;   // 1 — недавно шел дождь, 2 — идет сейчас
    const draw = () => {
      const t = new Date(Date.now() + 5 * 3600e3), now = t.getUTCHours() * 60 + t.getUTCMinutes();   // Ташкент, UTC+5
      const inside = ([a, b]) => now >= a && now < b, off = d.off.includes(t.getUTCDay()), open = !off && !rain && d.spans.some(inside);
      mark.style.left = now / 14.4 + '%'; mark.hidden = false;
      out.classList.toggle('open', open);
      say(out, open ? d.disc.some(inside) ? ['Открыто · скидка', 'Ochiq · chegirma', 'Open · discount'] : ['Открыто сейчас', 'Hozir ochiq', 'Open now']
        : off ? ['Сегодня выходной', 'Bugun dam olish kuni', 'Closed today']
        : rain === 2 ? ['Сейчас дождь', 'Hozir yomg‘ir', 'Raining now'] : rain ? ['Корт еще мокрый', 'Kort hali ho‘l', 'Court still wet'] : ['Сейчас закрыто', 'Hozir yopiq', 'Closed now']);
    };
    draw(); setInterval(draw, 60e3);
    // Все корты на улице: дождь сейчас или за последние 3 часа, как на главной (Open-Meteo)
    if (d.rain) fetch(`https://api.open-meteo.com/v1/forecast?latitude=${d.rain[0]}&longitude=${d.rain[1]}&current=precipitation,weather_code&hourly=precipitation,weather_code&past_hours=3&forecast_hours=1&timezone=Asia%2FTashkent`)
      .then(r => r.json()).then(w => {
        const wet = (p, c) => p > 0 || c >= 51, h = w.hourly || {};
        rain = wet(w.current?.precipitation, w.current?.weather_code) ? 2 : (h.precipitation || []).some((x, i) => wet(x, h.weather_code[i])) ? 1 : 0; draw();
      }).catch(() => {});
  }
  const share = document.querySelector('.pf-share');
  if (share) {
    const label = share.querySelector('span'), was = label.innerHTML, url = location.origin + location.pathname;
    share.addEventListener('click', async () => {
      if (navigator.share) return navigator.share({title: document.querySelector('h1').innerText, url}).catch(() => {});
      await navigator.clipboard.writeText(url);
      say(label, ['Ссылка скопирована', 'Havola nusxalandi', 'Link copied']); setTimeout(() => { label.innerHTML = was; }, 2500);
    });
  }
})();
