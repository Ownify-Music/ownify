### Экраны Mini App. Простой текст; тег вида <link>…</link> отмечает часть,
### которую экран превращает в элемент, и сохраняется в переводе.

## Ошибки

error-unreachable = Ownify не отвечает. Попробуйте ещё раз.
error-session-expired = Сеанс истёк. Откройте приложение из Telegram заново.
error-unexpected = Что-то пошло не так. Попробуйте ещё раз.

## Метки на обложках (не больше двух коротких слов)

cover-hi-res = Hi-Res
cover-lossy = С потерями

## Страница, которой нет

not-found-title = Страница не найдена
not-found-hint = Эта часть приложения выключена на сервере, или ссылка устарела.
not-found-home-button = На главную

## Навигация

nav-home = Главная
nav-library = Библиотека
nav-search = Поиск
nav-queue = Очередь
nav-settings = Настройки

nav-more = Ещё

nav-label = Страницы приложения
nav-back = Назад

nav-queue-waiting =
    { $count ->
        [one] { $count } запрос ждёт ответа
        [few] { $count } запроса ждут ответа
        [many] { $count } запросов ждут ответа
       *[other] { $count } запроса ждут ответа
    }

## В нескольких местах

open = Открыть
close = Закрыть

more-actions = Другие действия
remote-actions-button = Ещё
remote-done = Готово: { $action }
load-more-button = Показать ещё
clear-filters-button = Сбросить фильтры
select-button = Выбрать
selection-count = Выбрано: { $count }
names-more = и ещё { $count }
picker-search = Поиск
picker-nothing = Ничего не подходит
search-clear = Очистить поиск

setting-default = по умолчанию
setting-reset-button = Вернуть по умолчанию

step-of = { $step } из { $count } · { $name }

## Состояние запроса, на маленькой метке

request-status-queued = В очереди
request-status-importing = Добавляется
request-status-imported = Добавлено
request-status-processing_lyrics = Тексты
request-status-completed = Готово

request-status-completed_partial = Частично
request-status-failed = Ошибка
request-status-cancelled = Отменено

## Текст трека, на маленькой метке

lyrics-chip-translated = Переведён
lyrics-chip-translated_low_quality = Переведён частично

lyrics-chip-untranslated = Только оригинал
lyrics-chip-instrumental = Инструментал
lyrics-chip-not_found = Текст не найден
lyrics-chip-pending = Ожидает
lyrics-chip-failed = Ошибка

lyrics-synced = с синхронизацией

track-not-requested = не запрошен

## Тексты: что можно сделать

lyrics-translate-button =
    { $count ->
        [one] Перевести { $count } трек
        [few] Перевести { $count } трека
        [many] Перевести { $count } треков
       *[other] Перевести { $count } трека
    }
lyrics-language-title = Перевести на
lyrics-retry-button = Повторить поиск текстов
lyrics-retry-hint = Ещё раз ищет ненайденные тексты и переводит то, у чего нет хорошего перевода.
lyrics-replace-title = Заменить исправленный текст?
lyrics-edited-chip = Исправлено
lyrics-edit-hint = Чтобы исправить строку, нажмите на неё
lyrics-line-original = Оригинал
lyrics-line-translation = Перевод
lyrics-line-text = Текст
lyrics-line-saved = Строка сохранена
lyrics-line-conflict = Текст за это время изменился. Сейчас строка такая:
save-button = Сохранить
discard-button = Не сохранять
discard-title = Закрыть без сохранения?
discard-hint = Введённый текст пропадёт.
lyrics-retranslate-button = Перевести заново…
lyrics-retranslate-hint = Переводит все треки заново, на любой язык.
lyrics-run-started =
    { $count ->
        [one] Обрабатывается текст { $count } трека
        [few] Обрабатываются тексты { $count } треков
        [many] Обрабатываются тексты { $count } треков
       *[other] Обрабатываются тексты { $count } треков
    }

## Файлы альбома

album-gapless = Без пауз между треками

album-not-continuous = С паузами между треками

## Главная

home-greeting = Привет, { $name }!

stat-artists =
    { $count ->
        [one] исполнитель
        [few] исполнителя
        [many] исполнителей
       *[other] исполнителя
    }
