### Екрани Mini App. Простий текст; тег на кшталт <link>…</link> позначає
### частину, яку екран перетворює на елемент, і лишається в кожному перекладі.

## Помилки

error-unreachable = Ownify не відповідає. Спробуйте ще раз.
error-session-expired = Сеанс завершився. Відкрийте застосунок із Telegram ще раз.
error-unexpected = Щось пішло не так. Спробуйте ще раз.

## Позначки на обкладинках

cover-hi-res = Hi-Res
cover-lossy = З втратами

## Сторінка, якої немає

not-found-title = Сторінку не знайдено
not-found-hint = Цю частину застосунку вимкнено на сервері, або посилання застаріло.
not-found-home-button = На головну

## Навігація

nav-home = Головна
nav-library = Бібліотека
nav-search = Пошук
nav-queue = Черга
nav-settings = Параметри

nav-more = Ще

nav-label = Сторінки застосунку
nav-back = Назад

nav-queue-waiting =
    { $count ->
        [one] { $count } запит чекає на вашу відповідь
        [few] { $count } запити чекають на вашу відповідь
        [many] { $count } запитів чекають на вашу відповідь
       *[other] { $count } запиту чекає на вашу відповідь
    }

## Використовується в кількох місцях

open = Відкрити
close = Закрити

more-actions = Інші дії
remote-actions-button = Ще
remote-done = Готово: { $action }
load-more-button = Показати ще
clear-filters-button = Скинути фільтри
select-button = Вибрати
selection-count = Вибрано: { $count }
names-more = і ще { $count }
picker-search = Пошук
picker-nothing = Немає збігів
search-clear = Очистити пошук

setting-default = типово
setting-reset-button = Повернути типове

step-of = { $step } з { $count } · { $name }

## Стан запиту, на маленькій позначці

request-status-queued = У черзі
request-status-importing = Імпорт
request-status-imported = Імпортовано
request-status-processing_lyrics = Тексти
request-status-completed = Готово

request-status-completed_partial = Частково
request-status-failed = Не вдалося
request-status-cancelled = Скасовано

## Текст треку, на маленькій позначці

lyrics-chip-translated = Перекладено
lyrics-chip-translated_low_quality = Частковий переклад

lyrics-chip-untranslated = Лише оригінал
lyrics-chip-instrumental = Інструментальний
lyrics-chip-not_found = Текст не знайдено
lyrics-chip-pending = Очікує
lyrics-chip-failed = Не вдалося

lyrics-synced = синхронізовано

track-not-requested = поза запитом

## Тексти: що можна зробити

lyrics-translate-button =
    { $count ->
        [one] Перекласти { $count } трек
        [few] Перекласти { $count } треки
        [many] Перекласти { $count } треків
       *[other] Перекласти { $count } треку
    }
lyrics-language-title = Мова перекладу
lyrics-retry-button = Повторити пошук текстів
lyrics-retry-hint = Ще раз шукає тексти, яких не знайшлося, і перекладає те, що ще не має доброго перекладу.
lyrics-replace-title = Замінити виправлений текст?
lyrics-edited-chip = Виправлено
lyrics-edit-hint = Щоб виправити рядок, натисніть на нього
lyrics-line-original = Оригінал
lyrics-line-translation = Переклад
lyrics-line-text = Текст
lyrics-line-saved = Рядок збережено
lyrics-line-conflict = Текст за цей час змінився. Зараз рядок такий:
save-button = Зберегти
discard-button = Не зберігати
discard-title = Закрити без збереження?
discard-hint = Введений текст зникне.
lyrics-retranslate-button = Перекласти заново…
lyrics-retranslate-hint = Заново перекладає всі треки будь-якою мовою.
lyrics-run-started =
    { $count ->
        [one] Обробляється текст { $count } треку
        [few] Обробляються тексти { $count } треків
        [many] Обробляються тексти { $count } треків
       *[other] Обробляються тексти { $count } треку
    }

## Файли альбому

album-gapless = Альбом без пауз

album-not-continuous = Із паузами

## Головна

home-greeting = Вітаємо, { $name }!

stat-artists =
    { $count ->
        [one] виконавець
        [few] виконавці
        [many] виконавців
       *[other] виконавця
    }
