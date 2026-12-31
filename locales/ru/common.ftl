### Слова, общие для бота и Mini App. Простой текст, без разметки.

retry = Повторить
unknown = Неизвестно
artist-albums =
    { $count ->
        [one] { $count } альбом в библиотеке
        [few] { $count } альбома в библиотеке
        [many] { $count } альбомов в библиотеке
       *[other] { $count } альбома в библиотеке
    }
artist-similar = Похожие исполнители
album-count =
    { $count ->
        [one] { $count } альбом
        [few] { $count } альбома
        [many] { $count } альбомов
       *[other] { $count } альбома
    }
track-count =
    { $count ->
        [one] { $count } трек
        [few] { $count } трека
        [many] { $count } треков
       *[other] { $count } трека
    }
artist-count =
    { $count ->
        [one] { $count } исполнитель
        [few] { $count } исполнителя
        [many] { $count } исполнителей
       *[other] { $count } исполнителя
    }
stats-lyrics = Тексты: переведено { $translated }, синхронизировано { $synced }
stats-size = { $size } на диске
weekly-title = Альбом недели
notify-lyrics = Запросы из Mini App
notify-scans = Сканирование библиотеки

## Почему что-то отклонено или не удалось. Конец id — код backend.

problem-auth_invalid = Доступ не подтверждён. Откройте Mini App из Telegram заново; если не поможет, проверьте настройки сервера.
problem-user_not_allowed = У вас нет доступа к Ownify
problem-not_owner = Это принадлежит другому пользователю
problem-admin_only = Это может только администратор
problem-invitation_invalid = Это приглашение больше не действует. Попросите новое.
problem-nothing_shared = Эта ссылка никуда не ведёт: возможно, музыку удалили.
problem-user_not_found = У этого человека уже нет доступа
problem-not_removable = Этот человек указан в файле настроек сервера
problem-request_not_found = Такого запроса нет
problem-track_not_found = В этом запросе нет такого трека
problem-lyrics_not_found = Для этого трека нет сохранённого текста
problem-lyrics_changed = Текст песни за это время изменился
problem-lyrics_busy = Над текстом этой песни сейчас идёт работа
problem-invalid_line = Такой текст нельзя записать в строку песни
problem-lyrics_edited = Этот текст исправлен вручную
problem-lyrics_not_written = Не удалось записать файл с текстом
problem-invalid_range = От трека должно остаться не меньше 5 секунд, и что-то нужно отрезать
problem-track_changed = Трек за это время изменился. Посмотрите на него ещё раз.
problem-trim_failed = Не удалось обрезать трек. Файл остался прежним.
problem-invalid_term = Такую запись нельзя добавить в глоссарий
problem-glossary_full = У этого исполнителя уже предельное число терминов
problem-term_not_found = Такого термина уже нет
problem-library_item_not_found = Этого нет в библиотеке
problem-artist_not_found = Такого исполнителя нет
problem-invalid_request = В запросе что-то не так: проверьте его и попробуйте ещё раз
problem-invalid_setting = Это значение не подходит
problem-already_running =
    { $what ->
        [lyrics] Тексты уже обрабатываются: дождитесь окончания
        [audio] Анализ громкости уже идёт
        [request] Такой же запрос уже выполняется
        [scan] Сканирование библиотеки уже идёт, скоро придёт отчёт
       *[other] Это уже выполняется
    }
problem-wrong_state = Запрос ещё выполняется: дождитесь окончания
problem-not_retryable = Повторить можно только неудавшийся запрос
problem-album_busy = С этими файлами ещё работает запрос: дождитесь окончания
problem-cleanup_running = Очистка уже идёт
problem-not_registered = Ownify ещё не знает эти файлы. Просканируйте библиотеку и попробуйте снова
problem-no_tracks = У этого запроса нет треков в библиотеке
problem-up_to_date = Текст уже актуален
problem-translation_disabled = Перевод отключён на этом сервере
problem-weekly_album_disabled = На этом сервере альбом недели выключен
problem-rate_limited =
    { $seconds ->
        [one] Слишком много запросов: повторите через { $seconds } секунду
        [few] Слишком много запросов: повторите через { $seconds } секунды
       *[many] Слишком много запросов: повторите через { $seconds } секунд
    }
