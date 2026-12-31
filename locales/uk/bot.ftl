### Повідомлення Telegram-бота. HTML Telegram: лише <b>, <i> та <code>;
### знаки "<", ">" та "&" поза розміткою пишуться &lt; &gt; &amp;

bot-description =
    🎵 Ownify дбає про вашу музичну бібліотеку: синхронізовані тексти пісень із перекладом, рівна гучність і зручна бібліотека в Mini App.

    Це приватний бот: він відповідає лише тим, кому власник надав доступ.
bot-short-description = Ваша музична бібліотека: синхронізовані тексти, переклад, рівна гучність.

start-text =
    🎵 <b>Вітаємо в Ownify!</b>

    Ownify дбає про вашу музичну бібліотеку: синхронізовані тексти пісень та їхній переклад, рівна гучність, зручна бібліотека в Mini App.

help-text =
    📖 <b>Команди:</b>
    /start — привітання
    /help — ця довідка
    /library — відкрити бібліотеку в Mini App
    /artist <code>ім’я</code> — про виконавця
    /status — стан останнього запиту
    /status <code>id</code> — стан конкретного запиту
    /history — ваші запити; <code>/history кіно</code> знайде потрібний
    /queue — що зараз виконується в усіх
    /retranslate <code>id</code> [force] [lang:xx] — заново обробити тексти запиту
    /lyrics <code>id</code> <code>трек</code> — показати текст треку
    /retrylyrics <code>id</code> <code>трек</code> — заново перекласти один трек
    /scan — додати нові папки бібліотеки
    /stats — бібліотека в цифрах
    /coverage — яка частина бібліотеки має тексти
    /cost — скільки коштує мовна модель
    /settings — параметри перекладу, мови й теми
    /devices — браузери та програми, де ви увійшли

    🎶 Щоб додати музику, покладіть її в папку бібліотеки й надішліть /scan (або дочекайтеся наступного сканування).

invitation-accepted = 👋 Тепер ви маєте доступ.
invitation-known = Ви вже маєте доступ: посилання ще підійде комусь іншому.
invitation-text =
    🔗 <b>Запрошення</b>

    { $link }

    До { $date } посилання підійде одній людині. Більше воно ніде не показується.
invitation-revoked = 🔗 Запрошення відкликано: посилання більше не працює.
help-invite = 🔗 /invite — посилання, яке дасть доступ ще одній людині (ви адміністратор)
help-doctor = 🩺 /doctor — що працює, а що не налаштовано

## Відповіді, спільні для всіх команд

unknown-message = 🤔 Не розумію цього повідомлення. Ось що я вмію: /help
backend-down = 🛠 Сервер недоступний. Спробуйте пізніше.
unexpected-error = 💥 Неочікувана помилка. Подробиці — в журналі сервера.
invalid-selection-alert = Неправильний вибір
something-wrong-alert = Щось пішло не так
button-expired-alert = Ця кнопка більше не працює
unknown-error = Невідома помилка
list-separator = { ", " }
and-more = …і ще { $count }

## Меню команд у Telegram

start-command = Привітання
help-command = Довідка про команди
library-command = Відкрити бібліотеку в Mini App
artist-command = &lt;ім’я&gt; — про виконавця
status-command = [id] — стан запиту (без id — останній)
history-command = Ваші останні запити
queue-command = Що зараз виконується в усіх
scan-command = Додати нові папки бібліотеки
stats-command = Статистика бібліотеки
coverage-command = Яка частина бібліотеки має тексти
cost-command = Скільки коштує мовна модель
doctor-command = Що працює, а що не налаштовано
retranslate-command = &lt;id&gt; [force] [lang:код] — обробити тексти заново
lyrics-command = &lt;id&gt; &lt;трек&gt; — показати текст треку
retrylyrics-command = &lt;id&gt; &lt;трек&gt; — обробити один трек заново
settings-command = Переклад, мова, тема

## Mini App

library-menu-button = 📚 Бібліотека
library-open = 📚 Ваша бібліотека з обкладинками. Натисніть кнопку нижче, щоб відкрити Mini App.
library-open-button = 📚 Відкрити бібліотеку
library-not-configured = 🛠 Mini App не налаштовано. Вкажіть MINI_APP_URL у файлі .env на сервері.

## Виконавець: /artist

artist-button = 🎤 Про виконавця
artist-looking-up = 🎤 Збираю відомості про виконавця…
artist-unknown = Про цього виконавця поки нічого не відомо.
artist-open-button = 📚 Відкрити в бібліотеці
remote-open-button = 📱 Відкрити
remote-more-button = 🧩 Ще
remote-started-alert = 🧩 Запущено. Результат надійде повідомленням.
remote-settings-text = Натисніть на значення, щоб змінити його.
artist-usage-name = ім’я

