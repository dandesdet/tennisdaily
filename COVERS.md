# Обложки турниров: чему научил пользователь

Порядок (пользователь, 23.12.2026): на каждый новый турнир без афиши организатора — серия из 4 вариантов. Пользователь комментирует каждый. Каждый комментарий сразу становится правилом ниже и записью в журнале, следующая серия рисуется уже по новым правилам. На сайт идет только утвержденный вариант. Без утверждения публиковать нельзя, пока пользователь сам не скажет, что обучение закончено.

Экономный порядок (пользователь, 23.12.2026: «расходуй экономичнее»), платный шаг — только после бесплатных:
1. Разобрать входные данные: разряд, кто играет, место, дата, настроение, что прислал пользователь.
2. Посмотреть в сети, что уже делают на эту тему, и выписать приемы.
3. Собрать 4 схемы кодом (SVG): композиция, цвета, название, плашка даты, вид в размере карточки. Показать пользователю.
4. Одна картинка Gemini 1K с мелкими превью всех сцен: `scripts/covers.py <id> --preview`, образец — `scheme.png`.
5. Чистовик 2K — только выбранной сцены: `scripts/covers.py <id> <номер>`. Мелкий брак исправлять кодом, а не новой генерацией.

Рисует `scripts/covers.py <id турнира>`: сцены — в `~/Desktop/tennisdaily-covers/<id>/scenes.json`, правила ниже (между метками) уходят в запрос целиком. Каждый вариант перед показом проверить глазами по этим же правилам, брак перерисовать.

<!-- rules -->
- MEANING: the picture shows at a glance what tournament it is. Singles: one player on each side of the net. Doubles: two on each side. Mixed doubles: one man and one woman on each side. Men's or women's event: only men or only women, also in the background.
- MOOD: the picture shows the spirit of the event (New Year: hats, tree, garlands; a trip: sun and friendship; a strong-level event: tension and power).
- PLACE: the real court from the photo is recognizable: its walls, roof, colours, signs. Correct geometry: one straight net with a white band, correct lines and perspective.
- CAMERA: the photo shows what the place looks like, not where the camera stands. Take the camera from the SCENE and redraw the whole hall and court from that point.
- COUNT: draw exactly the number of people in the SCENE. Partners wear the same outfit (shirt and shorts), rivals wear another colour. Partners are different people, not twins. Nobody stands outside the court lines except behind the baseline.
- PHYSICS: a moment that can really happen. The ball is in front of the strings, on the side of the opponent, never behind the racket. The eyes are on the ball. At the moment of contact the others are in a ready stance, they do not run yet. Shadows fall in one direction.
- NET: the net is always between the rivals. A player faces the net and hits toward it. If we see his face from the front, the camera is at the net, so behind him there is only his baseline and the back wall, never a net. If we see his back, the net and the opponent are in front of him, farther from the camera.
- GRIP: a racket is held only by its handle, also when it hangs down at rest.
- BALL SIDE: when we see a player from behind, the ball at contact is beyond the strings, so the strings cross in front of the ball. When we see him from the front, the ball is in front of the strings. Exactly one ball in play, no stray yellow dots, no vibration dampeners on the strings: they look like a second ball.
- POSITIONS: players stand where they stand in real play. In doubles the net player is 2-3 m from the net, partners are about 4 m apart, each in their own half and inside the singles sideline, not in the doubles alley: each covers his half of the court.
- ANATOMY: two arms, two legs, five fingers, one racket per player with real strings and a normal grip.
- COMPOSITION: dynamic diagonal, one clear hero. The top left corner (25% of the width, 45% of the height) stays calm, without heads: a date badge covers it.
- NO TEXT: no letters, numbers, dates or brand logos. The only exception is a sign that really hangs on the court.
- PEOPLE: invented amateurs, 25-45 years old, natural bodies, ordinary sports clothes; they resemble no real person or celebrity.
- NET IN FRAME: the net is visible in every picture on the court, also in portraits of partners (it stands in front of them or at their side). The court from the photo is recognizable from any camera height.
<!-- /rules -->

## Журнал