stat-albums =
    { $count ->
        [one] альбом
        [few] альбоми
        [many] альбомів
       *[other] альбому
    }
stat-tracks =
    { $count ->
        [one] трек
        [few] треки
        [many] треків
       *[other] треку
    }
home-library-unavailable = Статистика бібліотеки недоступна
home-library-unavailable-hint = Navidrome не відповідає. Запити й параметри працюють.
home-in-progress = Виконується
home-open-queue = Відкрити чергу
home-weekly-open = Послухати знову
home-newest = Нові альбоми
home-all-albums = Усі альбоми

## Бібліотека

library-title = Бібліотека

library-views = Що показати
library-albums = Альбоми
library-artists = Виконавці
library-empty-title = Бібліотека порожня
library-empty-hint = Покладіть альбоми в папку з музикою на сервері й запустіть сканування.
scan-button = Сканувати бібліотеку
scan-running-button = Сканування…
library-scan-added =
    { $count ->
        [one] Додано { $count } нову папку: далі тексти й гучність.
        [few] Додано { $count } нові папки: далі тексти й гучність.
        [many] Додано { $count } нових папок: далі тексти й гучність.
       *[other] Додано { $count } нової папки: далі тексти й гучність.
    }
library-scan-nothing-new = У папці бібліотеки нічого нового.
library-scan-settling =
    { $count ->
        [one] { $count } папка ще копіюється: проскануйте пізніше.
        [few] { $count } папки ще копіюються: проскануйте пізніше.
        [many] { $count } папок ще копіюються: проскануйте пізніше.
       *[other] { $count } папки ще копіюється: проскануйте пізніше.
    }

album-order = Порядок альбомів
album-order-newest = Нові
album-order-recent = Недавно слухали

album-order-frequent = Часто слухали
album-order-random = Випадково
album-order-by-name = А–Я

genre-filter = Жанр
genre-any = Будь-який жанр

quality-filter = Формат
quality-any = Будь-який формат
quality-hires = Hi-Res
quality-lossless = Без втрат
quality-lossy = З втратами
albums-none-match = Немає відповідних альбомів
albums-none-played = Ще нічого не слухали
albums-none-played-hint = Альбоми з’являться тут, коли плеєр повідомить Navidrome про прослуховування під тим самим обліковим записом, який використовує Ownify.

artists-index = Виконавці за літерою

## Виконавець

artist-in-library = У вашій бібліотеці
artist-empty = Від цього виконавця ще нічого немає
artist-about = Про виконавця
artist-genres-source = Жанри: { $source }
artist-library-chip = У бібліотеці
show-more-button = Показати ще
show-less-button = Згорнути

## Альбом

album-label = Альбом
album-disc = Диск { $number }
album-lyrics-title = Тексти
album-lyrics-untranslated =
    { $count ->
        [one] { $count } трек лише з оригінальним текстом
        [few] { $count } треки лише з оригінальним текстом
        [many] { $count } треків лише з оригінальним текстом
       *[other] { $count } треку лише з оригінальним текстом
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } трек без тексту
        [few] { $count } треки без тексту
        [many] { $count } треків без тексту
       *[other] { $count } треку без тексту
    }
album-lyrics-complete = Тут усе є.
album-from-request = З вашого запиту
album-from-scan = Знайдено під час сканування бібліотеки
album-open-request = Відкрити запит
delete-album-button = Видалити альбом…
delete-track-button = Видалити трек…

## Пошук

search-field = Пошук у бібліотеці

search-field-links = Виконавець, альбом, пісня або посилання
search-button = Знайти
search-send-link-button = Надіслати посилання
search-too-short = Мінімальна кількість символів: { $min }.
search-too-long = Максимальна кількість символів: { $max }.
search-in-library = У вашій бібліотеці
search-none-in-library = У бібліотеці нічого не знайдено.

search-kind-artist = Виконавець
search-kind-song = Пісня
search-empty-title = Пошук у бібліотеці
search-empty-hint = Знаходьте виконавців, альбоми й пісні, які вже маєте.
search-link-hint = Пошук за посиланнями не працює: введіть виконавця, альбом або пісню.

## Черга та історія

