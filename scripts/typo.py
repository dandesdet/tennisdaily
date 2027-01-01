"""Неразрывный пробел после предлогов, союзов и частиц. Список совпадает с scripts/typo.js."""
import re

WORDS = (
    "а без в во да для до за и из изо или к ко на над не ни но о об обо от ото по под при про с со у "
    "через перед между как что "
    "va u bu har bir eng "
    "a an the and or but of in on at to by for with from vs no not"
).split()

# Слово от 16 букв не привязываем: в узкой карточке оно рвалось бы посередине.
RE = re.compile(r"(?<![\w'’‘`-])(" + "|".join(WORDS) + r") +(?=[\w«„\"(])(?![^\W\d_]{16})", re.IGNORECASE)


# Смысловые части не рвутся: «Level 2», «35 лет», «20 декабря», «200 000», имена из PHRASES.
UNITS = (r"лет год\w* месяц\w* недел\w* дн\w* день час\w* минут\w* раза? корт\w* крыт\w* открыт\w* теннисн\w* хардов\w* грунтов\w* мест\w* человек\w* участник\w* команд\w* пар\w* групп\w* игрок\w* матч\w* гейм\w* ночей нов\w* взросл\w* детей сум тыс млн км м января февраля марта апреля мая июня июля августа сентября октября ноября декабря yil\w* yosh\w* oy kun\w* soat\w* daqiqa\w* kort\w* kishi ta so‘m years? months? weeks? days? hours? minutes? courts? spots? players? matches teams? km january february march april may june july august september october november december").replace(" ", "|")
PHRASES = re.compile(r"(?<![^\W\d_])(?:Tennis Plus|Start Tennis|Play Tennis|Tennis Family|Fight Club|Ace Club|ITF Level|ITF CBI|Мастер спорта|мастера спорта|Кубок Дэвиса|Кубка Дэвиса|Кубке Дэвиса|Sport ustasi|Master of Sport|Davis Cup)(?![^\W\d_])", re.IGNORECASE)
UNIT = re.compile(r"(\d\+?) +(?=(?:" + UNITS.replace(r"\w", r"[^\W\d_]") + r")(?![^\W\d_]))", re.IGNORECASE)
TAIL = re.compile(r"(?<=[^\W\d_]) +(?=\d[\d–]*(?:\s*$|[.,;:!?)]))|(?:(?<=\bLevel)|(?<=№)) +(?=\d)|(?<=\d) +(?=\d{3}(?!\d))", re.IGNORECASE)


# Уровень «NTRP 2.5–4.0» не рвется: после тире стоит невидимый соединитель U+2060.
NTRP = re.compile(r"NTRP +(\d\.\d–)?(?=\d)")

# Часы «06:00–23:00» — так же.
TIME = re.compile(r"(?<=\d:\d\d–)(?=\d\d?:\d\d)")

# «1-й проезд» — вместе; «Шарм-эль-Шейх» не рвется после дефиса.
ORD = re.compile(r"(\d-)(й|я|е|го|м|ю) +(?=[^\W\d_])")
SHARM = re.compile(r"(?<=Шарм-)(?=эль)|(?<=Шарм-эль-)(?=Шейх)")


def glue(text):
    text = ORD.sub("\\1\u2060\\2\u00a0", SHARM.sub("\u2060", TIME.sub("\u2060", text)))
    text = NTRP.sub(lambda m: "NTRP\u00a0" + (m[1] + "\u2060" if m[1] else ""), text)
    text = PHRASES.sub(lambda m: m.group().replace(" ", "\u00a0"), text)
    return TAIL.sub("\u00a0", UNIT.sub("\\1\u00a0", text))


def nb(text):
    # тире и точка-разделитель не уходят в начало строки: привязаны к предыдущему слову
    return re.sub(r" +([—·])", "\u00a0\\1", glue(RE.sub("\\1\u00a0", text)))


def nb_html(html):
    """nb() только для текста между тегами: атрибуты и имена тегов не трогаются."""
    return "".join(p if p.startswith("<") else nb(p) for p in re.split(r"(<[^>]+>)", html))