## Статистика бібліотеки: /stats

stats-title = 📚 Ваша бібліотека
stats-catalog-down = ⚠️ Navidrome не відповів: альбомів і жанрів поки не видно
weekly-hint = Може, час його послухати?
night-title = 🌙 <b>Поки було тихо</b>

clearcache-title = 🧹 Що сервер пам’ятає
clearcache-lyrics-hint = Тексти, знайдені в інтернеті. Без них наступний пошук знову звернеться до сервісів текстів.
clearcache-translations-hint = Готові переклади. Без них за ті самі пісні доведеться платити знову.
clearcache-lyrics-button = Очистити тексти
clearcache-translations-button = Очистити переклади
clearcache-done =
    🧹 { $count ->
        [one] Видалено { $count } запис
        [few] Видалено { $count } записи
        [many] Видалено { $count } записів
       *[other] Видалено { $count } запису
    }

## Сканування бібліотеки

scan-started = 🔎 Сканую бібліотеку… Повідомлю, що знайду.
scan-nothing-new = 📚 Сканування бібліотеки: нічого нового.
scan-added =
    { $count ->
        [one] 📚 Сканування бібліотеки: додано { $count } нову папку.
        [few] 📚 Сканування бібліотеки: додано { $count } нові папки.
        [many] 📚 Сканування бібліотеки: додано { $count } нових папок.
       *[other] 📚 Сканування бібліотеки: додано { $count } нової папки.
    }
scan-single-track = Окремий трек
scan-next = 🔎 Далі для кожної — тексти й гучність.
scan-settling =
    { $count ->
        [one] ⏳ { $count } папка ще копіюється — її додасть наступне сканування.
        [few] ⏳ { $count } папки ще копіюються — їх додасть наступне сканування.
        [many] ⏳ { $count } папок ще копіюються — їх додасть наступне сканування.
       *[other] ⏳ { $count } папки ще копіюється — їх додасть наступне сканування.
    }
scan-finished =
    { $count ->
        [one] ✅ Сканування бібліотеки завершено: { $count } папка готова — тексти й гучність оброблено.
        [few] ✅ Сканування бібліотеки завершено: { $count } папки готові — тексти й гучність оброблено.
        [many] ✅ Сканування бібліотеки завершено: { $count } папок готові — тексти й гучність оброблено.
       *[other] ✅ Сканування бібліотеки завершено: { $count } папки готово — тексти й гучність оброблено.
    }
scan-failed = ⚠️ Із них не вдалося: { $count } — дивіться /history.
inbox-title = 📥 Імпорт завершено
inbox-nothing-new = 📥 Імпорт завершено: нічого нового
inbox-tracks = Нових треків: { $count }
inbox-present = Уже були в бібліотеці: { $count }
inbox-left = ⚠️ Пропущено: { $count }. Причини — у Mini App.
inbox-stopped-cancelled = ⏹ Імпорт зупинено.
inbox-stopped-disk-full = ⚠️ Імпорт перервано: диск майже заповнений.
inbox-stopped-failed = ⚠️ Імпорт перервано через помилку.

## Запити: /status і /history

status-queued = У черзі
status-queued-emoji = ⏳
status-importing = Імпортується
status-importing-emoji = 📚
status-imported = Імпортовано, обробляються тексти
status-imported-emoji = 📥
status-processing_lyrics = Обробляються тексти
status-processing_lyrics-emoji = 📝
status-completed = Готово
status-completed-emoji = ✅
status-completed_partial = Готово (частково)
status-completed_partial-emoji = ✅
status-failed = Не вдалося
status-failed-emoji = ❌
status-cancelled = Скасовано
status-cancelled-emoji = 🚫
request-status = ℹ️ Стан: { $status }
request-status-usage = Як користуватися: <code>/status</code> — ваш останній запит або <code>/status &lt;id запиту&gt;</code> — id із 32 символів з картки запиту.
no-requests = 📭 У вас ще немає запитів.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Нічого не знайдено.
history-page = Сторінка { $page } з { $pages }
queue-title = ⏳ <b>Зараз виконується в усіх</b>
queue-empty = ✅ Зараз нічого не виконується.
queue-percent = { $percent }%
queue-own = 👤 ви
queue-more = … і ще { $count }

## Shared links

shared-gone = Зараз цього немає в бібліотеці.
shared-request-button = ➕ Надіслати запит
shared-requested = ⏳ Запит прийнято.
retry-button = 🔁 Повторити
retry-started = 🔁 Пробую ще раз…
status-delete-button = 🗑 Видалити з бібліотеки
deletion-ask-again = Це запитання застаріло: перевірте ще раз
request-failed = ❌ Запит не вдався на етапі <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Формат із втратами: { $format }
lossy-format-unknown = ⚠️ Формат із втратами

