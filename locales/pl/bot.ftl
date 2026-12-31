### Wiadomości bota Telegram. HTML Telegrama: tylko <b>, <i> i <code>;
### znaki "<", ">" i "&" poza znacznikami zapisuje się jako &lt; &gt; &amp;

bot-description =
    🎵 Ownify dba o Twoją bibliotekę muzyczną: zsynchronizowane teksty piosenek z tłumaczeniem, wyrównana głośność i wygodna biblioteka w Mini App.

    To prywatny bot: odpowiada tylko osobom, którym właściciel dał dostęp.
bot-short-description = Twoja biblioteka muzyczna: zsynchronizowane teksty, tłumaczenie, wyrównana głośność.

start-text =
    🎵 <b>Witaj w Ownify!</b>

    Ownify dba o Twoją bibliotekę muzyczną: zsynchronizowane teksty piosenek i ich tłumaczenie, wyrównana głośność, wygodna biblioteka w Mini App.

help-text =
    📖 <b>Polecenia:</b>
    /start — powitanie
    /help — ta pomoc
    /library — otwórz bibliotekę w Mini App
    /artist <code>nazwa</code> — o wykonawcy
    /status — stan ostatniego zlecenia
    /status <code>id</code> — stan konkretnego zlecenia
    /history — Twoje zlecenia; <code>/history kino</code> znajdzie właściwe
    /queue — co jest w toku u wszystkich
    /retranslate <code>id</code> [force] [lang:xx] — przetwórz teksty zlecenia od nowa
    /lyrics <code>id</code> <code>utwór</code> — pokaż tekst utworu
    /retrylyrics <code>id</code> <code>utwór</code> — przetłumacz jeden utwór od nowa
    /scan — dodaj nowe foldery biblioteki
    /stats — biblioteka w liczbach
    /coverage — jaka część biblioteki ma teksty
    /cost — ile kosztuje model językowy
    /settings — ustawienia tłumaczenia, języka i motywu
    /devices — przeglądarki i programy, w których jesteś zalogowany

    🎶 Aby dodać muzykę, umieść ją w folderze biblioteki i wyślij /scan (albo poczekaj na następne skanowanie).

invitation-accepted = 👋 Masz już dostęp.
invitation-known = Masz już dostęp: link nadal zadziała dla kogoś innego.
invitation-text =
    🔗 <b>Zaproszenie</b>

    { $link }

    Z tego linku może skorzystać jedna osoba do { $date }. Nie pokaże się ponownie.
invitation-revoked = 🔗 Zaproszenie wycofane: link już nie działa.
help-invite = 🔗 /invite — link, który daje dostęp jeszcze jednej osobie (jesteś administratorem)
help-doctor = 🩺 /doctor — co działa, a co nie jest skonfigurowane

## Odpowiedzi wspólne dla wszystkich poleceń

unknown-message = 🤔 Nie rozumiem tej wiadomości. Oto, co potrafię: /help
backend-down = 🛠 Serwer jest niedostępny. Spróbuj później.
unexpected-error = 💥 Nieoczekiwany błąd. Szczegóły są w dzienniku serwera.
invalid-selection-alert = Nieprawidłowy wybór
something-wrong-alert = Coś poszło nie tak
button-expired-alert = Ten przycisk już nie działa
unknown-error = Nieznany błąd
list-separator = { ", " }
and-more = …i jeszcze { $count }

## Menu poleceń w Telegramie

start-command = Powitanie
help-command = Pomoc i składnia poleceń
library-command = Otwórz bibliotekę w Mini App
artist-command = &lt;nazwa&gt; — o wykonawcy
status-command = [id] — stan zlecenia (bez id: ostatnie)
history-command = Twoje ostatnie zlecenia
queue-command = Co jest w toku u wszystkich
scan-command = Dodaj nowe foldery biblioteki
stats-command = Statystyki biblioteki
coverage-command = Jaka część biblioteki ma teksty
cost-command = Ile kosztuje model językowy
doctor-command = Co działa, a co nie jest skonfigurowane
retranslate-command = &lt;id&gt; [force] [lang:kod] — przetwórz teksty od nowa
lyrics-command = &lt;id&gt; &lt;utwór&gt; — pokaż tekst utworu
retrylyrics-command = &lt;id&gt; &lt;utwór&gt; — przetwórz jeden utwór od nowa
settings-command = Tłumaczenie, język, motyw