stat-albums =
    { $count ->
        [one] альбом
        [few] альбома
        [many] альбомов
       *[other] альбома
    }
stat-tracks =
    { $count ->
        [one] трек
        [few] трека
        [many] треков
       *[other] трека
    }
home-library-unavailable = Сведения о библиотеке недоступны
home-library-unavailable-hint = Navidrome не отвечает. Запросы и настройки работают.
home-in-progress = В работе
home-open-queue = Открыть очередь
home-weekly-open = Послушать снова
home-newest = Новые альбомы
home-all-albums = Все альбомы

## Библиотека

library-title = Библиотека

library-views = Что показать
library-albums = Альбомы
library-artists = Исполнители
library-empty-title = Библиотека пуста
library-empty-hint = Положите альбомы в папку с музыкой на сервере и запустите сканирование.
scan-button = Сканировать
scan-running-button = Сканирую…
library-scan-added =
    { $count ->
        [one] Добавлена { $count } новая папка: тексты и громкость будут чуть позже.
        [few] Добавлены { $count } новые папки: тексты и громкость будут чуть позже.
        [many] Добавлено { $count } новых папок: тексты и громкость будут чуть позже.
       *[other] Добавлены { $count } новые папки: тексты и громкость будут чуть позже.
    }
library-scan-nothing-new = В папке библиотеки нет ничего нового.
library-scan-settling =
    { $count ->
        [one] { $count } папка ещё копируется: повторите позже.
        [few] { $count } папки ещё копируются: повторите позже.
        [many] { $count } папок ещё копируются: повторите позже.
       *[other] { $count } папки ещё копируются: повторите позже.
    }

album-order = Порядок альбомов
album-order-newest = Новые
album-order-recent = Недавно слушали

album-order-frequent = Часто слушают
album-order-random = Случайные
album-order-by-name = А–Я

genre-filter = Жанр
genre-any = Любой жанр

quality-filter = Формат
quality-any = Любой формат
quality-hires = Hi-Res
quality-lossless = Без потерь
quality-lossy = С потерями
albums-none-match = Нет подходящих альбомов
albums-none-played = Ещё ничего не слушали
albums-none-played-hint = Альбомы появятся здесь, когда плеер сообщит о прослушивании в Navidrome под той же учётной записью, которую использует Ownify.

artists-index = Исполнители по буквам

## Исполнитель

artist-in-library = В вашей библиотеке
artist-empty = От этого исполнителя пока ничего нет
artist-about = Об исполнителе
artist-genres-source = Жанры: { $source }
artist-library-chip = В библиотеке
show-more-button = Показать ещё
show-less-button = Свернуть

## Альбом

album-label = Альбом
album-disc = Диск { $number }
album-lyrics-title = Тексты
album-lyrics-untranslated =
    { $count ->
        [one] { $count } трек только с оригинальным текстом
        [few] { $count } трека только с оригинальным текстом
        [many] { $count } треков только с оригинальным текстом
       *[other] { $count } трека только с оригинальным текстом
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } трек без текста
        [few] { $count } трека без текста
        [many] { $count } треков без текста
       *[other] { $count } трека без текста
    }
album-lyrics-complete = Здесь всё на месте.
album-from-request = Из вашего запроса
album-from-scan = Найден сканированием библиотеки
album-open-request = Открыть запрос
delete-album-button = Удалить альбом…
delete-track-button = Удалить трек…

## Поиск

search-field = Поиск по библиотеке

search-field-links = Исполнитель, альбом, песня или ссылка
search-button = Найти
search-send-link-button = Отправить
search-too-short = Введите хотя бы { $min } символа.
search-too-long = В поиске может быть не больше { $max } символов.
search-in-library = В вашей библиотеке
search-none-in-library = В вашей библиотеке ничего нет.

search-kind-artist = Исполнитель
search-kind-song = Песня
search-empty-title = Поиск по библиотеке
search-empty-hint = Найдите исполнителей, альбомы и песни, которые у вас уже есть.
search-link-hint = По ссылкам поиска нет: введите исполнителя, альбом или песню.

## Очередь и история