## Текст одного треку: що з ним сталося

lyrics-status-pending = очікує
lyrics-status-not_found = текст не знайдено
lyrics-status-translated = перекладено
lyrics-status-translated_low_quality = перекладено (частково)
lyrics-status-failed = не вдалося
lyrics-status-instrumental = інструментальний
lyrics-status-untranslated = не перекладено

## Обробка текстів

lyrics-started =
    { $count ->
        [one] 🔎 Шукаю та перекладаю тексти: <b>{ $artist } — { $title }</b> <i>({ $count } трек)</i>
        [few] 🔎 Шукаю та перекладаю тексти: <b>{ $artist } — { $title }</b> <i>({ $count } треки)</i>
        [many] 🔎 Шукаю та перекладаю тексти: <b>{ $artist } — { $title }</b> <i>({ $count } треків)</i>
       *[other] 🔎 Шукаю та перекладаю тексти: <b>{ $artist } — { $title }</b> <i>({ $count } треку)</i>
    }
retranslation-complete = 🔄 Повторний переклад завершено.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: збережено { $count } трек ({ $details })
        [few] ✅ <b>{ $artist } — { $title }</b>: збережено { $count } треки ({ $details })
        [many] ✅ <b>{ $artist } — { $title }</b>: збережено { $count } треків ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: збережено { $count } треку ({ $details })
    }
lyrics-kind-synced = синхронізований текст
lyrics-kind-plain = текст без синхронізації
lyrics-kind-mixed = із синхронізацією: { $synced }, без неї: { $plain }
lyrics-count-instrumental = інструментальних: { $count }
lyrics-count-translated = перекладено: { $count }
lyrics-all-translated = перекладено
lyrics-problems = ⚠️ Без тексту: { $not_found }, не вдалося: { $failed }
lyrics-problems-partial = ⚠️ Без тексту: { $not_found }, не вдалося: { $failed }, перекладено частково: { $partial }
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ В альбомі бракує { $count } треку
        [few] ⚠️ В альбомі бракує { $count } треків
        [many] ⚠️ В альбомі бракує { $count } треків
       *[other] ⚠️ В альбомі бракує { $count } треку
    }
lyrics-untranslated = 🌐 Без перекладу: { $count } — збережено оригінальний текст
translate-tracks-button =
    { $count ->
        [one] 🌐 Перекласти ({ $count } трек)
        [few] 🌐 Перекласти ({ $count } треки)
        [many] 🌐 Перекласти ({ $count } треків)
       *[other] 🌐 Перекласти ({ $count } треку)
    }
lyrics-track-retried =
    🔄 Трек { $number }, повторний переклад: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Як користуватися: { $usage }

    Приклад: { $example }
command-usage-examples =
    Як користуватися: { $usage }

    Приклади:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Стан: { $status } · Мова: { $language }
lyrics-unknown = невідомо
lyrics-truncated = ⋯ текст скорочено
lyrics-retry-started = 🔄 Заново перекладаю трек { $number } із <code>{ $id }</code>. Повідомлю, коли буде готово.
retranslate-started =
    { $count ->
        [one] 🔄 Повторний переклад <code>{ $id }</code> розпочато: у черзі { $count } трек (уже актуальних: { $skipped }). Повідомлю, коли буде готово.
        [few] 🔄 Повторний переклад <code>{ $id }</code> розпочато: у черзі { $count } треки (уже актуальних: { $skipped }). Повідомлю, коли буде готово.
        [many] 🔄 Повторний переклад <code>{ $id }</code> розпочато: у черзі { $count } треків (уже актуальних: { $skipped }). Повідомлю, коли буде готово.
       *[other] 🔄 Повторний переклад <code>{ $id }</code> розпочато: у черзі { $count } треку (уже актуальних: { $skipped }). Повідомлю, коли буде готово.
    }
choose-language = 🌐 Виберіть мову перекладу:
retranslate-all-button = ⚡ Перекласти все заново

## /settings

settings-title = ⚙️ <b>Параметри</b>
settings-default-mark = <i>типово</i>
settings-translation =
    { $value ->
        [manual] 🌐 Переклад: вручну (кнопка «🌐 Перекласти»)
        [off] 🌐 Переклад: вимкнено
       *[auto] 🌐 Переклад: автоматично
    }
settings-translation-locked = 🌐 Переклад: вимкнено — { $reason }
settings-language = 🗣 Мова: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Тексти: оригінал + переклад
       *[translated] 📝 Тексти: лише переклад
    }
settings-romanize =
    { $value ->
        [on] 🈁 CJK латиницею: увімкнено
       *[off] 🈁 CJK латиницею: вимкнено
    }
