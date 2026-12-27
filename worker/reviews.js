import {dailyReport} from './report.js';

export default {
  // Каждый день в 9:00 по Ташкенту (worker/reviews.toml): отчет о посещениях. Сбой тоже приходит в бот.
  async scheduled(event, env) {
    let messages;
    try { messages = await dailyReport(env.STATS, event.scheduledTime); } catch (e) { messages = [`Отчет о посещениях не собрался: ${String(e.message).replace(/[&<>]/g, ' ')}`]; }
    for (const text of messages) {
      const res = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({chat_id: env.CHAT_ID, text, parse_mode: 'HTML', disable_web_page_preview: true})});
      if (!res.ok) throw new Error('Telegram ' + res.status);
    }
  },
  async fetch(req, env) {
    const url = new URL(req.url);
    const tg = (method, body) => fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${method}`, body instanceof FormData
      ? {method: 'POST', body} : {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});

    // Ключ, по которому Worker узнаёт запросы от Telegram, выводится из токена бота: отдельный секрет не нужен.
    const hash = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('tennisdaily-reviews:' + env.BOT_TOKEN));
    const secret = [...new Uint8Array(hash)].map(b => b.toString(16).padStart(2, '0')).join('').slice(0, 48);

    if (url.pathname === '/tg') {
      if (req.headers.get('X-Telegram-Bot-Api-Secret-Token') !== secret) return new Response('', {status: 403});
      const up = await req.json(), q = up.callback_query, m = up.message;
      // Ответ редактора на серию обложек: сохраняем, читает scripts/covers.py --comments
      if (m && String(m.from?.id) === String(env.CHAT_ID) && String(m.chat.id) === String(env.CHAT_ID)) {
        const text = m.text || m.caption, qid = m.reply_to_message && await env.REVIEWS.get(`q_reply:${m.reply_to_message.message_id}`);
        if (qid) { // ответ на вопрос о турнире: публикуем вопрос вместе с ним
          const r = await env.REVIEWS.get(qid, 'json');
          let note;
          if (!r) note = 'Этот вопрос уже обработан';
          else if (!text) note = 'Нужен ответ текстом';
          else try {
            await commitList('questions.json', `Question about ${r.t}`, list => list.some(x => x.id === qid) || list.push({id: qid, t: r.t, q: r.text, a: text.trim().slice(0, 1000), d: new Date().toISOString().slice(0, 10)}), env);
            await env.REVIEWS.delete(qid);
            await tg('editMessageText', {chat_id: m.chat.id, message_id: r.mid, text: `${r.msg}\n\nОпубликован на сайте`, disable_web_page_preview: true});
            note = `Опубликовано, на сайте через минуту: https://tennisdaily.uz/tournaments/${r.t}/#faq`;
          } catch (e) { note = 'Не получилось опубликовать: ' + e.message + '. Ответьте на то же сообщение еще раз.'; }
          await tg('sendMessage', {chat_id: m.chat.id, text: note, reply_to_message_id: m.message_id, disable_web_page_preview: true});
          return new Response('ok');
        }
        const last = await env.REVIEWS.get('covers_last');
        if (!last || !text || text.startsWith('/')) return new Response('ok');
        await env.REVIEWS.put(`cover_note:${last}:${m.message_id}`, text.slice(0, 2000), {expirationTtl: 60 * 60 * 24 * 60});
        await tg('sendMessage', {chat_id: m.chat.id, text: 'Записал', reply_to_message_id: m.message_id});
        return new Response('ok');
      }
      if (!q || String(q.from.id) !== String(env.CHAT_ID)) return new Response('ok');
      const [act, id, n] = String(q.data).split(':');
      const r = await env.REVIEWS.get(id, 'json');
      if (act === 'qa' || act === 'qn') { // вопрос о турнире: «Опубликовать» просит ответ, публикация — после него
        if (r && act === 'qa') {
          const ask = await tg('sendMessage', {chat_id: q.message.chat.id, text: `Напишите ответ. Он выйдет на сайте вместе с вопросом:\n\n${r.text}`,
            reply_to_message_id: r.mid, reply_markup: {force_reply: true, input_field_placeholder: 'Ответ на вопрос'}, disable_web_page_preview: true});
          if (ask.ok) await env.REVIEWS.put(`q_reply:${(await ask.json()).result.message_id}`, id, {expirationTtl: 60 * 60 * 24 * 30});
        } else if (r) {
          await env.REVIEWS.delete(id);
          await tg('editMessageText', {chat_id: q.message.chat.id, message_id: q.message.message_id, text: `${r.msg}\n\nОтклонен`, disable_web_page_preview: true});
        }
        await tg('answerCallbackQuery', {callback_query_id: q.id, text: !r ? 'Этот вопрос уже обработан' : act === 'qa' ? 'Напишите ответ' : 'Отклонен'});
        return new Response('ok');
      }
      let note, done = false;
      if (!r) note = 'Этот отзыв уже обработан';
      else if (act === 'ph') { // кнопка «Фото N»: публиковать это фото или нет; сам отзыв ждёт «Опубликовать»
        const i = parseInt(n), skip = new Set(r.skip || []);
        skip.has(i) ? skip.delete(i) : skip.add(i);
        r.skip = [...skip];
        await env.REVIEWS.put(id, JSON.stringify(r), {expirationTtl: 60 * 60 * 24 * 30});
        await tg('editMessageReplyMarkup', {chat_id: q.message.chat.id, message_id: q.message.message_id, reply_markup: keyboard(id, r)});
        note = skip.has(i) ? `Фото ${i + 1} не попадёт на сайт` : `Фото ${i + 1} будет на сайте`;
      }
      else if (act === 'no') { await env.REVIEWS.delete(id); note = 'Отклонён'; done = true; }
      else {
        try { await publish(id, r, env); await env.REVIEWS.delete(id); note = 'Опубликован, на сайте через минуту'; done = true; }
        catch (e) { note = 'Не получилось опубликовать: ' + e.message; }
      }
      await tg('answerCallbackQuery', {callback_query_id: q.id, text: note});
      const off = (r?.skip || []).length;
      if (done) await tg('editMessageText', {chat_id: q.message.chat.id, message_id: q.message.message_id,
        text: `${q.message.text}\n\n${act === 'no' ? 'Отклонён' : 'Опубликован на сайте' + (off ? off === r.photos.length ? ' без фото' : ` без фото ${r.skip.map(i => i + 1).sort().join(', ')}` : '')}`,
        disable_web_page_preview: true});
      return new Response('ok');
    }

    // Серия обложек: scripts/covers.py кладет ее в KV под случайным ключом (это может только владелец) и вызывает отправку.
    if (url.pathname === '/covers' && req.method === 'POST') {
      const id = (await req.text()).trim();
      const job = /^[0-9a-f]{32}$/.test(id) ? await env.REVIEWS.get(`covers_job:${id}`, 'json') : null;
      if (!job) return new Response('', {status: 404});
      const fd = new FormData();
      fd.append('chat_id', env.CHAT_ID);
      fd.append('media', JSON.stringify(job.images.map((_, i) => ({type: 'photo', media: `attach://c${i}`, ...(i ? {} : {caption: job.caption})}))));
      job.images.forEach((b64, i) => fd.append(`c${i}`, new Blob([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], {type: 'image/jpeg'}), `c${i + 1}.jpg`));
      const res = await tg('sendMediaGroup', fd);
      if (!res.ok) return new Response((await res.json().catch(() => ({}))).description || 'Telegram', {status: 502});
      await env.REVIEWS.put('covers_last', job.tournament);
      await env.REVIEWS.delete(`covers_job:${id}`);
      const h = await tg('setWebhook', {url: `${url.origin}/tg`, secret_token: secret, allowed_updates: ['callback_query', 'message']});
      return new Response(h.ok ? 'ok' : 'webhook', {status: h.ok ? 200 : 502});
    }

    const ORIGINS = ['https://tennisdaily.uz', 'http://127.0.0.1:8788'];
    const origin = req.headers.get('Origin') || '';
    const cors = {'Access-Control-Allow-Origin': ORIGINS.includes(origin) ? origin : ORIGINS[0],
                  'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type'};
    const reply = (status, ok, error, id) => new Response(JSON.stringify({ok, error, id}), {status, headers: {...cors, 'Content-Type': 'application/json'}});
    if (req.method === 'OPTIONS') return new Response(null, {headers: cors});
    if (req.method !== 'POST' || !ORIGINS.includes(origin)) return reply(405, false);
    if (await tooMany(req, env)) return reply(429, false);
    let d;
    try { const body = await req.text(); if (body.length > MAX_BODY) return reply(413, false); d = JSON.parse(body); } catch { return reply(400, false); }
    if (!d || typeof d !== 'object') return reply(400, false);
    if (d.site) return reply(200, true);
    const s = (v, n) => String(v || '').trim().slice(0, n);
    const blob = p => new Blob([Uint8Array.from(atob(p.split(',')[1]), c => c.charCodeAt(0))], {type: 'image/jpeg'});

    // Заявка «Добавить тренера» с главной: фото и анкета приходят редакции в Telegram, без кнопок модерации.
    if (d.kind === 'coach') {
      const v = k => s(d[k], k === 'about' ? 900 : 200);
      const photo = jpeg(d.photo) ? d.photo : '';
      if (!v('name') || !v('where') || !v('contact') || !photo) return reply(400, false);
      const fd = new FormData();
      fd.append('chat_id', env.CHAT_ID);
      fd.append('photo', blob(photo), 'coach.jpg');
      const ph = await tg('sendPhoto', fd);
      if (!ph.ok) return reply(502, false);
      const text = ['Новый тренер для Tennis Daily', `Имя: ${v('name')}`, `Где тренирует: ${v('where')}`, v('price') && `Цена за час: ${v('price')}`,
                    `Контакт: ${reach(v('contact'))}`, v('social') && `Соцсети: ${v('social')}`, v('about') && `О себе: ${v('about')}`].filter(Boolean).join('\n');
      const res = await tg('sendMessage', {chat_id: env.CHAT_ID, text, disable_web_page_preview: true, reply_to_message_id: (await ph.json()).result.message_id});
      return res.ok ? reply(200, true) : reply(502, false);
    }

    // «Предложить новость» с главной: текст, по желанию ссылка, контакт и фото приходят редакции в Telegram.
    if (d.kind === 'news') {
      const text = s(d.text, 2000), link = s(d.link, 300), contact = s(d.contact, 120);
      const photo = jpeg(d.photo) ? d.photo : '';
      if (text.length < 10) return reply(400, false);
      let reply_to_message_id;
      if (photo) {
        const fd = new FormData();
        fd.append('chat_id', env.CHAT_ID);
        fd.append('photo', blob(photo), 'news.jpg');
        const ph = await tg('sendPhoto', fd);
        if (ph.ok) reply_to_message_id = (await ph.json()).result.message_id;
      }
      const extra = [link && `Источник: ${link}`, contact && `Контакт: ${reach(contact)}`].filter(Boolean).join('\n');
      const res = await tg('sendMessage', {chat_id: env.CHAT_ID, text: `Новость для Tennis Daily\n\n${text}${extra ? '\n\n' + extra : ''}`, disable_web_page_preview: true, reply_to_message_id});
      return res.ok ? reply(200, true) : reply(502, false);
    }

    // «Задать вопрос» на странице турнира: приходит редакции в Telegram с кнопками.
    // «Опубликовать» → ответ редактора → запись в questions.json; страница турнира читает ее сразу, перевод делает ежедневное обновление (AGENTS.md).
    if (d.kind === 'question') {
      const t = s(d.t, 80), text = s(d.text, 1000), contact = s(d.contact, 120);
      if (!/^[a-z0-9-]+$/.test(t) || text.length < 5) return reply(400, false);
      const have = await asked(t), id = crypto.randomUUID().slice(0, 8);
      const msg = `Вопрос о турнире: ${s(d.name, 160) || t}\nhttps://tennisdaily.uz/tournaments/${t}/#faq\n\n${text}${contact ? `\n\nКонтакт: ${reach(contact)}` : ''}` +
                  (have.length ? `\n\nУже есть на странице:\n${have.map(x => '— ' + x).join('\n')}` : '');
      const res = await tg('sendMessage', {chat_id: env.CHAT_ID, disable_web_page_preview: true, text: msg,
        reply_markup: {inline_keyboard: [[{text: 'Опубликовать', callback_data: `qa:${id}`}, {text: 'Отклонить', callback_data: `qn:${id}`}]]}});
      if (!res.ok) return reply(502, false);
      await env.REVIEWS.put(id, JSON.stringify({t, text, msg, mid: (await res.json()).result.message_id}), {expirationTtl: 60 * 60 * 24 * 30});
      return reply(200, true);
    }

    const coach = s(d.coach, 60), coachName = s(d.coachName, 80), name = s(d.name, 80), when = s(d.when, 80), text = s(d.text, 2000);
    // Instagram автора — по желанию: принимаем @ник, ник или ссылку на профиль.
    const ig = (s(d.ig, 120).match(/^(?:https?:\/\/)?(?:www\.)?(?:instagram\.com\/)?@?([A-Za-z0-9._]{1,30})\/?(?:\?.*)?$/) || [])[1] || '';
    const rating = Math.min(10, Math.max(0, parseInt(d.rating) || 0));
    if (!/^[a-z0-9-]+$/.test(coach) || !name || text.length < 10) return reply(400, false);
    const photos = (Array.isArray(d.photos) ? d.photos : []).slice(0, 3).filter(jpeg);
    const edit = /^[0-9a-f]{8}$/.test(d.edit || '') ? d.edit : '';
    const old = edit ? await env.REVIEWS.get(edit, 'json') : null;
    if (edit && old?.coach !== coach) return reply(409, false, 'checked');
    const id = edit || crypto.randomUUID().slice(0, 8);
    if (await env.REVIEWS.get('_hook') !== secret) { // кнопки в Telegram: подключаем один раз, сами
      const h = await tg('setWebhook', {url: `${url.origin}/tg`, secret_token: secret, allowed_updates: ['callback_query', 'message']});
      if (h.ok) await env.REVIEWS.put('_hook', secret);
    }
    const keep = edit && !photos.length ? old.photos : null;

    if (photos.length) {
      const fd = new FormData();
      fd.append('chat_id', env.CHAT_ID);
      if (old) fd.append('reply_to_message_id', old.mid);
      if (photos.length === 1) fd.append('photo', blob(photos[0]), 'p1.jpg');
      else {
        fd.append('media', JSON.stringify(photos.map((_, i) => ({type: 'photo', media: `attach://p${i}`}))));
        photos.forEach((p, i) => fd.append(`p${i}`, blob(p), `p${i + 1}.jpg`));
      }
      await tg(photos.length === 1 ? 'sendPhoto' : 'sendMediaGroup', fd);
    }
    const msg = `Отзыв о тренере: ${coachName || coach}\nhttps://tennisdaily.uz/trainers/${coach}/\n\n` +
                `Имя: ${name}${ig ? `\nInstagram: https://www.instagram.com/${ig}/` : ''}\nКогда занимались: ${when || '—'}\nОценка: ${rating ? String(rating / 2).replace('.', ',') + ' из 5' : '—'}` +
                `${(keep || photos).length ? `\nФото: ${(keep || photos).length}` : ''}${old ? '\nИсправлен автором' : ''}\n\n${text}`;
    const rec = {coach, name, ig, when, rating, text, photos: keep || photos, skip: keep ? old.skip || [] : []};
    const buttons = keyboard(id, rec);
    const res = old
      ? await tg('editMessageText', {chat_id: env.CHAT_ID, message_id: old.mid, text: msg, disable_web_page_preview: true, reply_markup: buttons})
      : await tg('sendMessage', {chat_id: env.CHAT_ID, text: msg, disable_web_page_preview: true, reply_markup: buttons});
    if (res.ok) {
      const mid = old ? old.mid : (await res.json()).result.message_id;
      await env.REVIEWS.put(id, JSON.stringify({...rec, mid}), {expirationTtl: 60 * 60 * 24 * 30});
      return reply(200, true, undefined, id);
    }
    return reply(502, false);
  }
};