queue-views = Какие запросы показать
queue-active = Активные
queue-everyone = Все
queue-history = История
queue-empty-title = Сейчас ничего не выполняется
queue-empty-hint = Здесь появятся добавление музыки и обработка текстов.
queue-everyone-empty = Здесь видны запросы всех, кто пользуется сервером.
queue-somebody = Кто-то
queue-recent = Недавно завершённые
queue-all-history = Вся история
queue-select = Выберите запрос
history-field = Исполнитель или название, на любом языке

history-filter = Состояние
history-any-status = Любое состояние
history-none-match = Нет подходящих запросов
history-empty-title = Запросов пока нет

## Запрос

request-kind-album = Альбом
request-kind-track = Трек
request-kind-playlist = Плейлист
request-kind-scan = Сканирование библиотеки
request-open-album-button = Открыть в библиотеке
share-title = Поделиться
share-hint = Ссылку смогут открыть только те, у кого есть доступ к этому серверу.
request-retried = Запрос отправлен ещё раз
request-no-tracks = Треки появятся здесь, когда попадут в библиотеку.

## Звук трека, как он измерен

sound-loudness = Громкость
sound-track-gain = Поправка трека
sound-album-gain = Поправка альбома
sound-peak = Пик

sound-padding = Отступы кодека

sound-silence = Тишина, мс
sound-not-analyzed = Громкость ещё не измерена.
sound-range = Диапазон громкости
sound-bit-depth = Разрядность
sound-sample-rate = Частота дискретизации
sound-bitrate = Битрейт
sound-bits = { $value } бит
sound-khz = { $value } кГц
sound-kbps = { $value } кбит/с

## A track of the library

track-position = Трек { $number }
track-position-disc = Трек { $number } · диск { $disc }
track-sound-title = Звук
track-sound-analyzed = Измерен
track-sound-pending = Ждёт измерения
track-sound-unknown = Не измерен
track-sound-pending-hint = Файл измеряется вскоре после появления в библиотеке.
track-sound-unknown-hint = Сканирование библиотеки ещё не нашло этот альбом.
track-gain-hint = На столько плеер с поддержкой ReplayGain меняет громкость, чтобы вся музыка звучала одинаково громко.
track-lyrics-all = Показать весь текст
track-similar-title = Похожие треки
track-similar-source = По данным ListenBrainz
track-in-library = В библиотеке
track-in-queue = В очереди

## Настройки

settings-group-messages = Уведомления
notify-lyrics-hint = Когда готово то, что вы запросили здесь. На запросы из чата бот отвечает всегда.
notify-scans-hint = Что нашло регулярное сканирование и где в треках долгая тишина
quiet-title = Тихие часы
quiet-hint = В тихие часы приходят только вопросы, и без звука. Остальное соберётся в одно сообщение утром. Время — серверное.
quiet-from = С
quiet-to = До
settings-weekly-hint = Раз в неделю бот без звука напоминает об альбоме, который вы могли забыть
settings-group-interface = Интерфейс
settings-interface-language = Язык интерфейса
settings-interface-language-hint = Приложение и бот

settings-as-in-telegram = Как в Telegram

settings-machine-translated = машинный перевод
settings-look = Тема

theme-system = Системная
theme-light = Светлая
theme-dark = Тёмная
settings-group-lyrics = Тексты песен
settings-translate = Перевод
settings-translate-hint = Вручную: тексты остаются в оригинале, пока вы не нажмёте «Перевести».
translate-auto = Автоматически
translate-manual = Вручную
settings-lyrics-language = Язык перевода
settings-lyrics-language-hint = На него переводятся тексты

glossary-title = Глоссарий
glossary-about = Слова исполнителя, которые всегда переводятся одинаково
glossary-lead = Эти слова у исполнителя всегда переводятся одинаково. Глоссарий общий для всех на этом сервере.
glossary-artist = Исполнитель
glossary-choose = Выбрать исполнителя
glossary-terms = Терминов: { $count }
glossary-empty = Терминов пока нет.
glossary-empty-hint = Стоит добавить имена, места и повторяющиеся образы.
glossary-add-button = Добавить термин
glossary-add-line = В глоссарий
glossary-note = Пояснение (необязательно)
glossary-note-example = обращение на «ты»
glossary-saved = Термин сохранён
glossary-affected = Переведённых песен с этим словом: { $count }. Чтобы применить термин, переведите их альбомы заново.
glossary-hints-title = Переведено по-разному
glossary-hints-lead = Эти строки есть в нескольких песнях. Нажмите на строку, чтобы сделать её термином.
glossary-delete-title = Удалить термин?
glossary-delete-hint = Уже сделанные с ним переводы останутся.