queue-views = Які запити показати
queue-active = Активні
queue-everyone = Усі
queue-history = Історія
queue-empty-title = Зараз нічого не виконується
queue-empty-hint = Тут з’являються імпорт і обробка текстів.
queue-everyone-empty = Тут видно запити всіх, хто користується сервером.
queue-somebody = Хтось
queue-recent = Нещодавно завершені
queue-all-history = Уся історія
queue-select = Виберіть запит
history-field = Виконавець або назва, будь-якою абеткою

history-filter = Стан
history-any-status = Будь-який стан
history-none-match = Немає відповідних запитів
history-empty-title = Запитів ще немає

## Запит

request-kind-album = Альбом
request-kind-track = Трек
request-kind-playlist = Плейлист
request-kind-scan = Сканування бібліотеки
request-open-album-button = Відкрити в бібліотеці
share-title = Поділитися
share-hint = Посилання зможуть відкрити лише ті, хто має доступ до цього сервера.
request-retried = Запит надіслано ще раз
request-no-tracks = Треки з’являться тут, щойно потраплять до бібліотеки.

## Звук треку за результатами вимірювання

sound-loudness = Гучність
sound-track-gain = Підсилення треку
sound-album-gain = Підсилення альбому
sound-peak = Пік

sound-padding = Затримка / доповнення

sound-silence = Тиша, мс
sound-not-analyzed = Гучність ще не виміряно.
sound-range = Діапазон гучності
sound-bit-depth = Розрядність
sound-sample-rate = Частота дискретизації
sound-bitrate = Бітрейт
sound-bits = { $value } біт
sound-khz = { $value } кГц
sound-kbps = { $value } кбіт/с

## A track of the library

track-position = Трек { $number }
track-position-disc = Трек { $number } · диск { $disc }
track-sound-title = Звук
track-sound-analyzed = Виміряно
track-sound-pending = Очікує вимірювання
track-sound-unknown = Не виміряно
track-sound-pending-hint = Файл вимірюється невдовзі після появи в бібліотеці.
track-sound-unknown-hint = Сканування бібліотеки ще не знайшло цей альбом.
track-gain-hint = На стільки програвач із підтримкою ReplayGain змінює гучність, щоб уся музика звучала однаково гучно.
track-lyrics-all = Показати весь текст
track-similar-title = Схожі треки
track-similar-source = За даними ListenBrainz
track-in-library = У бібліотеці
track-in-queue = У черзі

## Параметри

settings-group-messages = Сповіщення
notify-lyrics-hint = Коли готовий ваш запит звідси. На запити з чату бот відповідає завжди.
notify-scans-hint = Що знайшло регулярне сканування і де в треках довга тиша
quiet-title = Тихі години
quiet-hint = У тихі години надходять лише запитання, і без звуку. Решта збереться в одне повідомлення вранці. Час — серверний.
quiet-from = З
quiet-to = До
settings-weekly-hint = Раз на тиждень бот без звуку нагадує про альбом, який ви могли забути
settings-group-interface = Інтерфейс
settings-interface-language = Мова інтерфейсу
settings-interface-language-hint = Застосунок і бот

settings-as-in-telegram = Як у Telegram

settings-machine-translated = машинний переклад
settings-look = Тема

theme-system = Системна
theme-light = Світла
theme-dark = Темна
settings-group-lyrics = Тексти
settings-translate = Переклад
settings-translate-hint = Вручну: тексти лишаються в оригіналі, доки ви не натиснете «Перекласти».
translate-auto = Автоматично
translate-manual = Вручну
settings-lyrics-language = Мова текстів
settings-lyrics-language-hint = Цією мовою перекладаються тексти пісень

glossary-title = Глосарій
glossary-about = Слова виконавця, які завжди перекладаються однаково
glossary-lead = Ці слова у виконавця завжди перекладаються однаково. Глосарій спільний для всіх на цьому сервері.
glossary-artist = Виконавець
glossary-choose = Вибрати виконавця
glossary-terms = Термінів: { $count }
glossary-empty = Термінів поки немає.
glossary-empty-hint = Варто додати імена, місця та повторювані образи.
glossary-add-button = Додати термін
glossary-add-line = До глосарія
glossary-note = Пояснення (необов’язково)
glossary-note-example = звертання на «ти»
glossary-saved = Термін збережено
glossary-affected = Перекладених пісень із цим словом: { $count }. Щоб застосувати термін, перекладіть їхні альбоми знову.
glossary-hints-title = Перекладено по-різному
glossary-hints-lead = Ці рядки є в кількох піснях. Натисніть на рядок, щоб зробити його терміном.
glossary-delete-title = Видалити термін?
glossary-delete-hint = Уже зроблені з ним переклади залишаться.

