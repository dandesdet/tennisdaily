// Посещаемость: страницы, нажатия и поиски уходят в Worker (worker/stats.js). Без cookie, имен и IP: номер визита случайный, живет до закрытия вкладки.
// Текст из форм не читаем, только поля поиска. ?nostat выключает запись в этом браузере (для редакции).
(() => {
  const ls = (k, v) => { try { return v === undefined ? localStorage.getItem(k) : localStorage.setItem(k, v); } catch (e) { return null; } };
  if (new URLSearchParams(location.search).has('nostat') && !ls('td-nostat')) {
    ls('td-nostat', '1');
    if (!navigator.webdriver) setTimeout(() => alert(ls('td-nostat') ? 'Готово: ваши визиты из этого браузера больше не считаются.' : 'Не получилось: браузер не сохраняет настройки. Откройте ссылку не в приватном окне.'), 500);
  }
  const URL_ = location.hostname === 'tennisdaily.uz' ? 'https://tennisdaily-stats.danya2a01.workers.dev/' : location.hostname === '127.0.0.1' && ls('td-stat-url');
  if (!URL_ || ls('td-nostat') || navigator.globalPrivacyControl || (navigator.webdriver && location.hostname === 'tennisdaily.uz')) return;
  let v; try { v = JSON.parse(sessionStorage.getItem('td-stat')); } catch (e) {}
  if (!v) {
    // td-ref кладет страница-переход /post/<id>/: после нее document.referrer — уже сам сайт
    const from = (() => { try { return sessionStorage.getItem('td-ref'); } catch (e) {} })() || document.referrer;
    const ref = (() => { try { return new URL(from).hostname.replace(/^(www|m|l|lm)\./, ''); } catch (e) { return ''; } })(), who = (new URLSearchParams(location.search).get('utm_source') || ref).toLowerCase();
    const src = (/(^|\.)t\.me$|telegram/.test(who) ? 'Telegram' : /google/.test(who) ? 'Google' : /yandex|(^|\.)ya\./.test(who) ? 'Яндекс' : /instagram|^ig$/.test(who) ? 'Instagram' : /youtu/.test(who) ? 'YouTube' : /facebook|^fb$/.test(who) ? 'Facebook' : who === location.hostname ? '' : who) || 'Прямой заход';
    v = {s: Array.from(crypto.getRandomValues(new Uint8Array(8)), b => b.toString(16).padStart(2, '0')).join(''), src, fresh: ls('td-seen') ? 0 : 1};
    ls('td-seen', '1'); try { sessionStorage.setItem('td-stat', JSON.stringify(v)); } catch (e) {}
  }
  let queue = [], timer = 0, sent = performance.now();
  const flush = () => { clearTimeout(timer); timer = 0; if (!queue.length) return;
    const now = Date.now(), body = JSON.stringify({...v, lang: document.documentElement.lang, dev: matchMedia('(max-width:759px)').matches ? 'phone' : 'desktop', e: queue.map(([a, b, c, t]) => [a, b, c, now - t])});
    queue = []; if (!navigator.sendBeacon?.(URL_, body)) fetch(URL_, {method: 'POST', body, keepalive: true}).catch(() => {}); };
  const put = (type, val = '') => { queue.push([type, location.pathname.replace(/index\.html$/, ''), String(val).slice(0, 160), Date.now()]); if (queue.length > 30) flush(); else timer ||= setTimeout(flush, 5000); };
  const say = e => (e.getAttribute('aria-label') || e.querySelector('h3,b')?.innerText || e.innerText || e.title || e.querySelector('img')?.alt || '').replace(/\s+/g, ' ').trim().slice(0, 70);

  put('view');
  document.addEventListener('click', e => {
    const el = e.target.closest?.('a,button,summary,[role="button"],[role="option"]'); if (!el) return;
    let to = ''; if (el.href) { try { const u = new URL(el.href); to = u.protocol === 'tel:' ? u.href : u.origin === location.origin ? u.pathname + u.hash : u.hostname.replace(/^www\./, '') + u.pathname; } catch (x) {} }
    const name = say(el); if (name || to) put('click', [name, to].filter(Boolean).join(' → '));
  }, true);
  // Поиск записываем, когда человек перестал печатать; пустой результат — отдельно
  let typing = 0, last = '';
  const search = i => { clearTimeout(typing); const t = i.value.trim().slice(0, 80); if (t.length < 2 || t === last) return; last = t;
    put(i.id === 'csearch' ? document.querySelector('#cempty button:not([hidden])') && !document.getElementById('cempty').hidden ? 'nofind' : 'search' : i.closest('dialog')?.querySelector('.ss-empty') ? 'nofind' : 'search', t); };
  document.addEventListener('input', e => { if (e.target.type === 'search') { clearTimeout(typing); typing = setTimeout(search, 1500, e.target); } });
  document.addEventListener('change', e => { if (e.target.type === 'search') search(e.target); });
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { const n = Math.round((performance.now() - sent) / 1000); if (n > 1) put('leave', n); flush(); } else sent = performance.now();
  });
})();