storage-area-library = Библиотека
storage-area-backups = Резервные копии
storage-area-import = Ждут импорта
storage-area-cleanable = Можно освободить: { $size }
storage-scan = Поиск новой музыки
storage-scan-every = раз в { $hours } ч
storage-scan-manual = при запуске и вручную
storage-clean-button = Очистить
storage-clean-title = Очистить диск?
storage-clean-hint = Удаляются временные файлы и остатки прерванной работы. Музыка в библиотеке остаётся.
storage-clean-done = Освобождено: { $size }

server-settings-title = Настройки сервера
server-settings-hint = Эти настройки действуют для всех.
server-translate-hint = Если выключить, тексты не переводятся ни у кого.
server-group-defaults = Для тех, кто не выбрал сам
server-as-interface = Как у интерфейса
server-interface-language-hint = Для тех, чей Telegram на языке, которого в Ownify нет.
server-group-limits = Лимиты на человека
limit-requests-hint = Плейлист или импорт считается за один.
limit-tokens-hint = Одна песня — около 2000. Когда лимит исчерпан, тексты остаются без перевода.
limit-as-server = Как у всех: { $value }

settings-group-administration = Администрирование
people-title = Люди
people-hint = Кому доступны бот и Mini App
people-you-chip = вы
people-admin = Администратор
people-named = Из настроек сервера
people-use-today = Сегодня: запросы { $requests }, токены перевода { $tokens }
people-limits-button = Лимиты
people-limits-title = Лимиты: { $name }
people-joined = По приглашению, { $date }
people-unnamed = Пользователь { $id }
people-remove-button = Убрать
people-remove-title = Закрыть доступ: { $name }?
people-remove-hint = Бот и Mini App перестанут отвечать в течение минуты. Музыка и история останутся.
people-removed = Доступ закрыт: { $name }
invitations-open = Действующие приглашения
invitation-until = До { $date }
invitation-made = Создано { $date }
invitation-made-by = Автор: { $name }, { $date }
invitation-new-button = Пригласить
invitation-title = Приглашение
invitation-hint = До { $date } ссылка подойдёт одному человеку. Больше она не показывается.
invitation-revoked-toast = Ссылка больше не работает
link-copy-button = Копировать
link-copied = Ссылка скопирована
link-no-bot = Адрес бота ещё неизвестен: запустите бота и откройте страницу снова.

settings-lines = Строки
lines-translated = Только перевод
lines-bilingual = Оригинал + перевод
settings-romanized = Романизация CJK
settings-romanized-hint = Добавляет чтение латиницей к китайским, японским и корейским строкам
settings-group-about = О приложении
about-version = Версия
about-modules = Модули

about-no-modules = нет
about-changes = Что нового
about-changes-button = Список изменений

## Configuration check

checks-again-button = Проверить снова
checks-just-now = Проверено только что
server-budget-hint = На весь сервер. Когда он потрачен, до следующего дня ничего не переводится.

## Import of own files

