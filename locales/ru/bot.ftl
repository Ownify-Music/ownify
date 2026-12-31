### Сообщения Telegram-бота. HTML Telegram: только <b>, <i> и <code>;
### знаки "<", ">" и "&" вне разметки пишутся &lt; &gt; &amp;

bot-description =
    🎵 Ownify заботится о вашей музыкальной библиотеке: синхронизированные тексты песен с переводом, ровная громкость и удобная библиотека в Mini App.

    Это личный бот: он отвечает только тем, кому владелец дал доступ.
bot-short-description = Ваша музыкальная библиотека: синхронизированные тексты, перевод, ровная громкость.

start-text =
    🎵 <b>Добро пожаловать в Ownify!</b>

    Ownify заботится о вашей музыкальной библиотеке: синхронизированные тексты песен и их перевод, ровная громкость, удобная библиотека в Mini App.

help-text =
    📖 <b>Команды:</b>
    /start — приветствие
    /help — эта справка
    /library — открыть библиотеку в Mini App
    /artist <code>имя</code> — об исполнителе
    /status — состояние последнего запроса
    /status <code>id</code> — состояние конкретного запроса
    /history — ваши запросы; <code>/history кино</code> найдёт нужный
    /queue — что сейчас выполняется у всех
    /retranslate <code>id</code> [force] [lang:xx] — заново обработать тексты запроса
    /lyrics <code>id</code> <code>трек</code> — показать текст трека
    /retrylyrics <code>id</code> <code>трек</code> — заново перевести один трек
    /scan — добавить новые папки библиотеки
    /stats — библиотека в цифрах
    /coverage — у какой части библиотеки есть тексты
    /cost — сколько стоит языковая модель
    /settings — настройки перевода, языка и темы
    /devices — браузеры и программы, где вы вошли

    🎶 Чтобы добавить музыку, положите её в папку библиотеки и отправьте /scan (или дождитесь следующего сканирования).

invitation-accepted = 👋 Теперь у вас есть доступ.
invitation-known = У вас уже есть доступ: ссылка ещё подойдёт кому-то другому.
invitation-text =
    🔗 <b>Приглашение</b>

    { $link }

    До { $date } ссылка подойдёт одному человеку. Больше она нигде не показывается.
invitation-revoked = 🔗 Приглашение отозвано: ссылка больше не работает.
help-invite = 🔗 /invite — ссылка, которая даст доступ ещё одному человеку (вы администратор)
help-doctor = 🩺 /doctor — что работает и что не настроено

## Ответы, общие для всех команд

unknown-message = 🤔 Не понимаю это сообщение. Вот что я умею: /help
backend-down = 🛠 Сервер недоступен. Попробуйте позже.
unexpected-error = 💥 Непредвиденная ошибка. Подробности — в журнале сервера.
invalid-selection-alert = Неверный выбор
something-wrong-alert = Что-то пошло не так
button-expired-alert = Эта кнопка больше не работает
unknown-error = Неизвестная ошибка
list-separator = { ", " }
and-more = …и ещё { $count }

## Меню команд в Telegram

start-command = Приветствие
help-command = Справка по командам
library-command = Открыть библиотеку в Mini App
artist-command = &lt;имя&gt; — об исполнителе
status-command = [id] — состояние запроса (без id — последнего)
history-command = Недавние запросы
queue-command = Что сейчас выполняется у всех
scan-command = Добавить новые папки библиотеки
stats-command = Статистика библиотеки
coverage-command = У какой части библиотеки есть тексты
cost-command = Сколько стоит языковая модель
doctor-command = Что работает и что не настроено
retranslate-command = &lt;id&gt; [force] [lang:код] — заново обработать тексты
lyrics-command = &lt;id&gt; &lt;трек&gt; — показать текст трека
retrylyrics-command = &lt;id&gt; &lt;трек&gt; — заново перевести один трек
settings-command = Перевод, язык, тема

## Mini App

library-menu-button = 📚 Библиотека
library-open = 📚 Ваша библиотека — в Mini App. Нажмите кнопку ниже, чтобы открыть.
library-open-button = 📚 Открыть библиотеку
library-not-configured = 🛠 Mini App не настроена. Укажите MINI_APP_URL в .env на сервере.

## Исполнитель: /artist

artist-button = 🎤 Об исполнителе
artist-looking-up = 🎤 Собираю сведения об исполнителе…
artist-unknown = Об этом исполнителе пока ничего не известно.
artist-open-button = 📚 Открыть в библиотеке
remote-open-button = 📱 Открыть
remote-more-button = 🧩 Ещё
remote-started-alert = 🧩 Запущено. Результат придёт сообщением.
remote-settings-text = Нажмите на значение, чтобы изменить его.
artist-usage-name = имя