## Mini App

library-menu-button = 📚 Biblioteka
library-open = 📚 Twoja biblioteka z okładkami. Stuknij poniżej, aby otworzyć Mini App.
library-open-button = 📚 Otwórz bibliotekę
library-not-configured = 🛠 Mini App nie jest skonfigurowana. Ustaw MINI_APP_URL w pliku .env na serwerze.

## Wykonawca: /artist

artist-button = 🎤 O wykonawcy
artist-looking-up = 🎤 Szukam informacji o wykonawcy…
artist-unknown = O tym wykonawcy nic jeszcze nie wiadomo.
artist-open-button = 📚 Otwórz w bibliotece
remote-open-button = 📱 Otwórz
remote-more-button = 🧩 Więcej
remote-started-alert = 🧩 Rozpoczęto. Wynik przyjdzie w wiadomości.
remote-settings-text = Dotknij wartości, aby ją zmienić.
artist-usage-name = nazwa

## Statystyki biblioteki: /stats

stats-title = 📚 Twoja biblioteka
stats-catalog-down = ⚠️ Navidrome nie odpowiada: na razie bez albumów i gatunków
weekly-hint = Może pora go posłuchać?
night-title = 🌙 <b>Podczas ciszy nocnej</b>

clearcache-title = 🧹 Co pamięta serwer
clearcache-lyrics-hint = Teksty znalezione w internecie. Bez nich następne wyszukiwanie znów zapyta serwisy z tekstami.
clearcache-translations-hint = Gotowe tłumaczenia. Bez nich za te same utwory trzeba będzie zapłacić ponownie.
clearcache-lyrics-button = Wyczyść teksty
clearcache-translations-button = Wyczyść tłumaczenia
clearcache-done =
    🧹 { $count ->
        [one] Usunięto { $count } wpis
        [few] Usunięto { $count } wpisy
        [many] Usunięto { $count } wpisów
       *[other] Usunięto { $count } wpisu
    }

## Skanowanie biblioteki

scan-started = 🔎 Skanuję bibliotekę… Dam znać, co znajdę.
scan-nothing-new = 📚 Skanowanie biblioteki: nic nowego.
scan-added =
    { $count ->
        [one] 📚 Skanowanie biblioteki: dodano { $count } nowy folder.
        [few] 📚 Skanowanie biblioteki: dodano { $count } nowe foldery.
        [many] 📚 Skanowanie biblioteki: dodano { $count } nowych folderów.
       *[other] 📚 Skanowanie biblioteki: dodano { $count } nowego folderu.
    }
scan-single-track = Pojedynczy utwór
scan-next = 🔎 Teraz dla każdego teksty i głośność.
scan-settling =
    { $count ->
        [one] ⏳ { $count } folder jest jeszcze kopiowany — doda go następne skanowanie.
        [few] ⏳ { $count } foldery są jeszcze kopiowane — doda je następne skanowanie.
        [many] ⏳ { $count } folderów jest jeszcze kopiowanych — doda je następne skanowanie.
       *[other] ⏳ { $count } folderu jest jeszcze kopiowane — doda je następne skanowanie.
    }
scan-finished =
    { $count ->
        [one] ✅ Skanowanie biblioteki zakończone: { $count } folder gotowy — teksty i głośność przetworzone.
        [few] ✅ Skanowanie biblioteki zakończone: { $count } foldery gotowe — teksty i głośność przetworzone.
        [many] ✅ Skanowanie biblioteki zakończone: { $count } folderów gotowych — teksty i głośność przetworzone.
       *[other] ✅ Skanowanie biblioteki zakończone: { $count } folderu gotowe — teksty i głośność przetworzone.
    }
scan-failed = ⚠️ W tym nieudane: { $count } — zobacz /history.
inbox-title = 📥 Import zakończony
inbox-nothing-new = 📥 Import zakończony: nic nowego
inbox-tracks = Nowe utwory: { $count }
inbox-present = Już w bibliotece: { $count }
inbox-left = ⚠️ Pominięte: { $count }. Przyczyny są w Mini App.
inbox-stopped-cancelled = ⏹ Import został zatrzymany.
inbox-stopped-disk-full = ⚠️ Import przerwany: dysk jest prawie pełny.
inbox-stopped-failed = ⚠️ Import przerwany z powodu błędu.