problem-daily_limit = Дневной лимит запросов исчерпан: { $limit }. Попробуйте завтра.
problem-active_limit = Одновременно могут выполняться запросы: { $limit }. Дождитесь, пока один закончится.
problem-translation_limit = Ваш лимит перевода на сегодня исчерпан. Попробуйте завтра.
problem-navidrome_unavailable = Музыкальная библиотека (Navidrome) не отвечает. Попробуйте позже.
problem-not_ready = Ownify ещё не готов к работе. Попробуйте через минуту.
problem-extension_unavailable = Модуль не отвечает. Попробуйте позже.
problem-extension_refused = Модуль сейчас не может этого сделать
problem-extension_timeout = Модуль работал слишком долго, ожидание прекращено. Попробуйте ещё раз.
problem-extension_failed = Модуль не справился с задачей. Подробности — в его журнале.
problem-extension_not_permitted = Модулю это не разрешено
problem-llm_unavailable = На этом сервере не настроена языковая модель
problem-llm_limit_reached = Дневной лимит языковой модели исчерпан. Попробуйте завтра.
problem-translation_paused = Бюджет модели на сегодня потрачен: до завтра ничего не переводится
problem-no_answer = Не отвечает
problem-database_not_writable = В базу данных не удаётся записать: проверьте диск и права на него
problem-navidrome_no_login = Не заданы логин и пароль: NAVIDROME_USER и NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome не принимает логин и пароль из настроек
problem-llm_no_key = Ключ не задан, поэтому ничего не переводится: LLM_API_KEY
problem-llm_key_rejected = Языковая модель не принимает ключ: проверьте LLM_API_KEY
problem-llm_no_answer = Языковая модель не отвечает
problem-budget_without_prices = Без цен бюджет не действует: задайте LLM_PRICE_INPUT и LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Ни один сервис текстов не отвечает
problem-disk_low = На диске заканчивается место
problem-backup_missing = За последние два дня нет ни одной копии
problem-backup_unreadable = Последнюю копию не удалось прочитать. Сделайте новую и проверьте диск.
problem-offsite_no_answer = Сервис, который отправляет копии, не отвечает
problem-offsite_failed = Последнюю копию не удалось отправить. Подробности — в журнале сервера.
problem-unexpected = Что-то пошло не так. Подробности — в журнале сервера.
problem-unknown = Не получилось: { $detail }

## Удаление из библиотеки

delete-button = Удалить
cancel-button = Отмена
invitation-share = Вот доступ к моей музыкальной библиотеке. Откройте ссылку и нажмите «Старт».
share-button = Поделиться
revoke-button = Отозвать
deletion-title = Удалить из библиотеки?
deletion-tracks = Треков: { $count }
deletion-frees = Освободит { $size }
deletion-shared = { $size } останутся занятыми: те же файлы нужны в другой папке
deletion-unknown = Останутся треки, файлы которых Ownify не знает: { $count }
deletion-others = Это запрашивал и другой пользователь: удалится у обоих
deletion-final = Файлы удаляются с диска вместе с текстами. Отменить это нельзя.
deletion-done = Удалено треков: { $count } · освобождено { $size }
deletion-failed = Не удалось удалить: { $titles }
deletion-mark = Удалено из библиотеки
lyrics-replace-question = Этот текст исправлен вручную. Новый поиск заменит его, и исправления пропадут.
lyrics-replace-button = Заменить
lyrics-edited-left = Исправлены вручную и не тронуты: { $count }
storage-title = Хранилище
storage-free = Свободно { $free } из { $total }
disk-low-title = На диске мало места

## Лимиты человека

limit-requests = Запросов в день
limit-active = Запросов одновременно
limit-tokens = Токенов перевода в день
limit-budget = Бюджет модели в день
limit-none = без лимита

## What works and what is not set up; a check is named by the last word of its id

checks-title = Проверка настроек
checks-all-good = Всё настроено
checks-problems = Проблемы: { $count }
# A service nobody switched on
checks-off = выключено
check-bot = Telegram-бот
check-database = База данных
check-translation = Перевод
check-lyrics = Поиск текстов
check-disk = Место на диске
check-backups = Резервные копии
# Copies of the backups in the cloud or on another computer
check-offsite = Копии вне этого компьютера

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Языковая модель
usage-today = Сегодня
usage-week = Эта неделя
usage-month = Этот месяц
# How often the language model was asked
usage-calls = Обращения: { $count }
usage-tokens = Токены: { $count }
usage-everyone = Все
usage-budget = Бюджет на сегодня: { $spent } из { $budget }
usage-no-prices = Стоимость появится, когда на сервере заданы LLM_PRICE_INPUT и LLM_PRICE_OUTPUT.
usage-by-person = По людям за месяц
usage-by-module = По модулям за месяц
usage-by-model = По моделям за месяц
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Примерно { $tokens } токенов

## Long silence at the ends of tracks

silence-at-start = Тишина в начале: { $length }
silence-at-end = Тишина в конце: { $length }
silence-trim-button = Обрезать
silence-leave-button = Оставить

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Устройства
# Under the title
devices-hint = Где вы вошли, кроме Telegram
# Instead of the list
devices-none = Кроме Telegram, вы нигде не вошли.
# $date: "Jan 10, 2026"
device-last-used = Последний раз: { $date }
# Shows a code that is typed on the new device
device-add-button = Добавить устройство
# Ends the session on a device; also on the page of the browser itself
device-end-button = Выйти
# $name: "Firefox on Linux"
device-end-question = Выйти на этом устройстве: { $name }?
# Under the code
device-code-hint = Откройте Ownify на новом устройстве и введите там этот код. Он сработает один раз, в течение 10 минут. Никому его не передавайте: он открывает ваш доступ.
# Signing in on a device
problem-code_invalid = Код неверный, уже использован или устарел. Запросите новый.
problem-too_many_devices = Устройств уже столько, сколько возможно. Сначала выйдите на одном из них.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Войти в браузере можно только по HTTPS. Откройте Ownify по адресу, который начинается с https://
problem-telegram_only = Это работает только в Telegram
problem-device_not_found = На этом устройстве выход уже выполнен
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Это пришло не со страницы Ownify. Обновите страницу и попробуйте ещё раз.
# $name: "Firefox on Linux"
device-ended = Выход выполнен: { $name }