import-title = Импорт
import-hint = Свои файлы из папки на сервере
import-intro = Ownify читает теги и имена файлов, раскладывает музыку по библиотеке и добавляет тексты и обложки. Папка на сервере:
import-open-files-button = Открыть файлы
import-originals = Исходные файлы
import-originals-keep = Оставить
import-originals-move = Переместить
import-originals-keep-hint = Останутся в папке. Вместе с библиотекой могут занять вдвое больше места.
import-originals-move-hint = Исчезнут из папки, как только попадут в библиотеку. Лучше всего для большого архива.
import-translate = Переводить тексты
import-translate-hint = Тратит запросы к языковой модели. Альбом можно перевести и позже.
import-start-button = Импортировать
import-check-button = Сначала проверить
import-stop-button = Остановить
import-checking = Просматриваем файлы
import-running = Импортируем
import-cancelled = Импорт остановлен. Всё, что уже в библиотеке, там и останется.
import-disk-full = Импорт прерван: диск почти заполнен.
import-failed = Импорт прерван из-за ошибки.
import-nothing-new = В папке нет ничего нового.
import-result-check = Это только проверка: ничего не изменено
import-result-done = Последний импорт
import-stat-new = Новые
import-stat-present = Уже в библиотеке
import-stat-left = Пропущены
import-settling = Ещё копируются файлы: { $count }. Повторите импорт чуть позже.
import-recognition-failed = Сервис, который узнаёт песни по звуку, не ответил. Часть файлов могла остаться без названия.
import-left-title = Что пропущено
import-albums-title = Альбомы и треки
import-reason-conflict = В библиотеке уже есть другой файл этого трека. Выберите, что делать, и запустите импорт ещё раз.
import-reason-unknown = Ни теги, ни имя файла не говорят, что это за песня.
import-reason-unreadable = Файл повреждён, или это не музыка.
import-reason-not-replaced = Не удалось заменить файл в библиотеке.
import-reason-failed = Не удалось импортировать файл.
import-decide-skip = Пропустить
import-decide-replace = Заменить
import-decide-both = Оставить оба

## Trimming a track, and the page of long silence

trim-title = Обрезка
trim-hint = Можно оставить только часть трека — например, без долгой концовки.
trim-silence-button = Обрезать тишину
trim-choose-button = Выбрать часть
trim-start = Начало
trim-end = Конец
trim-keep = Останется: { $start } – { $end } · { $length }
trim-listen-button = Послушать
trim-listen-end-button = Послушать конец
trim-stop-button = Стоп
trim-question = Обрезать трек?
trim-question-hint = Будет навсегда отрезано: { $length }. Текст песни сдвинется вместе с музыкой.
trim-done = Готово. Теперь трек длится { $length }
silence-page-title = Долгая тишина
silence-page-hint = Треки, которые начинаются или заканчиваются долгой тишиной. Отрезанное не вернуть.
silence-none = Долгой тишины нет
silence-trim-all-button = Обрезать все
silence-all-question = Обрезать все эти треки?
silence-all-hint = Долгая тишина будет отрезана навсегда.
silence-all-done = Обрезано треков: { $count }
silence-all-failed = Не удалось обрезать: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Караоке
# What there is: times of every word; a copy without the voice
sing-chip-words = По словам
sing-chip-instrumental = Без голоса
sing-open-button = Открыть караоке
sing-remove-words-button = Удалить разметку слов…
sing-remove-instrumental-button = Удалить минусовку…
sing-remove-words-question = Удалить разметку слов?
sing-remove-instrumental-question = Удалить версию без голоса?
sing-remove-hint = Трек и его текст останутся. Удалённое можно сделать заново.
sing-removed = Удалено
# Instead of the text on the page of singing
sing-no-times = Пока неизвестно, когда поётся какая строка.
# Labels for screen readers
sing-play = Слушать
sing-pause = Пауза
sing-position = Место в треке
# With or without the voice of the singer
sing-version = Голос исполнителя
sing-without-voice = Без голоса
sing-with-voice = С голосом

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Это устройство
# What a device is; also its name when nothing else is known
device-kind-browser = Браузер
device-kind-program = Программа
device-kind-android = Приложение для Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Чтобы добавить устройство, отправьте /devices боту Ownify в Telegram.
# $name: "Firefox on Linux"
device-added = Вход выполнен: { $name }
# $time: "9:41"
device-code-left = Действует ещё { $time }
device-code-expired = Срок действия кода истёк.
device-code-new-button = Новый код
device-code-copy-button = Скопировать код
device-code-copied = Код скопирован
sign-in-title = Вход в Ownify
# Where the code comes from
sign-in-hint = Отправьте /devices боту Ownify в Telegram и выберите «Добавить устройство»: он покажет код.
# Above the field for the code
sign-in-code = Код
# Above the field for the name
sign-in-device = Название этого устройства
# "Firefox on Linux"
sign-in-device-name = { $browser } на { $system }
sign-in-button = Войти