## Статистика библиотеки: /stats

stats-title = 📚 Ваша библиотека
stats-catalog-down = ⚠️ Navidrome не ответил: альбомов и жанров пока не видно
weekly-hint = Может, пора его послушать?
night-title = 🌙 <b>Пока было тихо</b>

clearcache-title = 🧹 Что сервер помнит
clearcache-lyrics-hint = Тексты, найденные в интернете. Без них следующий поиск снова обратится к сервисам текстов.
clearcache-translations-hint = Готовые переводы. Без них за те же песни придётся платить снова.
clearcache-lyrics-button = Очистить тексты
clearcache-translations-button = Очистить переводы
clearcache-done =
    🧹 { $count ->
        [one] Удалена { $count } запись
        [few] Удалено { $count } записи
        [many] Удалено { $count } записей
       *[other] Удалено { $count } записи
    }

## Сканирование библиотеки

scan-started = 🔎 Сканирую библиотеку… Сообщу, что найду.
scan-nothing-new = 📚 Сканирование библиотеки: ничего нового.
scan-added =
    { $count ->
        [one] 📚 Сканирование библиотеки: добавлена { $count } новая папка.
        [few] 📚 Сканирование библиотеки: добавлены { $count } новые папки.
       *[many] 📚 Сканирование библиотеки: добавлено { $count } новых папок.
    }
scan-single-track = Отдельный трек
scan-next = 🔎 Дальше для каждой — тексты и громкость.
scan-settling =
    { $count ->
        [one] ⏳ { $count } папка ещё копируется — её добавит следующее сканирование.
        [few] ⏳ { $count } папки ещё копируются — их добавит следующее сканирование.
       *[many] ⏳ { $count } папок ещё копируются — их добавит следующее сканирование.
    }
scan-finished =
    { $count ->
        [one] ✅ Сканирование библиотеки завершено: готова { $count } папка — с текстами и громкостью.
        [few] ✅ Сканирование библиотеки завершено: готовы { $count } папки — с текстами и громкостью.
       *[many] ✅ Сканирование библиотеки завершено: готово { $count } папок — с текстами и громкостью.
    }
scan-failed = ⚠️ Из них с ошибкой: { $count } — смотрите /history.
inbox-title = 📥 Импорт завершён
inbox-nothing-new = 📥 Импорт завершён: ничего нового
inbox-tracks = Новых треков: { $count }
inbox-present = Уже были в библиотеке: { $count }
inbox-left = ⚠️ Пропущено: { $count }. Причины — в Mini App.
inbox-stopped-cancelled = ⏹ Импорт остановлен.
inbox-stopped-disk-full = ⚠️ Импорт прерван: диск почти заполнен.
inbox-stopped-failed = ⚠️ Импорт прерван из-за ошибки.

## Запросы: /status и /history

status-queued = В очереди
status-queued-emoji = ⏳
status-importing = Добавляется в библиотеку
status-importing-emoji = 📚
status-imported = В библиотеке, обрабатываются тексты
status-imported-emoji = 📥
status-processing_lyrics = Обрабатываются тексты
status-processing_lyrics-emoji = 📝
status-completed = Готово
status-completed-emoji = ✅
status-completed_partial = Готово (частично)
status-completed_partial-emoji = ✅
status-failed = Ошибка
status-failed-emoji = ❌
status-cancelled = Отменено
status-cancelled-emoji = 🚫
request-status = ℹ️ Состояние: { $status }
request-status-usage = Как пользоваться: <code>/status</code> — последний запрос, <code>/status &lt;id запроса&gt;</code> — запрос с этим id (32 символа, указан в карточке запроса).
no-requests = 📭 У вас пока нет запросов.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Ничего не найдено.
history-page = Страница { $page } из { $pages }
queue-title = ⏳ <b>Сейчас выполняется у всех</b>
queue-empty = ✅ Сейчас ничего не выполняется.
queue-percent = { $percent }%
queue-own = 👤 вы
queue-more = … и ещё { $count }

## Shared links

shared-gone = Сейчас этого нет в библиотеке.
shared-request-button = ➕ Запросить
shared-requested = ⏳ Запрос принят.
retry-button = 🔁 Повторить
retry-started = 🔁 Пробую ещё раз…
status-delete-button = 🗑 Удалить из библиотеки
deletion-ask-again = Этот вопрос устарел: проверьте ещё раз
request-failed = ❌ Запрос не выполнен на этапе <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Формат с потерями: { $format }
lossy-format-unknown = ⚠️ Формат с потерями

