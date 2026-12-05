// Cloudflare Worker: принимает отзыв о тренере с tennisdaily.uz и пересылает его редакции в Telegram.
// Секреты в настройках Worker: BOT_TOKEN — токен бота, CHAT_ID — куда слать (ваш id в Telegram).
const ORIGINS = ['https://tennisdaily.uz', 'http://127.0.0.1:8788'];

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const cors = {'Access-Control-Allow-Origin': ORIGINS.includes(origin) ? origin : ORIGINS[0],
                  'Access-Control-Allow-Methods': 'POST', 'Access-Control-Allow-Headers': 'Content-Type'};
    const reply = (status, ok) => new Response(JSON.stringify({ok}), {status, headers: {...cors, 'Content-Type': 'application/json'}});
    if (req.method === 'OPTIONS') return new Response(null, {headers: cors});
    if (req.method !== 'POST' || !ORIGINS.includes(origin)) return reply(405, false);
    let d;
    try { d = await req.json(); } catch { return reply(400, false); }
    if (d.site) return reply(200, true); // поле-ловушка для ботов: люди его не видят
    const s = (v, n) => String(v || '').trim().slice(0, n);
    const coach = s(d.coach, 60), name = s(d.name, 80), when = s(d.when, 80), text = s(d.text, 2000);
    const rating = Math.min(5, Math.max(0, parseInt(d.rating) || 0));
    if (!/^[a-z0-9-]+$/.test(coach) || !name || text.length < 10) return reply(400, false);
    const msg = `Отзыв о тренере: ${s(d.coachName, 80) || coach}\nhttps://tennisdaily.uz/trainers/${coach}/\n\n` +
                `Имя: ${name}\nКогда занимались: ${when || '—'}\nОценка: ${rating ? rating + ' из 5' : '—'}\n\n${text}`;
    const tg = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({chat_id: env.CHAT_ID, text: msg, disable_web_page_preview: true})});
    return reply(tg.ok ? 200 : 502, tg.ok);
  }
};