## Zlecenia: /status i /history

status-queued = W kolejce
status-queued-emoji = ⏳
status-importing = Importowanie
status-importing-emoji = 📚
status-imported = Zaimportowano, przetwarzanie tekstów
status-imported-emoji = 📥
status-processing_lyrics = Przetwarzanie tekstów
status-processing_lyrics-emoji = 📝
status-completed = Gotowe
status-completed-emoji = ✅
status-completed_partial = Gotowe (częściowo)
status-completed_partial-emoji = ✅
status-failed = Nie udało się
status-failed-emoji = ❌
status-cancelled = Anulowano
status-cancelled-emoji = 🚫
request-status = ℹ️ Stan: { $status }
request-status-usage = Użycie: <code>/status</code> — Twoje ostatnie zlecenie albo <code>/status &lt;id zlecenia&gt;</code> — 32-znakowe id z karty zlecenia.
no-requests = 📭 Nie masz jeszcze żadnych zleceń.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Nic nie znaleziono.
history-page = Strona { $page } z { $pages }
queue-title = ⏳ <b>W toku u wszystkich</b>
queue-empty = ✅ Teraz nic nie jest w toku.
queue-percent = { $percent }%
queue-own = 👤 ty
queue-more = … i jeszcze { $count }

## Shared links

shared-gone = Obecnie nie ma tego w bibliotece.
shared-request-button = ➕ Zleć
shared-requested = ⏳ Zlecenie przyjęte.
retry-button = 🔁 Ponów
retry-started = 🔁 Próbuję ponownie…
status-delete-button = 🗑 Usuń z biblioteki
deletion-ask-again = To pytanie jest stare: sprawdź jeszcze raz
request-failed = ❌ Zlecenie nie powiodło się na etapie <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Format stratny: { $format }
lossy-format-unknown = ⚠️ Format stratny

## Tekst jednego utworu: co się z nim stało

lyrics-status-pending = oczekuje
lyrics-status-not_found = nie znaleziono tekstu
lyrics-status-translated = przetłumaczono
lyrics-status-translated_low_quality = przetłumaczono (częściowo)
lyrics-status-failed = nie udało się
lyrics-status-instrumental = instrumentalny
lyrics-status-untranslated = nie przetłumaczono

## Przetwarzanie tekstów

lyrics-started =
    { $count ->
        [one] 🔎 Szukam tekstów i tłumaczę: <b>{ $artist } — { $title }</b> <i>({ $count } utwór)</i>
        [few] 🔎 Szukam tekstów i tłumaczę: <b>{ $artist } — { $title }</b> <i>({ $count } utwory)</i>
        [many] 🔎 Szukam tekstów i tłumaczę: <b>{ $artist } — { $title }</b> <i>({ $count } utworów)</i>
       *[other] 🔎 Szukam tekstów i tłumaczę: <b>{ $artist } — { $title }</b> <i>({ $count } utworu)</i>
    }
retranslation-complete = 🔄 Ponowne tłumaczenie zakończone.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: zapisano { $count } utwór ({ $details })
        [few] ✅ <b>{ $artist } — { $title }</b>: zapisano { $count } utwory ({ $details })
        [many] ✅ <b>{ $artist } — { $title }</b>: zapisano { $count } utworów ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: zapisano { $count } utworu ({ $details })
    }
lyrics-kind-synced = tekst zsynchronizowany
lyrics-kind-plain = tekst bez synchronizacji
lyrics-kind-mixed = z synchronizacją: { $synced }, bez niej: { $plain }
lyrics-count-instrumental = instrumentalne: { $count }
lyrics-count-translated = przetłumaczono: { $count }
lyrics-all-translated = przetłumaczono
lyrics-problems = ⚠️ Bez tekstu: { $not_found }, nie udało się: { $failed }
lyrics-problems-partial = ⚠️ Bez tekstu: { $not_found }, nie udało się: { $failed }, przetłumaczono częściowo: { $partial }
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ W albumie brakuje { $count } utworu
        [few] ⚠️ W albumie brakuje { $count } utworów
        [many] ⚠️ W albumie brakuje { $count } utworów
       *[other] ⚠️ W albumie brakuje { $count } utworu
    }
