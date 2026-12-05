export default {
  async fetch(req, env) {
    const ORIGINS = ['https://tennisdaily.uz', 'http://127.0.0.1:8788'];
    const origin = req.headers.get('Origin') || '';
    const cors = {'Access-Control-Allow-Origin': ORIGINS.includes(origin) ? origin : ORIGINS[0],
                  'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type'};
    const reply = (status, ok, error) => new Response(JSON.stringify({ok, error}), {status, headers: {...cors, 'Content-Type': 'application/json'}});
    if (req.method === 'OPTIONS') return new Response(null, {headers: cors});
    if (req.method !== 'POST' || !ORIGINS.includes(origin)) return reply(405, false);
    let d;
    try { d = await req.json(); } catch { return reply(400, false); }
    if (d.site) return reply(200, true);
    const s = (v, n) => String(v || '').trim().slice(0, n);
    const coach = s(d.coach, 60), name = s(d.name, 80), when = s(d.when, 80), text = s(d.text, 2000);
    const rating = Math.min(10, Math.max(0, parseInt(d.rating) || 0));
    if (!/^[a-z0-9-]+$/.test(coach) || !name || text.length < 10) return reply(400, false);
    const msg = `Отзыв о тренере: ${s(d.coachName, 80) || coach}\nhttps://tennisdaily.uz/trainers/${coach}/\n\n` +
                `Имя: ${name}\nКогда занимались: ${when || '—'}\nОценка: ${rating ? String(rating / 2).replace('.', ',') + ' из 5' : '—'}\n\n${text}`;
    const tg = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({chat_id: env.CHAT_ID, text: msg, disable_web_page_preview: true})});
    if (tg.ok) {
      const photos = (Array.isArray(d.photos) ? d.photos : []).slice(0, 3).filter(p => typeof p === 'string' && p.startsWith('data:image/jpeg;base64,') && p.length < 4e6);
      if (photos.length) {
        const id = (await tg.json()).result.message_id, fd = new FormData();
        const blob = p => new Blob([Uint8Array.from(atob(p.split(',')[1]), c => c.charCodeAt(0))], {type: 'image/jpeg'});
        fd.append('chat_id', env.CHAT_ID);
        fd.append('reply_to_message_id', id);
        if (photos.length === 1) fd.append('photo', blob(photos[0]), 'p0.jpg');
        else {
          fd.append('media', JSON.stringify(photos.map((_, i) => ({type: 'photo', media: `attach://p${i}`}))));
          photos.forEach((p, i) => fd.append(`p${i}`, blob(p), `p${i}.jpg`));
        }
        await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/${photos.length === 1 ? 'sendPhoto' : 'sendMediaGroup'}`, {method: 'POST', body: fd});
      }
      return reply(200, true);
    }
    return reply(502, false, (await tg.json().catch(() => ({}))).description);
  }
};