storage-area-library = Бібліотека
storage-area-backups = Резервні копії
storage-area-import = Чекають на імпорт
storage-area-cleanable = Можна звільнити: { $size }
storage-scan = Пошук нової музики
storage-scan-every = раз на { $hours } год
storage-scan-manual = під час запуску та вручну
storage-clean-button = Очистити
storage-clean-title = Очистити диск?
storage-clean-hint = Видаляються тимчасові файли та залишки перерваної роботи. Музика в бібліотеці залишається.
storage-clean-done = Звільнено: { $size }

server-settings-title = Налаштування сервера
server-settings-hint = Ці налаштування діють для всіх.
server-translate-hint = Якщо вимкнути, тексти не перекладаються ні в кого.
server-group-defaults = Для тих, хто не вибрав сам
server-as-interface = Як в інтерфейсі
server-interface-language-hint = Для тих, чий Telegram мовою, якої в Ownify немає.
server-group-limits = Ліміти на людину
limit-requests-hint = Плейлист або імпорт рахується як один.
limit-tokens-hint = Одна пісня — близько 2000. Коли ліміт вичерпано, тексти лишаються без перекладу.
limit-as-server = Як у всіх: { $value }

settings-group-administration = Адміністрування
people-title = Люди
people-hint = Кому доступні бот і Mini App
people-you-chip = ви
people-admin = Адміністратор
people-named = З налаштувань сервера
people-use-today = Сьогодні: запити { $requests }, токени перекладу { $tokens }
people-limits-button = Ліміти
people-limits-title = Ліміти: { $name }
people-joined = За запрошенням, { $date }
people-unnamed = Користувач { $id }
people-remove-button = Прибрати
people-remove-title = Закрити доступ: { $name }?
people-remove-hint = Бот і Mini App перестануть відповідати протягом хвилини. Музика й історія залишаться.
people-removed = Доступ закрито: { $name }
invitations-open = Чинні запрошення
invitation-until = До { $date }
invitation-made = Створено { $date }
invitation-made-by = Автор: { $name }, { $date }
invitation-new-button = Запросити
invitation-title = Запрошення
invitation-hint = До { $date } посилання підійде одній людині. Більше воно не показується.
invitation-revoked-toast = Посилання більше не працює
link-copy-button = Копіювати
link-copied = Посилання скопійовано
link-no-bot = Адреса бота ще невідома: запустіть бота й відкрийте сторінку знову.

settings-lines = Рядки
lines-translated = Лише переклад
lines-bilingual = Оригінал + переклад
settings-romanized = CJK латиницею
settings-romanized-hint = Додає до китайських, японських і корейських рядків прочитання латинськими літерами
settings-group-about = Про застосунок
about-version = Версія
about-modules = Модулі

about-no-modules = немає
about-changes = Що нового
about-changes-button = Журнал змін

## Configuration check

checks-again-button = Перевірити знову
checks-just-now = Щойно перевірено
server-budget-hint = На весь сервер. Коли його витрачено, до наступного дня нічого не перекладається.

## Import of own files