// Защита форм. Origin подделывает любой скрипт, поэтому без лимита бота можно завалить сообщениями и выжечь дневную норму записей KV.
// Лимиты — привязки LIMIT (5 отправок в минуту с адреса) и LIMIT_ALL (30 в минуту на всех в одном дата-центре Cloudflare), worker/reviews.toml. Адрес не сохраняем, только хэш.
const MAX_BODY = 13e6;   // три фото по 4 МБ и текст
async function tooMany(req, env) {
  const ip = req.headers.get('CF-Connecting-IP') || '';
  const key = [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('td-forms:' + ip)))].slice(0, 12).map(b => b.toString(16).padStart(2, '0')).join('');
  try { return !(await env.LIMIT.limit({key})).success || !(await env.LIMIT_ALL.limit({key: 'all'})).success; } catch { return false; }   // привязки нет — форма важнее
}
// Настоящий JPEG: заголовок файла и чистый base64, не больше 4 МБ
const jpeg = p => typeof p === 'string' && p.length < 4e6 && /^data:image\/jpeg;base64,\/9j\/[A-Za-z0-9+/]+={0,2}$/.test(p);

// Контакт, который Telegram сам делает ссылкой: ник — «@ник», телефон — номер и чат t.me/+номер. Остальное — как написано.
function reach(c) {
  const nick = c.match(/^(?:https?:\/\/)?(?:t\.me\/|telegram\.me\/)?@?([A-Za-z]\w{3,31})\/?$/);
  if (nick) return '@' + nick[1];
  if (!/^\+?[\d\s()-]{9,20}$/.test(c)) return c;
  const n = c.replace(/\D/g, ''), full = n.length === 9 ? '998' + n : n;
  return `+${full} · https://t.me/+${full}`;
}