## Тексты одного трека: что с ними стало

lyrics-status-pending = ожидает
lyrics-status-not_found = текст не найден
lyrics-status-translated = переведён
lyrics-status-translated_low_quality = переведён частично
lyrics-status-failed = ошибка
lyrics-status-instrumental = инструментал
lyrics-status-untranslated = без перевода

## Обработка текстов

lyrics-started =
    { $count ->
        [one] 🔎 Ищу и перевожу тексты: <b>{ $artist } — { $title }</b> <i>({ $count } трек)</i>
        [few] 🔎 Ищу и перевожу тексты: <b>{ $artist } — { $title }</b> <i>({ $count } трека)</i>
       *[many] 🔎 Ищу и перевожу тексты: <b>{ $artist } — { $title }</b> <i>({ $count } треков)</i>
    }
retranslation-complete = 🔄 Повторный перевод завершён.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: сохранён { $count } трек ({ $details })
        [few] ✅ <b>{ $artist } — { $title }</b>: сохранены { $count } трека ({ $details })
       *[many] ✅ <b>{ $artist } — { $title }</b>: сохранено { $count } треков ({ $details })
    }
lyrics-kind-synced = синхронизированный текст
lyrics-kind-plain = текст без синхронизации
lyrics-kind-mixed = с синхронизацией: { $synced }, без неё: { $plain }
lyrics-count-instrumental = инструментальных: { $count }
lyrics-count-translated = переведено: { $count }
lyrics-all-translated = с переводом
lyrics-problems = ⚠️ Без текста: { $not_found }, с ошибкой: { $failed }
lyrics-problems-partial = ⚠️ Без текста: { $not_found }, с ошибкой: { $failed }, переведено частично: { $partial }
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ В альбоме не хватает { $count } трека
        [few] ⚠️ В альбоме не хватает { $count } треков
       *[many] ⚠️ В альбоме не хватает { $count } треков
    }
lyrics-untranslated = 🌐 Без перевода: { $count } — сохранён оригинальный текст
translate-tracks-button =
    { $count ->
        [one] 🌐 Перевести { $count } трек
        [few] 🌐 Перевести { $count } трека
       *[many] 🌐 Перевести { $count } треков
    }
lyrics-track-retried =
    🔄 Трек { $number } обработан заново: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Как пользоваться: { $usage }

    Пример: { $example }
command-usage-examples =
    Как пользоваться: { $usage }

    Примеры:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Состояние: { $status } · Язык: { $language }
lyrics-unknown = неизвестно
lyrics-truncated = ⋯ текст обрезан
lyrics-retry-started = 🔄 Заново перевожу трек { $number } запроса <code>{ $id }</code>. Сообщу, когда будет готово.
retranslate-started =
    { $count ->
        [one] 🔄 Повторный перевод <code>{ $id }</code> начат: { $count } трек в очереди (уже актуальны: { $skipped }). Сообщу, когда будет готово.
        [few] 🔄 Повторный перевод <code>{ $id }</code> начат: { $count } трека в очереди (уже актуальны: { $skipped }). Сообщу, когда будет готово.
       *[many] 🔄 Повторный перевод <code>{ $id }</code> начат: { $count } треков в очереди (уже актуальны: { $skipped }). Сообщу, когда будет готово.
    }
choose-language = 🌐 Выберите язык перевода:
retranslate-all-button = ⚡ Перевести всё заново

## /settings

settings-title = ⚙️ <b>Настройки</b>
settings-default-mark = <i>по умолчанию</i>
settings-translation =
    { $value ->
        [manual] 🌐 Перевод: вручную (кнопка «🌐 Перевести»)
        [off] 🌐 Перевод: выключен
       *[auto] 🌐 Перевод: автоматически
    }
settings-translation-locked = 🌐 Перевод: выключен — { $reason }
settings-language = 🗣 Язык: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Тексты: оригинал + перевод
       *[translated] 📝 Тексты: только перевод
    }
settings-romanize =
    { $value ->
        [on] 🈁 Романизация CJK: включена
       *[off] 🈁 Романизация CJK: выключена
    }
settings-quiet = 🌙 Тихие часы: { $hours }
settings-quiet-off = выключены
settings-interface = 🌍 Интерфейс: { $language }
settings-interface-follows = <i>как в Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Тема Mini App: светлая
        [dark] 🎨 Тема Mini App: тёмная
       *[system] 🎨 Тема Mini App: как на устройстве
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Переводить вручную
       *[auto] 🌐 Переводить автоматически
    }
