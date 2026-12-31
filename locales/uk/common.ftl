### Слова, спільні для бота і Mini App. Простий текст, без розмітки.

retry = Повторити
unknown = Невідомо
artist-albums =
    { $count ->
        [one] { $count } альбом у бібліотеці
        [few] { $count } альбоми в бібліотеці
        [many] { $count } альбомів у бібліотеці
       *[other] { $count } альбому в бібліотеці
    }
artist-similar = Схожі виконавці
album-count =
    { $count ->
        [one] { $count } альбом
        [few] { $count } альбоми
        [many] { $count } альбомів
       *[other] { $count } альбому
    }
track-count =
    { $count ->
        [one] { $count } трек
        [few] { $count } треки
        [many] { $count } треків
       *[other] { $count } треку
    }
artist-count =
    { $count ->
        [one] { $count } виконавець
        [few] { $count } виконавці
        [many] { $count } виконавців
       *[other] { $count } виконавця
    }
stats-lyrics = Тексти: перекладено { $translated }, синхронізовано { $synced }
stats-size = { $size } на диску
weekly-title = Альбом тижня
notify-lyrics = Запити з Mini App
notify-scans = Сканування бібліотеки

## Чому щось відхилено або не вдалося. Кінець id — код backend.

problem-auth_invalid = Доступ не підтверджено. Відкрийте Mini App з Telegram ще раз; якщо не допоможе, перевірте налаштування сервера.
problem-user_not_allowed = У вас немає доступу до Ownify
problem-not_owner = Це належить іншому користувачеві
problem-admin_only = Це може лише адміністратор
problem-invitation_invalid = Це запрошення більше не діє. Попросіть нове.
problem-nothing_shared = Це посилання нікуди не веде: можливо, музику видалили.
problem-user_not_found = Ця людина вже не має доступу
problem-not_removable = Цю людину вказано у файлі налаштувань сервера
problem-request_not_found = Такого запиту немає
problem-track_not_found = У цьому запиті немає такого треку
problem-lyrics_not_found = Для цього треку немає збереженого тексту
problem-lyrics_changed = Текст пісні за цей час змінився
problem-lyrics_busy = Над текстом цієї пісні зараз триває робота
problem-invalid_line = Такий текст не можна записати в рядок пісні
problem-lyrics_edited = Цей текст виправлено вручну
problem-lyrics_not_written = Не вдалося записати файл із текстом
problem-invalid_range = Від треку має залишитися щонайменше 5 секунд, і щось треба відрізати
problem-track_changed = Трек за цей час змінився. Погляньте на нього ще раз.
problem-trim_failed = Не вдалося обрізати трек. Файл залишився таким, як був.
problem-invalid_term = Такий запис не можна додати до глосарія
problem-glossary_full = У цього виконавця вже гранична кількість термінів
problem-term_not_found = Такого терміна вже немає
problem-library_item_not_found = Цього немає в бібліотеці
problem-artist_not_found = Такого виконавця немає
problem-invalid_request = У запиті щось не так: перевірте його і спробуйте ще раз
problem-invalid_setting = Таке значення не дозволено
problem-already_running =
    { $what ->
        [lyrics] Тексти вже обробляються: зачекайте, доки це завершиться
        [audio] Аналіз гучності вже триває
        [request] Такий самий запит уже виконується
        [scan] Бібліотека вже сканується: звіт скоро буде
       *[other] Це вже виконується
    }
problem-wrong_state = Запит ще виконується: зачекайте, доки він завершиться
problem-not_retryable = Повторити можна лише невдалий запит
problem-album_busy = З цими файлами ще працює запит: зачекайте, доки він завершиться
problem-cleanup_running = Очищення вже триває
problem-not_registered = Ownify ще не знає цих файлів. Проскануйте бібліотеку й спробуйте знову
problem-no_tracks = У бібліотеці немає треків із цього запиту
problem-up_to_date = Тексти вже актуальні
problem-translation_disabled = На цьому сервері переклад вимкнено
problem-weekly_album_disabled = На цьому сервері альбом тижня вимкнено
problem-rate_limited =
    { $seconds ->
        [one] Забагато запитів: спробуйте через { $seconds } секунду
        [few] Забагато запитів: спробуйте через { $seconds } секунди
        [many] Забагато запитів: спробуйте через { $seconds } секунд
       *[other] Забагато запитів: спробуйте через { $seconds } секунди
    }