settings-quiet = 🌙 Тихі години: { $hours }
settings-quiet-off = вимкнено
settings-interface = 🌍 Інтерфейс: { $language }
settings-interface-follows = <i>як у Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Тема Mini App: світла
        [dark] 🎨 Тема Mini App: темна
       *[system] 🎨 Тема Mini App: як на пристрої
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Перекладати вручну
       *[auto] 🌐 Перекладати автоматично
    }
settings-language-button = 🗣 Мова
settings-mode-button = 📝 Тексти
settings-messages-button = 🔔 Повідомлення
settings-romanize-button =
    { $target ->
        [on] 🈁 Латиниця: увімкнути
       *[off] 🈁 Латиниця: вимкнути
    }
settings-interface-button = 🌍 Інтерфейс
settings-interface-telegram-button = Як у Telegram
settings-default-button = ↩️ Типово
settings-back-button = ‹ Назад
settings-saved-alert = ✅ Збережено
settings-language-menu =
    🗣 <b>Мова перекладу</b>
    Виберіть нижче або надішліть <code>/settings language xx</code> з будь-яким дволітерним кодом.
settings-language-usage = Як користуватися: <code>/settings language xx</code> — дволітерний код мови, наприклад <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Тексти</b>
    Лише переклад чи рядок оригіналу разом із перекладом?
settings-mode-translated-button = Лише переклад
settings-mode-bilingual-button = Оригінал + переклад
settings-messages-menu =
    🔔 <b>Повідомлення</b>
    Натисніть вид повідомлень, щоб увімкнути або вимкнути його. Запитання й помилки надходять завжди.

    🌙 У тихі години надходять лише запитання, і без звуку. Решта збереться в одне повідомлення вранці. Час — серверний.
settings-interface-menu =
    🌍 <b>Інтерфейс</b>
    Мова бота і Mini App, а також тема Mini App.
settings-interface-machine = * машинний переклад: деякі фрази можуть звучати дивно
settings-theme-system-button = 📱 Як на пристрої
settings-theme-light-button = ☀️ Світла
settings-theme-dark-button = 🌙 Темна
server-button = 🛠 Сервер
server-title =
    🛠 <b>Сервер</b>
    Ці налаштування діють для всіх.
server-translation =
    { $value ->
        [on] 🌐 Переклад: увімкнено
       *[off] 🌐 Переклад: вимкнено
    }
server-translation-button =
    { $target ->
        [on] 🌐 Увімкнути переклад
       *[off] 🌐 Вимкнути переклад
    }
server-defaults-title = Поки людина не вибрала сама:
server-language-as-interface = як в інтерфейсі
server-language-menu =
    🗣 <b>Мова перекладу</b>
    Для тих, хто не вибрав свою.
server-interface-menu =
    🌍 <b>Інтерфейс</b>
    Для тих, чий Telegram мовою, якої в Ownify немає.
server-limits-button = 🚦 Ліміти
server-limits-menu =
    🚦 <b>Ліміти</b>
    Для всіх, крім адміністраторів.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = На весь сервер:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Тексти бібліотеки</b>
coverage-synced = Синхронізовані
# Lyrics without a time for the lines
coverage-plain = Без синхронізації
coverage-instrumental = Інструментальні
coverage-missing = Без тексту
coverage-translated = З перекладом
# Above the names of the lyrics services
coverage-providers = Звідки вони
coverage-empty = Поки немає треків, які можна порахувати.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Витрачено { $percent }% бюджету мовної моделі на сьогодні</b>: { $spent } з { $budget }
budget-spent = 💸 <b>Бюджет мовної моделі на сьогодні витрачено</b>: { $spent } з { $budget }. До завтра нові тексти залишаються в оригіналі.
service-degraded = 🔴 <b>{ $name }</b>: не працює
service-recovered = 🟢 <b>{ $name }</b>: знову працює
service-was-down = Не працювало: { $minutes } хв

## Long silence was found

silence-title = Довга тиша
silence-question = Обрізати? Музика не зміниться, але відрізане не повернути.
silence-working = Обрізаємо…
silence-trimmed = Готово: тиші менше на { $length }
silence-failed = Не вдалося обрізати: { $titles }
silence-left = Тиша залишається. Більше про це не питатимемо.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Де ви увійшли, крім Telegram
# Answer in a group
devices-private = 🔐 Пристрої показую лише в особистому чаті.
# Above the code
device-code-title = Код для нового пристрою
# Of the server, or of the new device: "192.0.2.1"
device-address = Адреса: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Код, який був тут, більше не діє. Новий: /devices
device-signed-in = Вхід на новому пристрої
# Signs the new device out
device-not-me-button = Це був не я
# To an administrator. $count is at least 100
device-codes-guessed = Хтось підбирає коди входу: { $count } неправильних за кілька хвилин. Вгадати код так не можна, але якщо це триватиме, подивіться, хто звертається до сервера.
