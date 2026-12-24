// Кластеры на карте страны: близкие корты собраны в круг с их числом, клик приближает к ним. Одна логика для главной и /courts/.
// В режиме города и с масштаба DOTS каждый корт — отдельная точка. Работает с Google Maps и с Leaflet.
const CourtClusters = (() => {
  const DOTS = 11, NEAR = 46, COLOR = '#285A47';
  // Координаты в пикселях карты при масштабе z (проекция Меркатора)
  const xy = ([lat, lng], z) => { const s = Math.sin(lat * Math.PI / 180), k = 256 * 2 ** z;
    return [k * (lng / 360 + .5), k * (.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI))]; };
  const geo = ([x, y], z) => { const k = 256 * 2 ** z;
    return [Math.atan(Math.sinh(Math.PI * (1 - 2 * y / k))) * 180 / Math.PI, (x / k - .5) * 360]; };
  // Сливаем две самые близкие группы, пока между кругами не останется места
  function split(courts, z) {
    const list = courts.map(c => ({at: xy(c.ll, z), courts: [c]}));
    for (;;) {
      let best = NEAR, a = -1, b = -1;
      list.forEach((p, i) => { for (let j = i + 1; j < list.length; j++) {
        const d = Math.hypot(p.at[0] - list[j].at[0], p.at[1] - list[j].at[1]); if (d < best) [best, a, b] = [d, i, j]; } });
      if (a < 0) return list.filter(g => g.courts.length > 1).map(g => ({courts: g.courts, ll: geo(g.at, z)}));
      const p = list[a], [q] = list.splice(b, 1), n = p.courts.length, m = q.courts.length;
      p.at = p.at.map((v, i) => (v * n + q.at[i] * m) / (n + m)); p.courts.push(...q.courts);
    }
  }
  const cityOf = c => c.city || 'tashkent';
  const title = courts => {
    const n = courts.length, i = Math.max(0, ['ru', 'uz', 'en'].indexOf(document.documentElement.lang));
    const word = [{one: 'корт', few: 'корта', many: 'кортов'}[new Intl.PluralRules('ru').select(n)], 'ta kort', 'courts'][i];
    return Object.keys(City.LIST).filter(k => courts.some(c => cityOf(c) === k)).map(k => City.LIST[k].n[i]).join(', ') + ': ' + n + ' ' + word;
  };

  // map — карта Google или Leaflet; update(корты на карте) возвращает набор кортов, спрятанных в кластеры
  return map => {
    const G = window.google?.maps, google = !!G && map instanceof G.Map;
    let drawn = [];
    const zoomTo = courts => {
      const near = courts.filter(c => !c.far), pts = (near.length ? near : courts).map(c => xy(c.ll, 0));
      const lo = [0, 1].map(i => Math.min(...pts.map(p => p[i]))), hi = [0, 1].map(i => Math.max(...pts.map(p => p[i])));
      const el = google ? map.getDiv() : map.getContainer(), room = [el.clientWidth - 112, el.clientHeight - 112];
      const fit = Math.floor(Math.log2(Math.min(...[0, 1].map(i => room[i] / Math.max(hi[i] - lo[i], 1e-9)))));
      const least = new Set(courts.map(cityOf)).size === 1 ? DOTS : map.getZoom() + 1;   // один город раскрываем сразу до точек
      const z = Math.min(14, Math.max(least, fit)), [lat, lng] = geo([0, 1].map(i => (lo[i] + hi[i]) / 2), 0);
      if (google) { map.setCenter({lat, lng}); map.setZoom(z); } else map.setView([lat, lng], z);
    };
    const draw = ({courts, ll}) => {
      const n = courts.length, r = n < 10 ? 15 : 19, name = title(courts), open = () => zoomTo(courts);
      if (!google) {
        const m = L.marker(ll, {title: name, alt: name, icon: L.divIcon({className: 'court-cluster', html: n, iconSize: [2 * r, 2 * r]})}).on('click', open).addTo(map);
        m.getElement().setAttribute('aria-label', name);
        return () => m.remove();
      }
      const icon = scale => ({path: G.SymbolPath.CIRCLE, scale, fillColor: COLOR, fillOpacity: 1, strokeColor: '#fff', strokeOpacity: 1, strokeWeight: 2});
      const m = new G.Marker({map, position: {lat: ll[0], lng: ll[1]}, zIndex: 20, title: name, icon: icon(r), label: {text: String(n), color: '#fff', fontSize: '14px', fontWeight: '600', className: 'court-cluster-n'}});
      m.addListener('mouseover', () => m.setIcon(icon(r + 2))); m.addListener('mouseout', () => m.setIcon(icon(r)));
      m.addListener('click', open);
      return () => m.setMap(null);
    };
    return {update(courts) {
      drawn.forEach(remove => remove());
      const z = map.getZoom(), groups = City.id === 'uz' && z < DOTS ? split(courts, z) : [];
      drawn = groups.map(draw);
      return new Set(groups.flatMap(g => g.courts));
    }, landmarks: () => City.id !== 'uz' || map.getZoom() >= DOTS};   // на карте страны фото ориентиров закрыли бы Ташкент
  };
})();