import-title = Імпорт
import-hint = Власні файли з папки на сервері
import-intro = Ownify читає теги й назви файлів, розкладає музику в бібліотеці та додає тексти й обкладинки. Папка на сервері:
import-open-files-button = Відкрити файли
import-originals = Вихідні файли
import-originals-keep = Залишити
import-originals-move = Перемістити
import-originals-keep-hint = Залишаться в папці. Разом із бібліотекою можуть зайняти вдвічі більше місця.
import-originals-move-hint = Зникнуть із папки, щойно потраплять до бібліотеки. Найкраще для великого архіву.
import-translate = Перекладати тексти
import-translate-hint = Витрачає запити до мовної моделі. Альбом можна перекласти й пізніше.
import-start-button = Імпортувати
import-check-button = Спершу перевірити
import-stop-button = Зупинити
import-checking = Переглядаємо файли
import-running = Імпортуємо
import-cancelled = Імпорт зупинено. Усе, що вже в бібліотеці, там і залишиться.
import-disk-full = Імпорт перервано: диск майже заповнений.
import-failed = Імпорт перервано через помилку.
import-nothing-new = У папці нічого нового.
import-result-check = Це лише перевірка: нічого не змінено
import-result-done = Останній імпорт
import-stat-new = Нові
import-stat-present = Уже в бібліотеці
import-stat-left = Пропущені
import-settling = Ще копіюються файли: { $count }. Повторіть імпорт трохи пізніше.
import-recognition-failed = Сервіс, що впізнає пісні за звуком, не відповів. Частина файлів могла лишитися без назви.
import-left-title = Що пропущено
import-albums-title = Альбоми й треки
import-reason-conflict = У бібліотеці вже є інший файл цього треку. Виберіть, що робити, і повторіть імпорт.
import-reason-unknown = Ні теги, ні назва файлу не кажуть, що це за пісня.
import-reason-unreadable = Файл пошкоджений, або це не музика.
import-reason-not-replaced = Не вдалося замінити файл у бібліотеці.
import-reason-failed = Не вдалося імпортувати файл.
import-decide-skip = Пропустити
import-decide-replace = Замінити
import-decide-both = Залишити обидва

## Trimming a track, and the page of long silence

trim-title = Обрізання
trim-hint = Можна залишити лише частину треку — наприклад, без довгої кінцівки.
trim-silence-button = Обрізати тишу
trim-choose-button = Вибрати частину
trim-start = Початок
trim-end = Кінець
trim-keep = Залишиться: { $start } – { $end } · { $length }
trim-listen-button = Послухати
trim-listen-end-button = Послухати кінець
trim-stop-button = Стоп
trim-question = Обрізати трек?
trim-question-hint = Буде назавжди відрізано: { $length }. Текст пісні зсунеться разом із музикою.
trim-done = Готово. Тепер трек триває { $length }
silence-page-title = Довга тиша
silence-page-hint = Треки, що починаються або закінчуються довгою тишею. Відрізане не повернути.
silence-none = Довгої тиші немає
silence-trim-all-button = Обрізати всі
silence-all-question = Обрізати всі ці треки?
silence-all-hint = Довгу тишу буде відрізано назавжди.
silence-all-done = Обрізано треків: { $count }
silence-all-failed = Не вдалося обрізати: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Караоке
# What there is: times of every word; a copy without the voice
sing-chip-words = По словах
sing-chip-instrumental = Без голосу
sing-open-button = Відкрити караоке
sing-remove-words-button = Видалити розмітку слів…
sing-remove-instrumental-button = Видалити мінусовку…
sing-remove-words-question = Видалити розмітку слів?
sing-remove-instrumental-question = Видалити версію без голосу?
sing-remove-hint = Трек і його текст залишаться. Видалене можна зробити знову.
sing-removed = Видалено
# Instead of the text on the page of singing
sing-no-times = Поки невідомо, коли співається який рядок.
# Labels for screen readers
sing-play = Слухати
sing-pause = Пауза
sing-position = Місце в треку
# With or without the voice of the singer
sing-version = Голос виконавця
sing-without-voice = Без голосу
sing-with-voice = З голосом

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Цей пристрій
# What a device is; also its name when nothing else is known
device-kind-browser = Браузер
device-kind-program = Програма
device-kind-android = Застосунок для Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Щоб додати пристрій, надішліть /devices боту Ownify в Telegram.
# $name: "Firefox on Linux"
device-added = Вхід виконано: { $name }
# $time: "9:41"
device-code-left = Діє ще { $time }
device-code-expired = Термін дії коду минув.
device-code-new-button = Новий код
device-code-copy-button = Скопіювати код
device-code-copied = Код скопійовано
sign-in-title = Вхід до Ownify
# Where the code comes from
sign-in-hint = Надішліть /devices боту Ownify в Telegram і виберіть «Додати пристрій»: він покаже код.
# Above the field for the code
sign-in-code = Код
# Above the field for the name
sign-in-device = Назва цього пристрою
# "Firefox on Linux"
sign-in-device-name = { $browser } на { $system }
sign-in-button = Увійти