- 23.12, микст 26.12 в Меридиане. Не подошло: не видно, что это микст и Новый год; мяч позади ракетки; игроки бегут в момент удара; надпись на картинке. Выбрано: «Тактика шепотом» — пара шепчется, прикрыв рот мячом.
- 23.12, Египет. Выбрано: «Компания у сетки» — четверо друзей на узнаваемом корте, солнце.
- Стиль утвержденных обложек: живописный рисунок гуашью и маслом, крупные герои, светлый контур, фон мягче.
- 23.12, Мастерс 17.01 в Меридиане, серия 1 (подача, бэкхенд, рукопожатие, восемь ракеток): до показа отбраковано — соперник сбоку от сетки, игрок бьет спиной к сетке, ракетку держат за голову. Выбрано: 1, «Подача» — видно двух соперников, сетку между ними и весь зал. Перед публикацией исправлено: мяч лежал поверх струн, под ним была лишняя точка. Причины отказа от 2–4 пользователь не назвал.
- 23.12, итоговые мужские пары 27.12 в РТШОР, серия 1 (розыгрыш, сигнал за спиной, радость партнеров, вид сверху): до показа отбраковано — игрок за углом корта, пятый человек, смешанные команды, партнеры в разной форме. Причина: Gemini копирует ракурс фотографии. Ждет комментариев.
- 23.12, Египет, замена. Пользователь: заявлены мужские пары, а на обложке женщины; нужна надпись Sharm El Sheikh красивым шрифтом; «максимально реалистично». Перед сюжетом сверять разряд с записью на PlayOn. Фотореализм — `scenes.json` без `style`. Надпись по просьбе пользователя — только название места латиницей, оно одинаково на трех языках; буквы накладывает `title.py` в папке серии, не нейросеть. Серия 1 (друзья у сетки, удар с лета, ладони, общий вид) отправлена в бот, ждет комментариев. До показа исправлено: виброгасители как вторые мячи, взгляд мимо мяча, логотип на шортах.
- 23.12, РТШОР 27.12, комментарии пользователя к серии 1. 1: мяч оказался позади ракетки, а должен быть всегда впереди; игрок на передней стороне стоит в коридоре, а должен защищать правую часть корта. 2: в целом хорошая. 3: отличная, только нет сетки. 4: хорошая, но место не узнается. Дальше: перерисовать 3 с сеткой и показать.
- 23.12, Египет, фотосерия не подошла: «сейчас все очень скучно». Нужна завлекашка: обложка как у блокбастера или книги, герои — узбеки, китаец и европеец. Стиль: масло и гуашь широкой жесткой кистью, рубленые плоскости, один жесткий свет, теплые тени, яркий контур, легкая карикатурность в духе файтингов. Из ролика пользователя — гипербола и контраст синей ночи с теплым светом. Плакат рисуется полем `poster` в `scenes.json`, сюжеты: четверка, дуэль, смэш, погоня. Не нарисовано: на ключе Gemini кончились деньги (ошибка 402).
- 23.12, что работает в сильных плакатах (Challengers, Borg vs McEnroe, «В поисках утраченного ковчега», «Убойный футбол», Дрю Струзан, US Open 2025): одна мысль, один огромный предмет, два-три цвета, лица крупно, название примерно на пятую часть высоты. Схемы Египта: дуэль, погоня, четверка, смэш — `scheme.py` в папке серии, ждут выбора.
- 23.12, Египет, лист превью (одна картинка 1K вместо четырех 2K) отправлен в бот. Стиль и герои получились с первого раза. Править в чистовике: 1 — сетка похожа на дорогу; 2 — головы велики; 4 — дальние игроки стоят на горах. Нейросеть повторяет ошибки схемы: пропорции и сетку рисовать в схеме верно.
- 23.12, Египет, плакат-боевик не подошел: «стрем, надо сначала направление выбрать». Сначала направления (набросок и почерк), потом картинка. Настроение поездки — отдых, а не битва. Пользователь выбрал «Корт у моря» и «Заголовок — герой», на обоих нужен корт и реальная локация на фоне.
- Реальное место искать на страницах продажи отеля. У Jaz Elite Palace корт бирюзовый с розовым, белые аркады с красными нишами. Терракотовый корт прежних обложек — с картинки другой поездки. Фон — бумага, сцена — пятно с рваным краем мазка.
- В запросе не писать «date badge»: нейросеть рисует табличку с выдуманной датой. Писать «пустой угол, ничего не рисовать» и просить пересчитать людей.
- 23.12, Египет: из четырех превью пользователь выбрал 4 (буквы-монумент на корте отеля). Чистовик `4-v3.jpg` отправлен на утверждение. Прием: выбранное превью приложить последней картинкой к фото места, композиция сохраняется.
- 23.12, Египет: рисованный чистовик не взяли. Пользователю ближе прежняя композиция (друзья смеются у сетки), но только мужчины, фотореализм, контрастные цвета и крупные объемные буквы SHARM на фоне. Чистовик `4-v5.jpg` ждет утверждения.
- Место под дату: слева вверху 22% ширины и 40% высоты. Крупные буквы начинать с 24% ширины. После генерации проверить, что у каждого целая ракетка. Мелкие ошибки править этой же картинкой, а не рисовать заново.
- 23.12, Египет: пользователь дал свой фон (корт на закате, вывески Savoy). Вариант `4-v7.jpg`. Людей, перенесенных с другой картинки, сразу подгонять под свет фона; буквы — насыщенный желто-оранжевый.
- 23.12, Египет: утвержден `4-v7.jpg`, опубликован.
- 23.12: обложка во всю ширину (надпись, люди до края) — `"cover_whole": true` в `tournaments.json`: на странице турнира она целиком, без обрезки до 4:3.
- 23.12, РТШОР 27.12: пользователь выбрал 2, «Сигнал за спиной» (`2-v2.jpg`), опубликован. Сетка целиком в кадре, зал узнаваем.