problem-daily_limit = Денний ліміт запитів вичерпано: { $limit }. Спробуйте завтра.
problem-active_limit = Одночасно можуть виконуватися запити: { $limit }. Зачекайте, доки один завершиться.
problem-translation_limit = Ваш ліміт перекладу на сьогодні вичерпано. Спробуйте завтра.
problem-navidrome_unavailable = Музична бібліотека (Navidrome) не відповідає. Спробуйте пізніше.
problem-not_ready = Ownify ще не готовий. Спробуйте за хвилину.
problem-extension_unavailable = Модуль не відповідає. Спробуйте пізніше.
problem-extension_refused = Модуль зараз не може цього зробити
problem-extension_timeout = Модуль працював надто довго, очікування припинено. Спробуйте ще раз.
problem-extension_failed = Модуль не впорався із завданням. Подробиці — у його журналі.
problem-extension_not_permitted = Модулю це не дозволено
problem-llm_unavailable = На цьому сервері не налаштовано мовну модель
problem-llm_limit_reached = Денний ліміт мовної моделі вичерпано. Спробуйте завтра.
problem-translation_paused = Бюджет моделі на сьогодні витрачено: до завтра нічого не перекладається
problem-no_answer = Не відповідає
problem-database_not_writable = Не вдається записати до бази даних: перевірте диск і права на нього
problem-navidrome_no_login = Не задано логін і пароль: NAVIDROME_USER і NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome не приймає логін і пароль із налаштувань
problem-llm_no_key = Ключ не задано, тому нічого не перекладається: LLM_API_KEY
problem-llm_key_rejected = Мовна модель не приймає ключ: перевірте LLM_API_KEY
problem-llm_no_answer = Мовна модель не відповідає
problem-budget_without_prices = Без цін бюджет не діє: задайте LLM_PRICE_INPUT і LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Жоден сервіс текстів не відповідає
problem-disk_low = На диску закінчується місце
problem-backup_missing = За останні два дні немає жодної копії
problem-backup_unreadable = Останню копію не вдалося прочитати. Зробіть нову й перевірте диск.
problem-offsite_no_answer = Сервіс, який надсилає копії, не відповідає
problem-offsite_failed = Останню копію не вдалося надіслати. Подробиці — у журналі сервера.
problem-unexpected = Щось пішло не так. Подробиці — в журналі сервера.
problem-unknown = Не вдалося: { $detail }

## Видалення з бібліотеки

delete-button = Видалити
cancel-button = Скасувати
invitation-share = Ось доступ до моєї музичної бібліотеки. Відкрийте посилання й натисніть «Старт».
share-button = Поділитися
revoke-button = Відкликати
deletion-title = Видалити з бібліотеки?
deletion-tracks = Треків: { $count }
deletion-frees = Звільнить { $size }
deletion-shared = { $size } залишаться зайнятими: ті самі файли потрібні в іншій теці
deletion-unknown = Залишаться треки, файлів яких Ownify не знає: { $count }
deletion-others = Це запитував і інший користувач: видалиться в обох
deletion-final = Файли видаляються з диска разом із текстами. Скасувати це не можна.
deletion-done = Видалено треків: { $count } · звільнено { $size }
deletion-failed = Не вдалося видалити: { $titles }
deletion-mark = Видалено з бібліотеки
lyrics-replace-question = Цей текст виправлено вручну. Новий пошук замінить його, і виправлення зникнуть.
lyrics-replace-button = Замінити
lyrics-edited-left = Виправлені вручну й не змінені: { $count }
storage-title = Сховище
storage-free = Вільно { $free } з { $total }
disk-low-title = На диску мало місця

## Ліміти людини

limit-requests = Запитів на день
limit-active = Запитів одночасно
limit-tokens = Токенів перекладу на день
limit-budget = Бюджет моделі на день
limit-none = без ліміту

## What works and what is not set up; a check is named by the last word of its id

checks-title = Перевірка налаштувань
checks-all-good = Усе налаштовано
checks-problems = Проблеми: { $count }
# A service nobody switched on
checks-off = вимкнено
check-bot = Telegram-бот
check-database = База даних
check-translation = Переклад
check-lyrics = Пошук текстів
check-disk = Місце на диску
check-backups = Резервні копії
# Copies of the backups in the cloud or on another computer
check-offsite = Копії поза цим комп’ютером

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Мовна модель
usage-today = Сьогодні
usage-week = Цей тиждень
usage-month = Цей місяць
# How often the language model was asked
usage-calls = Звернення: { $count }
usage-tokens = Токени: { $count }
usage-everyone = Усі
usage-budget = Бюджет на сьогодні: { $spent } з { $budget }
usage-no-prices = Вартість з’явиться, коли на сервері задано LLM_PRICE_INPUT і LLM_PRICE_OUTPUT.
usage-by-person = За людьми цього місяця
usage-by-module = За модулями цього місяця
usage-by-model = За моделями цього місяця
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Приблизно { $tokens } токенів

## Long silence at the ends of tracks

silence-at-start = Тиша на початку: { $length }
silence-at-end = Тиша в кінці: { $length }
silence-trim-button = Обрізати
silence-leave-button = Залишити

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Пристрої
# Under the title
devices-hint = Де ви увійшли, крім Telegram
# Instead of the list
devices-none = Крім Telegram, ви ніде не увійшли.
# $date: "Jan 10, 2026"
device-last-used = Востаннє: { $date }
# Shows a code that is typed on the new device
device-add-button = Додати пристрій
# Ends the session on a device; also on the page of the browser itself
device-end-button = Вийти
# $name: "Firefox on Linux"
device-end-question = Вийти на цьому пристрої: { $name }?
# Under the code
device-code-hint = Відкрийте Ownify на новому пристрої та введіть там цей код. Він спрацює один раз, протягом 10 хвилин. Нікому його не передавайте: він відкриває ваш доступ.
# Signing in on a device
problem-code_invalid = Код неправильний, уже використаний або застарів. Отримайте новий.
problem-too_many_devices = Пристроїв уже стільки, скільки можливо. Спершу вийдіть на одному з них.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Увійти в браузері можна лише через HTTPS. Відкрийте Ownify за адресою, що починається з https://
problem-telegram_only = Це працює лише в Telegram
problem-device_not_found = На цьому пристрої вихід уже виконано
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Це надійшло не зі сторінки Ownify. Оновіть сторінку та спробуйте ще раз.
# $name: "Firefox on Linux"
device-ended = Вихід виконано: { $name }