// Вопросы, которые уже есть на странице турнира: редактор видит повтор
async function asked(t) {
  try {
    const [page, all] = await Promise.all([fetch(`https://tennisdaily.uz/tournaments/${t}/`).then(r => r.ok ? r.text() : ''),
      fetch('https://tennisdaily.uz/questions.json').then(r => r.ok ? r.json() : [])]);
    const own = [...page.matchAll(/id="q\d+"[^>]*><span>(?:<span data-ru>)?([^<]+)/g)].map(m => m[1].replace(/&nbsp;|\u00a0/g, ' ')).slice(0, -1);   // последняя строка — сама форма
    return [...own, ...all.filter(x => x.t === t).map(x => x.q.slice(0, 200))].slice(0, 15);
  } catch { return []; }
}

// Кнопки модерации. У отзыва с фото — по кнопке на каждое: нажатие убирает фото из публикации или возвращает его.
function keyboard(id, r) {
  const skip = r.skip || [];
  const photos = (r.photos || []).map((_, i) => ({text: `Фото ${i + 1}: ${skip.includes(i) ? 'не публиковать' : 'на сайт'}`, callback_data: `ph:${id}:${i}`}));
  return {inline_keyboard: [...(photos.length ? [photos] : []),
    [{text: 'Опубликовать', callback_data: `ok:${id}`}, {text: 'Отклонить', callback_data: `no:${id}`}]]};
}