lyrics-untranslated = 🌐 Bez tłumaczenia: { $count } — zapisano oryginalny tekst
translate-tracks-button =
    { $count ->
        [one] 🌐 Tłumacz ({ $count } utwór)
        [few] 🌐 Tłumacz ({ $count } utwory)
        [many] 🌐 Tłumacz ({ $count } utworów)
       *[other] 🌐 Tłumacz ({ $count } utworu)
    }
lyrics-track-retried =
    🔄 Utwór { $number }, ponowne tłumaczenie: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Użycie: { $usage }

    Przykład: { $example }
command-usage-examples =
    Użycie: { $usage }

    Przykłady:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Stan: { $status } · Język: { $language }
lyrics-unknown = brak danych
lyrics-truncated = ⋯ tekst skrócono
lyrics-retry-started = 🔄 Tłumaczę od nowa utwór { $number } z <code>{ $id }</code>. Dam znać, gdy będzie gotowe.
retranslate-started =
    { $count ->
        [one] 🔄 Rozpoczęto ponowne tłumaczenie <code>{ $id }</code>: { $count } utwór w kolejce (już aktualne: { $skipped }). Dam znać, gdy będzie gotowe.
        [few] 🔄 Rozpoczęto ponowne tłumaczenie <code>{ $id }</code>: { $count } utwory w kolejce (już aktualne: { $skipped }). Dam znać, gdy będzie gotowe.
        [many] 🔄 Rozpoczęto ponowne tłumaczenie <code>{ $id }</code>: { $count } utworów w kolejce (już aktualne: { $skipped }). Dam znać, gdy będzie gotowe.
       *[other] 🔄 Rozpoczęto ponowne tłumaczenie <code>{ $id }</code>: { $count } utworu w kolejce (już aktualne: { $skipped }). Dam znać, gdy będzie gotowe.
    }
choose-language = 🌐 Wybierz język tłumaczenia:
retranslate-all-button = ⚡ Tłumacz wszystko od nowa

## /settings

settings-title = ⚙️ <b>Ustawienia</b>
settings-default-mark = <i>domyślnie</i>
settings-translation =
    { $value ->
        [manual] 🌐 Tłumaczenie: ręczne (przycisk „🌐 Tłumacz”)
        [off] 🌐 Tłumaczenie: wyłączone
       *[auto] 🌐 Tłumaczenie: automatyczne
    }
settings-translation-locked = 🌐 Tłumaczenie: wyłączone — { $reason }
settings-language = 🗣 Język: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Teksty: oryginał + tłumaczenie
       *[translated] 📝 Teksty: tylko tłumaczenie
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanizacja CJK: włączona
       *[off] 🈁 Romanizacja CJK: wyłączona
    }
settings-quiet = 🌙 Cisza nocna: { $hours }
settings-quiet-off = wyłączona
settings-interface = 🌍 Interfejs: { $language }
settings-interface-follows = <i>jak w Telegramie</i>
settings-theme =
    { $value ->
        [light] 🎨 Motyw Mini App: jasny
        [dark] 🎨 Motyw Mini App: ciemny
       *[system] 🎨 Motyw Mini App: jak w urządzeniu
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Przełącz na ręczne
       *[auto] 🌐 Przełącz na automatyczne
    }
settings-language-button = 🗣 Język
settings-mode-button = 📝 Teksty
settings-messages-button = 🔔 Wiadomości
settings-romanize-button =
    { $target ->
        [on] 🈁 Włącz romanizację
       *[off] 🈁 Wyłącz romanizację
    }
settings-interface-button = 🌍 Interfejs
settings-interface-telegram-button = Jak w Telegramie
settings-default-button = ↩️ Domyślnie
settings-back-button = ‹ Wstecz
settings-saved-alert = ✅ Zapisano
settings-language-menu =
    🗣 <b>Język tłumaczenia</b>
    Wybierz poniżej albo wyślij <code>/settings language xx</code> z dowolnym dwuliterowym kodem.
