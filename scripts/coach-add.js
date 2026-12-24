// Форма «Добавить тренера» на /trainers/: открывается поверх каталога, по карточке или по ссылке /trainers/#add-coach.
(() => {
  const dialog = document.getElementById('coach-add-dialog');
  const form = dialog.querySelector('.coach-form');
  const f = id => document.getElementById('coach-add-' + id);
  const photo = f('photo'), thumb = photo.parentElement.querySelector('img'), err = dialog.querySelector('.ca-err'), done = dialog.querySelector('.ca-done');
  const open = () => { dialog.showModal(); if (!form.hidden) f('name').focus(); };
  document.querySelector('.coach-add').addEventListener('click', e => { e.preventDefault(); open(); });
  if (location.hash === '#add-coach') { open(); history.replaceState(null, '', location.pathname + location.search); }
  photo.addEventListener('change', () => { const x = photo.files[0]; thumb.hidden = !x; if (x) thumb.src = URL.createObjectURL(x); });
  // «Отправить заявку» недоступна, пока не заполнены фото, имя, место и контакт.
  const sb = form.querySelector('.coach-submit'), chk = () => { sb.disabled = !(photo.files.length && ['name', 'where', 'contact'].every(id => f(id).value.trim())); };
  form.addEventListener('input', chk); form.addEventListener('change', chk); chk();
  const shrink = file => new Promise((ok, no) => { const i = new Image(); i.onload = () => { const k = Math.min(1, 1600 / Math.max(i.width, i.height)), c = document.createElement('canvas');
    c.width = Math.round(i.width * k); c.height = Math.round(i.height * k); c.getContext('2d').drawImage(i, 0, 0, c.width, c.height); ok(c.toDataURL('image/jpeg', .85)); }; i.onerror = no; i.src = URL.createObjectURL(file); });
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const d = {kind: 'coach'};
    ['name', 'where', 'price', 'contact', 'social', 'about'].forEach(id => { d[id] = f(id).value.trim(); });
    sb.disabled = true; err.hidden = true;
    try {
      d.photo = await shrink(photo.files[0]);
      const r = await fetch(form.action, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(d)});
      if (!r.ok) throw 0;
      form.reset(); thumb.hidden = true; form.hidden = true; done.hidden = false; chk();
    } catch { err.hidden = false; chk(); }
  });
  dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });
})();