const github = (env, path, init = {}) => fetch(`https://api.github.com/repos/dandesdet/tennisdaily/contents/${path}`, {...init,
  headers: {Authorization: `Bearer ${env.GH_TOKEN}`, 'User-Agent': 'tennisdaily-reviews', Accept: 'application/vnd.github+json'}});

// Дописать запись в JSON-список и закоммитить в main
async function commitList(file, message, add, env) {
  for (let attempt = 0; attempt < 3; attempt++) {
    const cur = await github(env, file);
    if (!cur.ok) throw new Error(`${file}, GitHub ${cur.status}`);
    const j = await cur.json();
    const list = JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(j.content.replace(/\n/g, '')), c => c.charCodeAt(0))));
    add(list);
    const bytes = new TextEncoder().encode(JSON.stringify(list, null, 1) + '\n');
    const put = await github(env, file, {method: 'PUT', body: JSON.stringify({message, content: btoa(Array.from(bytes, b => String.fromCharCode(b)).join('')), sha: j.sha})});
    if (put.ok) return;
    if (put.status !== 409) throw new Error(`${file}, GitHub ${put.status}`);
  }
  throw new Error(`${file} занят, попробуйте еще раз`);
}

// Одобренный отзыв: выбранные фото в img/reviews/, запись в reviews.json — оба коммитом в main через GitHub API.
async function publish(id, r, env) {
  const ph = [];
  for (const [i, p] of r.photos.filter((_, k) => !(r.skip || []).includes(k)).entries()) {
    const path = `img/reviews/${id}-${i + 1}.jpg`;
    const res = await github(env, path, {method: 'PUT', body: JSON.stringify({message: `Review photo ${id}-${i + 1}`, content: p.split(',')[1]})});
    if (!res.ok && res.status !== 422) throw new Error(`фото, GitHub ${res.status}`);
    ph.push(path);
  }
  await commitList('reviews.json', `Review of ${r.coach} by ${r.name}`, list => list.some(x => x.id === id) || list.push({id, coach: r.coach, t: r.text, n: r.name,
    ...(r.ig && {ig: r.ig}), ...(r.when && {w: r.when}), ...(r.rating && {r: r.rating}), ...(ph.length && {ph}), d: new Date().toISOString().slice(0, 10)}), env);
}