settings-language-button = 🗣 Язык
settings-mode-button = 📝 Тексты
settings-messages-button = 🔔 Сообщения
settings-romanize-button =
    { $target ->
        [on] 🈁 Романизация: вкл.
       *[off] 🈁 Романизация: выкл.
    }
settings-interface-button = 🌍 Интерфейс
settings-interface-telegram-button = Как в Telegram
settings-default-button = ↩️ По умолчанию
settings-back-button = ‹ Назад
settings-saved-alert = ✅ Сохранено
settings-language-menu =
    🗣 <b>Язык перевода</b>
    Выберите ниже или отправьте <code>/settings language xx</code> с любым двухбуквенным кодом.
settings-language-usage = Как пользоваться: <code>/settings language xx</code> — двухбуквенный код языка, например <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Тексты</b>
    Только перевод или строка оригинала вместе с переводом?
settings-mode-translated-button = Только перевод
settings-mode-bilingual-button = Оригинал + перевод
settings-messages-menu =
    🔔 <b>Сообщения</b>
    Нажмите на вид сообщений, чтобы включить или выключить его. Вопросы и ошибки приходят всегда.

    🌙 В тихие часы приходят только вопросы, и без звука. Остальное соберётся в одно сообщение утром. Время — серверное.
settings-interface-menu =
    🌍 <b>Интерфейс</b>
    Язык бота и Mini App, а ещё тема Mini App.
settings-interface-machine = * машинный перевод: некоторые фразы могут звучать странно
settings-theme-system-button = 📱 Как на устройстве
settings-theme-light-button = ☀️ Светлая
settings-theme-dark-button = 🌙 Тёмная
server-button = 🛠 Сервер
server-title =
    🛠 <b>Сервер</b>
    Эти настройки действуют для всех.
server-translation =
    { $value ->
        [on] 🌐 Перевод: включён
       *[off] 🌐 Перевод: выключен
    }
server-translation-button =
    { $target ->
        [on] 🌐 Включить перевод
       *[off] 🌐 Выключить перевод
    }
server-defaults-title = Пока человек не выбрал сам:
server-language-as-interface = как у интерфейса
server-language-menu =
    🗣 <b>Язык перевода</b>
    Для тех, кто не выбрал свой.
server-interface-menu =
    🌍 <b>Интерфейс</b>
    Для тех, чей Telegram на языке, которого в Ownify нет.
server-limits-button = 🚦 Лимиты
server-limits-menu =
    🚦 <b>Лимиты</b>
    Для всех, кроме администраторов.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = На весь сервер:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Тексты библиотеки</b>
coverage-synced = Синхронизированные
# Lyrics without a time for the lines
coverage-plain = Без синхронизации
coverage-instrumental = Инструментальные
coverage-missing = Без текста
coverage-translated = С переводом
# Above the names of the lyrics services
coverage-providers = Откуда они
coverage-empty = Пока нет треков, которые можно посчитать.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Потрачено { $percent }% бюджета языковой модели на сегодня</b>: { $spent } из { $budget }
budget-spent = 💸 <b>Бюджет языковой модели на сегодня потрачен</b>: { $spent } из { $budget }. До завтра новые тексты остаются в оригинале.
service-degraded = 🔴 <b>{ $name }</b>: не работает
service-recovered = 🟢 <b>{ $name }</b>: снова работает
service-was-down = Не работало: { $minutes } мин

## Long silence was found

silence-title = Долгая тишина
silence-question = Обрезать? Музыка не изменится, но отрезанное не вернуть.
silence-working = Обрезаем…
silence-trimmed = Готово: тишины меньше на { $length }
silence-failed = Не удалось обрезать: { $titles }
silence-left = Тишина остаётся. Больше об этом не спросим.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Где вы вошли, кроме Telegram
# Answer in a group
devices-private = 🔐 Устройства показываю только в личном чате.
# Above the code
device-code-title = Код для нового устройства
# Of the server, or of the new device: "192.0.2.1"
device-address = Адрес: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Код, который был здесь, больше не действует. Новый: /devices
device-signed-in = Вход на новом устройстве
# Signs the new device out
device-not-me-button = Это не я
# To an administrator. $count is at least 100
device-codes-guessed = Кто-то подбирает коды входа: { $count } неверных за несколько минут. Угадать код так нельзя, но если это продолжится, посмотрите, кто обращается к серверу.
