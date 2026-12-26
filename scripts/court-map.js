// Карта на странице корта: сам корт — метка, ближайшие — точки по цвету покрытия, как на /courts/.
// Данные — в data-courts (court_map() в scripts/build_courts_json.py). Google Карты загружаются, когда до карты долистали.
{
  const el = document.getElementById('map'), [me, ...near] = JSON.parse(el.dataset.courts);
  const li = () => Math.max(0, ['ru', 'uz', 'en'].indexOf(document.documentElement.lang)), tx = a => a[li()];
  const drop = () => el.remove();   // карта не загрузилась — пустого места не оставляем
  window.gm_authFailure = drop;
  // Масштаб: ближе 14 не нужно, дальше 12 не видно улиц; между ними — чтобы попали два соседних корта
  const zoom = () => {
    const xy = ([lat, lng]) => { const s = Math.sin(lat * Math.PI / 180); return [256 * lng / 360, -128 * Math.log((1 + s) / (1 - s)) / (2 * Math.PI)]; };
    const [x, y] = xy(me.ll), room = [el.clientWidth / 2 - 24, el.clientHeight / 2 - 24];
    const fits = z => near.filter(c => { const p = xy(c.ll), k = 2 ** z; return Math.abs(p[0] - x) * k < room[0] && Math.abs(p[1] - y) * k < room[1]; }).length;
    return [14, 13, 12].find(z => fits(z) >= 2) || (fits(12) ? 12 : 14);
  };
  window.initMap = () => {
    const g = google.maps, at = c => ({lat: c.ll[0], lng: c.ll[1]});
    const map = new g.Map(el, {center: at(me), zoom: zoom(), gestureHandling: 'cooperative', disableDefaultUI: true, clickableIcons: false, styles: window.COURT_MAP_STYLE});
    mapControls(g, map);
    const info = new g.InfoWindow({maxWidth: 320}); let cur = null;
    info.addListener('close', () => { cur = null; });
    map.addListener('click', () => info.close());
    const pin = new g.Marker({map, position: at(me), clickable: false, zIndex: 20, icon: {path: 'M0 0C-3-7-13-13-13-23a13 13 0 1 1 26 0C13-13 3-7 0 0ZM-5-23a5 5 0 1 0 10 0a5 5 0 1 0-10 0Z',
      scale: 1.25, fillColor: '#1E4D3A', fillOpacity: 1, strokeColor: '#fff', strokeWeight: 2, anchor: new g.Point(0, 0)}});
    const text = c => { const box = document.createElement('div'), b = document.createElement('b'), p = document.createElement('p'), a = document.createElement('a');
      box.className = 'court-preview'; b.textContent = tx(c.n); p.textContent = tx(c.t); a.className = 'more'; a.href = '/courts/' + c.id + '/';
      a.textContent = tx(['Подробнее о корте →', 'Kort haqida batafsil →', 'More about the court →']); box.append(b, ...(tx(c.t) ? [p] : []), a); return box; };
    const dots = near.map(c => {
      const icon = scale => ({path: g.SymbolPath.CIRCLE, scale, fillColor: c.c, fillOpacity: 1, strokeColor: '#fff', strokeWeight: 2});
      const m = new g.Marker({map, position: at(c), zIndex: 10, icon: icon(8)});
      m.addListener('mouseover', () => m.setIcon(icon(10))); m.addListener('mouseout', () => m.setIcon(icon(8)));
      m.addListener('click', () => { if (cur === m) return info.close(); cur = m; info.setContent(text(c)); info.open({map, anchor: m, shouldFocus: false}); });
      return [m, c];
    });
    const names = () => { info.close(); pin.setTitle(tx(me.n)); dots.forEach(([m, c]) => m.setTitle(tx(c.n))); };
    document.addEventListener('langchange', names); names();
  };
  new IntersectionObserver(([e], io) => {
    if (!e.isIntersecting) return;
    io.disconnect();
    const s = document.createElement('script');
    s.src = 'https://maps.googleapis.com/maps/api/js?key=' + el.dataset.key + '&language=' + (document.documentElement.lang || 'ru') + '&callback=initMap&loading=async';
    s.async = true; s.onerror = drop; document.head.append(s);
  }, {rootMargin: '400px'}).observe(el);
}
