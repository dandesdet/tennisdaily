// Привязывает предлоги, союзы и частицы к следующему слову неразрывным пробелом,
// чтобы «на», «в», «и» не висели в конце строки. Работает и с тем, что дорисовывает JS.
// Тот же список — в scripts/typo.py для страниц, которые собирает Python.
(() => {
  const WORDS = [
    // ru
    'а','без','в','во','да','для','до','за','и','из','изо','или','к','ко','на','над','не','ни','но',
    'о','об','обо','от','ото','по','под','при','про','с','со','у','через','перед','между','как','что',
    // uz
    'va','u','bu','har','bir','eng',
    // en
    'a','an','the','and','or','but','of','in','on','at','to','by','for','with','from','vs','no','not',
  ];
  const RE = new RegExp(`(?<![\\p{L}\\d'’‘\`-])(${WORDS.join('|')}) +(?=[\\p{L}\\d«„"(])(?!\\p{L}{16})`, 'giu'); // слово от 16 букв не привязываем: в узкой карточке оно рвалось бы посередине
  // Смысловые части не рвутся: «Level 2», «35 лет», «20 декабря», «200 000», имена из PHRASES.
  const UNITS = 'лет год\\w* месяц\\w* недел\\w* дн\\w* день час\\w* минут\\w* раза? корт\\w* крыт\\w* открыт\\w* теннисн\\w* хардов\\w* грунтов\\w* мест\\w* человек\\w* участник\\w* команд\\w* пар\\w* групп\\w* игрок\\w* матч\\w* гейм\\w* ночей нов\\w* взросл\\w* детей сум тыс млн км м января февраля марта апреля мая июня июля августа сентября октября ноября декабря yil\\w* yosh\\w* oy kun\\w* soat\\w* daqiqa\\w* kort\\w* kishi ta so‘m years? months? weeks? days? hours? minutes? courts? spots? players? matches teams? km january february march april may june july august september october november december'.replace(/\\w/g, '\\p{L}').split(' ').join('|');
  const PHRASES = /(?<!\p{L})(?:Tennis Plus|Start Tennis|Play Tennis|Tennis Family|Fight Club|Ace Club|ITF Level|ITF CBI|Мастер спорта|мастера спорта|Кубок Дэвиса|Кубка Дэвиса|Кубке Дэвиса|Sport ustasi|Master of Sport|Davis Cup)(?!\p{L})/giu;
  const UNIT = new RegExp(`(\\d\\+?) +(?=(?:${UNITS})(?!\\p{L}))`, 'giu');
  const TAIL = /(?<=\p{L}) +(?=\d[\d–]*(?:\s*$|[.,;:!?)]))|(?<=(?<!\p{L})(?:Level|№)) +(?=\d)|(?<=\d) +(?=\d{3}(?!\d))/giu;
  // Уровень «NTRP 2.5–4.0» не рвется: после тире стоит невидимый соединитель U+2060.
  const NTRP = /(NTRP) +(?=\d)|(?<=NTRP[ \u00a0]\d\.\d–)(?=\d)/g;
  // Часы «06:00–23:00» — так же.
  const TIME = /(?<=\d:\d\d–)(?=\d\d?:\d\d)/g;
  // «1-й проезд» — вместе; «Шарм-эль-Шейх» не рвется после дефиса.
  const ORD = /(\d-)(й|я|е|го|м|ю) +(?=\p{L})/gu, SHARM = /(?<=Шарм-)(?=эль)|(?<=Шарм-эль-)(?=Шейх)/g;
  const glue = t => t.replace(TIME, '\u2060').replace(SHARM, '\u2060').replace(ORD, '$1\u2060$2\u00a0').replace(NTRP, (m, w) => w ? w + '\u00a0' : '\u2060').replace(PHRASES, m => m.replace(/ /g, '\u00a0')).replace(UNIT, '$1\u00a0').replace(TAIL, '\u00a0');
  const SKIP = /^(SCRIPT|STYLE|TEXTAREA|INPUT|CODE|PRE)$/;
  const fix = node => {
    const t = node.nodeValue;
    if (!t || t.indexOf(' ') < 0) return;
    const n = glue(t.replace(RE, '$1\u00a0')).replace(/ +([—·])/g, '\u00a0$1');
    if (n !== t) node.nodeValue = n;
  };
  const walk = root => {
    if (root.nodeType === 3) { if (!SKIP.test(root.parentNode?.nodeName || '')) fix(root); return; }
    if (root.nodeType !== 1 || SKIP.test(root.nodeName)) return;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode: n => SKIP.test(n.parentNode.nodeName) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    for (let n; (n = w.nextNode());) fix(n);
  };
  const start = () => {
    walk(document.body);
    new MutationObserver(list => {
      for (const m of list) {
        if (m.type === 'characterData') walk(m.target);
        else m.addedNodes.forEach(walk);
      }
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
  };
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', start) : start();
})();