settings-language-usage = Użycie: <code>/settings language xx</code> — dwuliterowy kod języka, np. <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Teksty</b>
    Tylko tłumaczenie czy wers oryginału razem z tłumaczeniem?
settings-mode-translated-button = Tylko tłumaczenie
settings-mode-bilingual-button = Oryginał + tłumaczenie
settings-messages-menu =
    🔔 <b>Wiadomości</b>
    Dotknij rodzaju, aby go włączyć lub wyłączyć. Pytania i błędy przychodzą zawsze.

    🌙 W ciszy nocnej przychodzą tylko pytania, bez dźwięku. Reszta czeka na jedną wiadomość rano. Obowiązuje czas serwera.
settings-interface-menu =
    🌍 <b>Interfejs</b>
    Język bota i Mini App oraz motyw Mini App.
settings-interface-machine = * tłumaczenie maszynowe: niektóre zwroty mogą brzmieć dziwnie
settings-theme-system-button = 📱 Jak w urządzeniu
settings-theme-light-button = ☀️ Jasny
settings-theme-dark-button = 🌙 Ciemny
server-button = 🛠 Serwer
server-title =
    🛠 <b>Serwer</b>
    Te ustawienia dotyczą wszystkich.
server-translation =
    { $value ->
        [on] 🌐 Tłumaczenie: włączone
       *[off] 🌐 Tłumaczenie: wyłączone
    }
server-translation-button =
    { $target ->
        [on] 🌐 Włącz tłumaczenie
       *[off] 🌐 Wyłącz tłumaczenie
    }
server-defaults-title = Dopóki ktoś nie wybierze sam:
server-language-as-interface = jak interfejs
server-language-menu =
    🗣 <b>Język tłumaczenia</b>
    Dla osób, które nie wybrały własnego.
server-interface-menu =
    🌍 <b>Interfejs</b>
    Dla osób, których Telegram jest w języku nieobecnym w Ownify.
server-limits-button = 🚦 Limity
server-limits-menu =
    🚦 <b>Limity</b>
    Dla wszystkich oprócz administratorów.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Dla całego serwera:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Teksty w bibliotece</b>
coverage-synced = Zsynchronizowane
# Lyrics without a time for the lines
coverage-plain = Niezsynchronizowane
coverage-instrumental = Instrumentalne
coverage-missing = Bez tekstu
coverage-translated = Przetłumaczone
# Above the names of the lyrics services
coverage-providers = Skąd pochodzą
coverage-empty = Nie ma jeszcze utworów do policzenia.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Wydano { $percent }% dzisiejszego budżetu modelu językowego</b>: { $spent } z { $budget }
budget-spent = 💸 <b>Dzisiejszy budżet modelu językowego jest wyczerpany</b>: { $spent } z { $budget }. Nowe teksty do jutra zostają w oryginale.
service-degraded = 🔴 <b>{ $name }</b>: nie działa
service-recovered = 🟢 <b>{ $name }</b>: znów działa
service-was-down = Czas przerwy: { $minutes } min

## Long silence was found

silence-title = Długa cisza
silence-question = Przyciąć? Muzyka się nie zmieni, ale wyciętego fragmentu nie da się odzyskać.
silence-working = Przycinanie…
silence-trimmed = Gotowe: ciszy mniej o { $length }
silence-failed = Nie udało się przyciąć: { $titles }
silence-left = Cisza zostaje. To pytanie już się nie pojawi.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Gdzie jesteś zalogowany poza Telegramem
# Answer in a group
devices-private = 🔐 Urządzenia pokazuję tylko w czacie prywatnym.
# Above the code
device-code-title = Kod dla nowego urządzenia
# Of the server, or of the new device: "192.0.2.1"
device-address = Adres: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Kod, który tu był, już nie działa. Nowy: /devices
device-signed-in = Logowanie na nowym urządzeniu
# Signs the new device out
device-not-me-button = To nie ja
# To an administrator. $count is at least 100
device-codes-guessed = Ktoś próbuje kodów logowania: { $count } błędnych w kilka minut. Tak nie da się żadnego odgadnąć, ale jeśli to potrwa, sprawdź, kto łączy się z serwerem.
