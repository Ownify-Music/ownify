### Ekrany Mini App. Zwykły tekst; znacznik w rodzaju <link>…</link> oznacza
### część, którą ekran zamienia w element, i zostaje w każdym tłumaczeniu.

## Błędy

error-unreachable = Ownify nie odpowiada. Spróbuj ponownie.
error-session-expired = Sesja wygasła. Otwórz aplikację ponownie z Telegrama.
error-unexpected = Coś poszło nie tak. Spróbuj ponownie.

## Etykiety na okładkach

cover-hi-res = Hi-Res
cover-lossy = Stratny

## Strona, która nie istnieje

not-found-title = Nie znaleziono strony
not-found-hint = Ta część aplikacji jest wyłączona na serwerze albo link jest nieaktualny.
not-found-home-button = Na stronę główną

## Nawigacja

nav-home = Start
nav-library = Biblioteka
nav-search = Szukaj
nav-queue = Kolejka
nav-settings = Ustawienia

nav-more = Więcej

nav-label = Strony aplikacji
nav-back = Wstecz

nav-queue-waiting =
    { $count ->
        [one] { $count } zlecenie czeka na Twoją odpowiedź
        [few] { $count } zlecenia czekają na Twoją odpowiedź
        [many] { $count } zleceń czeka na Twoją odpowiedź
       *[other] { $count } zlecenia czeka na Twoją odpowiedź
    }

## Używane w kilku miejscach

open = Otwórz
close = Zamknij

more-actions = Więcej działań
remote-actions-button = Więcej
remote-done = Gotowe: { $action }
load-more-button = Pokaż więcej
clear-filters-button = Wyczyść filtry
select-button = Zaznacz
selection-count = Zaznaczono: { $count }
names-more = i jeszcze { $count }
picker-search = Szukaj
picker-nothing = Brak pasujących pozycji
search-clear = Wyczyść wyszukiwanie

setting-default = domyślnie
setting-reset-button = Przywróć domyślne

step-of = { $step } z { $count } · { $name }

## Stan zlecenia, na małej etykiecie

request-status-queued = W kolejce
request-status-importing = Importowanie
request-status-imported = Zaimportowano
request-status-processing_lyrics = Teksty
request-status-completed = Gotowe

request-status-completed_partial = Częściowo
request-status-failed = Nie udało się
request-status-cancelled = Anulowano

## Tekst utworu, na małej etykiecie

lyrics-chip-translated = Przetłumaczony
lyrics-chip-translated_low_quality = Częściowo przetłumaczony

lyrics-chip-untranslated = Tylko oryginał
lyrics-chip-instrumental = Instrumentalny
lyrics-chip-not_found = Brak tekstu
lyrics-chip-pending = Oczekuje
lyrics-chip-failed = Nie udało się

lyrics-synced = zsynchronizowany

track-not-requested = spoza zlecenia

## Teksty: co można zrobić

lyrics-translate-button =
    { $count ->
        [one] Tłumacz { $count } utwór
        [few] Tłumacz { $count } utwory
        [many] Tłumacz { $count } utworów
       *[other] Tłumacz { $count } utworu
    }
lyrics-language-title = Przetłumacz na
lyrics-retry-button = Ponów szukanie tekstów
lyrics-retry-hint = Jeszcze raz szuka brakujących tekstów i tłumaczy to, co nie ma jeszcze dobrego tłumaczenia.
lyrics-replace-title = Zastąpić poprawiony tekst?
lyrics-edited-chip = Poprawiony
lyrics-edit-hint = Dotknij wiersza, aby go poprawić
lyrics-line-original = Oryginał
lyrics-line-translation = Tłumaczenie
lyrics-line-text = Tekst
lyrics-line-saved = Wiersz zapisany
lyrics-line-conflict = Tekst w międzyczasie się zmienił. Teraz wiersz brzmi:
save-button = Zapisz
discard-button = Odrzuć
discard-title = Zamknąć bez zapisywania?
discard-hint = Wpisany tekst przepadnie.
lyrics-retranslate-button = Tłumacz od nowa…
lyrics-retranslate-hint = Tłumaczy od nowa wszystkie utwory na dowolny język.
lyrics-run-started =
    { $count ->
        [one] Przetwarzanie tekstu { $count } utworu
        [few] Przetwarzanie tekstów { $count } utworów
        [many] Przetwarzanie tekstów { $count } utworów
       *[other] Przetwarzanie tekstów { $count } utworu
    }

## Pliki albumu

album-gapless = Album bez przerw

album-not-continuous = Z przerwami

## Start

home-greeting = Cześć, { $name }!

stat-artists =
    { $count ->
        [one] wykonawca
        [few] wykonawcy
        [many] wykonawców
       *[other] wykonawcy
    }
stat-albums =
    { $count ->
        [one] album
        [few] albumy
        [many] albumów
       *[other] albumu
    }
stat-tracks =
    { $count ->
        [one] utwór
        [few] utwory
        [many] utworów
       *[other] utworu
    }
home-library-unavailable = Statystyki biblioteki są niedostępne
home-library-unavailable-hint = Navidrome nie odpowiada. Zlecenia i ustawienia nadal działają.
home-in-progress = W toku
home-open-queue = Otwórz kolejkę
home-weekly-open = Wróć do niego
home-newest = Najnowsze albumy
home-all-albums = Wszystkie albumy

## Biblioteka

library-title = Biblioteka

library-views = Co pokazać
library-albums = Albumy
library-artists = Wykonawcy
library-empty-title = Twoja biblioteka jest pusta
library-empty-hint = Umieść albumy w folderze z muzyką na serwerze, a potem uruchom skanowanie.
scan-button = Skanuj bibliotekę
scan-running-button = Skanowanie…
library-scan-added =
    { $count ->
        [one] Dodano { $count } nowy folder: teraz teksty i głośność.
        [few] Dodano { $count } nowe foldery: teraz teksty i głośność.
        [many] Dodano { $count } nowych folderów: teraz teksty i głośność.
       *[other] Dodano { $count } nowego folderu: teraz teksty i głośność.
    }
library-scan-nothing-new = W folderze biblioteki nie ma nic nowego.
library-scan-settling =
    { $count ->
        [one] { $count } folder jest jeszcze kopiowany: przeskanuj później.
        [few] { $count } foldery są jeszcze kopiowane: przeskanuj później.
        [many] { $count } folderów jest jeszcze kopiowanych: przeskanuj później.
       *[other] { $count } folderu jest jeszcze kopiowane: przeskanuj później.
    }

album-order = Kolejność albumów
album-order-newest = Najnowsze
album-order-recent = Ostatnio słuchane

album-order-frequent = Często słuchane
album-order-random = Losowo
album-order-by-name = A–Z

genre-filter = Gatunek
genre-any = Dowolny gatunek

quality-filter = Format
quality-any = Dowolny format
quality-hires = Hi-Res
quality-lossless = Bezstratny
quality-lossy = Stratny
albums-none-match = Brak pasujących albumów
albums-none-played = Jeszcze nic nie odtworzono
albums-none-played-hint = Albumy pojawią się tutaj, gdy odtwarzacz zgłosi odsłuchania do Navidrome z tego samego konta, którego używa Ownify.

artists-index = Wykonawcy według liter

## Wykonawca

artist-in-library = W Twojej bibliotece
artist-empty = Nie ma jeszcze nic tego wykonawcy
artist-about = O wykonawcy
artist-genres-source = Gatunki: { $source }
artist-library-chip = W bibliotece
show-more-button = Pokaż więcej
show-less-button = Pokaż mniej

## Album

album-label = Album
album-disc = Płyta { $number }
album-lyrics-title = Teksty
album-lyrics-untranslated =
    { $count ->
        [one] { $count } utwór tylko z oryginalnym tekstem
        [few] { $count } utwory tylko z oryginalnym tekstem
        [many] { $count } utworów tylko z oryginalnym tekstem
       *[other] { $count } utworu tylko z oryginalnym tekstem
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } utwór bez tekstu
        [few] { $count } utwory bez tekstu
        [many] { $count } utworów bez tekstu
       *[other] { $count } utworu bez tekstu
    }
album-lyrics-complete = Niczego tu nie brakuje.
album-from-request = Z Twojego zlecenia
album-from-scan = Znaleziony podczas skanowania biblioteki
album-open-request = Otwórz zlecenie
delete-album-button = Usuń album…
delete-track-button = Usuń utwór…

## Wyszukiwanie

search-field = Szukaj w bibliotece

search-field-links = Wykonawca, album, utwór lub link
search-button = Szukaj
search-send-link-button = Wyślij link
search-too-short = Minimalna liczba znaków: { $min }.
search-too-long = Maksymalna liczba znaków: { $max }.
search-in-library = W Twojej bibliotece
search-none-in-library = Brak wyników w bibliotece.

search-kind-artist = Wykonawca
search-kind-song = Utwór
search-empty-title = Przeszukaj swoją bibliotekę
search-empty-hint = Znajdź wykonawców, albumy i utwory, które już masz.
search-link-hint = Linków nie można wyszukiwać: wpisz wykonawcę, album lub utwór.

## Kolejka i historia

queue-views = Które zlecenia pokazać
queue-active = Aktywne
queue-everyone = Wszyscy
queue-history = Historia
queue-empty-title = Nic nie jest w toku
queue-empty-hint = Tutaj widać importy i przetwarzanie tekstów.
queue-everyone-empty = Tutaj widać zlecenia wszystkich, którzy korzystają z serwera.
queue-somebody = Ktoś
queue-recent = Ostatnio zakończone
queue-all-history = Cała historia
queue-select = Wybierz zlecenie
history-field = Wykonawca lub tytuł, dowolnym alfabetem

history-filter = Stan
history-any-status = Dowolny stan
history-none-match = Brak pasujących zleceń
history-empty-title = Nie ma jeszcze zleceń

## Zlecenie

request-kind-album = Album
request-kind-track = Utwór
request-kind-playlist = Playlista
request-kind-scan = Skanowanie biblioteki
request-open-album-button = Otwórz w bibliotece
share-title = Udostępnij
share-hint = Link otworzą tylko osoby z dostępem do tego serwera.
request-retried = Zlecenie wysłano ponownie
request-no-tracks = Utwory pojawią się tutaj, gdy trafią do biblioteki.

## Dźwięk utworu według pomiaru

sound-loudness = Głośność
sound-track-gain = Wzmocnienie utworu
sound-album-gain = Wzmocnienie albumu
sound-peak = Poziom szczytowy

sound-padding = Opóźnienie / dopełnienie

sound-silence = Cisza, ms
sound-not-analyzed = Głośność nie została jeszcze zmierzona.
sound-range = Zakres głośności
sound-bit-depth = Głębia bitowa
sound-sample-rate = Częstotliwość próbkowania
sound-bitrate = Przepływność
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kb/s

## A track of the library

track-position = Utwór { $number }
track-position-disc = Utwór { $number } · płyta { $disc }
track-sound-title = Dźwięk
track-sound-analyzed = Zmierzono
track-sound-pending = Czeka na pomiar
track-sound-unknown = Nie zmierzono
track-sound-pending-hint = Plik zostanie zmierzony wkrótce po dodaniu.
track-sound-unknown-hint = Skanowanie biblioteki nie znalazło jeszcze tego albumu.
track-gain-hint = O tyle odtwarzacz z ReplayGain zmienia głośność, aby cała muzyka brzmiała równie głośno.
track-lyrics-all = Pokaż cały tekst
track-similar-title = Podobne utwory
track-similar-source = Na podstawie danych ListenBrainz
track-in-library = W bibliotece
track-in-queue = W kolejce

## Ustawienia

settings-group-messages = Powiadomienia
notify-lyrics-hint = Gdy gotowe jest to, co zlecono tutaj. Na zlecenia z czatu bot odpowiada zawsze.
notify-scans-hint = Co znalazło regularne skanowanie i gdzie w utworach jest długa cisza
quiet-title = Cisza nocna
quiet-hint = W ciszy nocnej przychodzą tylko pytania, bez dźwięku. Reszta czeka na jedną wiadomość rano. Obowiązuje czas serwera.
quiet-from = Od
quiet-to = Do
settings-weekly-hint = Raz w tygodniu cicha wiadomość o albumie, o którym można było zapomnieć
settings-group-interface = Interfejs
settings-interface-language = Język interfejsu
settings-interface-language-hint = Aplikacja i bot

settings-as-in-telegram = Jak w Telegramie

settings-machine-translated = tłumaczenie maszynowe
settings-look = Motyw

theme-system = Systemowy
theme-light = Jasny
theme-dark = Ciemny
settings-group-lyrics = Teksty
settings-translate = Tłumaczenie
settings-translate-hint = Ręcznie: teksty pozostają w oryginale, dopóki nie stukniesz „Tłumacz”.
translate-auto = Automatycznie
translate-manual = Ręcznie
settings-lyrics-language = Język tekstów
settings-lyrics-language-hint = Na ten język są tłumaczone teksty piosenek

glossary-title = Glosariusz
glossary-about = Słowa wykonawcy tłumaczone zawsze tak samo
glossary-lead = Te hasła są dla wykonawcy zawsze tłumaczone tak samo. Są wspólne dla wszystkich na tym serwerze.
glossary-artist = Wykonawca
glossary-choose = Wybierz wykonawcę
glossary-terms = Hasła: { $count }
glossary-empty = Nie ma jeszcze haseł.
glossary-empty-hint = Warto dodać imiona, miejsca i powracające motywy.
glossary-add-button = Dodaj hasło
glossary-add-line = Do glosariusza
glossary-note = Uwaga (opcjonalnie)
glossary-note-example = zwrot na „ty”
glossary-saved = Hasło zapisane
glossary-affected = Przetłumaczone utwory z tym hasłem: { $count }. Aby je zastosować, przetłumacz ich albumy ponownie.
glossary-hints-title = Przetłumaczone różnie
glossary-hints-lead = Te wiersze występują w kilku utworach. Dotknij wiersza, aby zrobić z niego hasło.
glossary-delete-title = Usunąć to hasło?
glossary-delete-hint = Wykonane z nim tłumaczenia pozostaną bez zmian.

storage-area-library = Biblioteka
storage-area-backups = Kopie zapasowe
storage-area-import = Czekają na import
storage-area-cleanable = Do zwolnienia: { $size }
storage-scan = Szukanie nowej muzyki
storage-scan-every = co { $hours } godz.
storage-scan-manual = przy starcie i ręcznie
storage-clean-button = Wyczyść
storage-clean-title = Wyczyścić dysk?
storage-clean-hint = Usuwane są pliki tymczasowe i pozostałości przerwanej pracy. Muzyka w bibliotece zostaje.
storage-clean-done = Zwolniono: { $size }

server-settings-title = Ustawienia serwera
server-settings-hint = Te ustawienia dotyczą wszystkich.
server-translate-hint = Wyłączone: niczyje teksty nie są tłumaczone.
server-group-defaults = Dla osób bez własnego wyboru
server-as-interface = Jak interfejs
server-interface-language-hint = Dla osób, których Telegram jest w języku nieobecnym w Ownify.
server-group-limits = Limity na osobę
limit-requests-hint = Playlista lub import liczy się jako jedno.
limit-tokens-hint = Jedna piosenka zużywa około 2000. Potem teksty zostają bez tłumaczenia.
limit-as-server = Jak dla wszystkich: { $value }

settings-group-administration = Administracja
people-title = Osoby
people-hint = Kto może korzystać z bota i Mini App
people-you-chip = ty
people-admin = Administrator
people-named = Z ustawień serwera
people-use-today = Dzisiaj: zlecenia { $requests }, tokeny tłumaczenia { $tokens }
people-limits-button = Limity
people-limits-title = Limity: { $name }
people-joined = Z zaproszenia, { $date }
people-unnamed = Użytkownik { $id }
people-remove-button = Usuń
people-remove-title = Odebrać dostęp: { $name }?
people-remove-hint = Bot i Mini App przestaną odpowiadać w ciągu minuty. Muzyka i historia zostaną.
people-removed = Odebrano dostęp: { $name }
invitations-open = Aktywne zaproszenia
invitation-until = Do { $date }
invitation-made = Utworzono { $date }
invitation-made-by = Od: { $name }, { $date }
invitation-new-button = Nowe zaproszenie
invitation-title = Zaproszenie
invitation-hint = Z tego linku może skorzystać jedna osoba do { $date }. Nie pokaże się ponownie.
invitation-revoked-toast = Link już nie działa
link-copy-button = Kopiuj link
link-copied = Skopiowano link
link-no-bot = Adres bota nie jest jeszcze znany: uruchom bota i otwórz stronę ponownie.

settings-lines = Wersy
lines-translated = Tylko tłumaczenie
lines-bilingual = Oryginał + tłumaczenie
settings-romanized = Romanizacja CJK
settings-romanized-hint = Dodaje do chińskich, japońskich i koreańskich wersów zapis wymowy alfabetem łacińskim
settings-group-about = O aplikacji
about-version = Wersja
about-modules = Moduły

about-no-modules = brak
about-changes = Co nowego
about-changes-button = Lista zmian

## Configuration check

checks-again-button = Sprawdź ponownie
checks-just-now = Sprawdzono przed chwilą
server-budget-hint = Dla całego serwera. Gdy się wyczerpie, do następnego dnia nic nie jest tłumaczone.

## Import of own files

import-title = Import
import-hint = Własne pliki z folderu na serwerze
import-intro = Ownify czyta tagi i nazwy plików, układa muzykę w bibliotece oraz dodaje teksty i okładki. Folder na serwerze:
import-open-files-button = Otwórz pliki
import-originals = Oryginalne pliki
import-originals-keep = Zostaw
import-originals-move = Przenieś
import-originals-keep-hint = Zostaną w folderze. Razem z biblioteką mogą zająć dwa razy więcej miejsca.
import-originals-move-hint = Znikną z folderu, gdy tylko trafią do biblioteki. Najlepsze dla dużego archiwum.
import-translate = Tłumacz teksty
import-translate-hint = Zużywa zapytania do modelu językowego. Album można przetłumaczyć też później.
import-start-button = Importuj
import-check-button = Najpierw sprawdź
import-stop-button = Zatrzymaj
import-checking = Przeglądanie plików
import-running = Trwa import
import-cancelled = Import został zatrzymany. To, co już jest w bibliotece, tam zostanie.
import-disk-full = Import przerwany: dysk jest prawie pełny.
import-failed = Import przerwany z powodu błędu.
import-nothing-new = W folderze nie ma nic nowego.
import-result-check = To tylko sprawdzenie: nic nie zmieniono
import-result-done = Ostatni import
import-stat-new = Nowe
import-stat-present = Już w bibliotece
import-stat-left = Pominięte
import-settling = Pliki, które jeszcze się kopiują: { $count }. Powtórz import nieco później.
import-recognition-failed = Usługa rozpoznająca utwory po dźwięku nie odpowiedziała. Część plików mogła zostać bez nazwy.
import-left-title = Pominięte
import-albums-title = Albumy i utwory
import-reason-conflict = W bibliotece jest już inny plik tego utworu. Wybierz, co zrobić, i powtórz import.
import-reason-unknown = Ani tagi, ani nazwa nie mówią, co to za utwór.
import-reason-unreadable = Plik jest uszkodzony albo to nie muzyka.
import-reason-not-replaced = Nie udało się zastąpić pliku w bibliotece.
import-reason-failed = Nie udało się zaimportować pliku.
import-decide-skip = Pomiń
import-decide-replace = Zastąp
import-decide-both = Zostaw oba

## Trimming a track, and the page of long silence

trim-title = Przycinanie
trim-hint = Zostaw tylko część utworu, na przykład bez długiej końcówki.
trim-silence-button = Wytnij ciszę
trim-choose-button = Wybierz fragment
trim-start = Początek
trim-end = Koniec
trim-keep = Zostanie: { $start } – { $end } · { $length }
trim-listen-button = Posłuchaj
trim-listen-end-button = Posłuchaj końca
trim-stop-button = Zatrzymaj
trim-question = Przyciąć utwór?
trim-question-hint = Na zawsze zniknie: { $length }. Tekst przesunie się razem z muzyką.
trim-done = Gotowe. Utwór trwa teraz { $length }
silence-page-title = Długa cisza
silence-page-hint = Utwory, które zaczynają się lub kończą długą ciszą. Wyciętego fragmentu nie da się odzyskać.
silence-none = Brak długiej ciszy
silence-trim-all-button = Przytnij wszystkie
silence-all-question = Przyciąć wszystkie te utwory?
silence-all-hint = Ich długa cisza zniknie na zawsze.
silence-all-done = Przycięte utwory: { $count }
silence-all-failed = Nie udało się przyciąć: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Śpiewaj
# What there is: times of every word; a copy without the voice
sing-chip-words = Słowo po słowie
sing-chip-instrumental = Bez głosu
sing-open-button = Otwórz karaoke
sing-remove-words-button = Usuń czasy słów…
sing-remove-instrumental-button = Usuń instrumental…
sing-remove-words-question = Usunąć czasy słów?
sing-remove-instrumental-question = Usunąć wersję bez głosu?
sing-remove-hint = Utwór i jego tekst zostają. Usunięte można utworzyć ponownie.
sing-removed = Usunięto
# Instead of the text on the page of singing
sing-no-times = Nie wiadomo jeszcze, kiedy śpiewany jest który wers.
# Labels for screen readers
sing-play = Odtwórz
sing-pause = Pauza
sing-position = Miejsce w utworze
# With or without the voice of the singer
sing-version = Głos wokalisty
sing-without-voice = Bez głosu
sing-with-voice = Z głosem

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = To urządzenie
# What a device is; also its name when nothing else is known
device-kind-browser = Przeglądarka
device-kind-program = Program
device-kind-android = Aplikacja na Androida
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Aby dodać urządzenie, wyślij /devices do bota Ownify w Telegramie.
# $name: "Firefox on Linux"
device-added = Zalogowano: { $name }
# $time: "9:41"
device-code-left = Ważny jeszcze { $time }
device-code-expired = Ten kod stracił ważność.
device-code-new-button = Nowy kod
device-code-copy-button = Kopiuj kod
device-code-copied = Kod skopiowany
sign-in-title = Zaloguj się do Ownify
# Where the code comes from
sign-in-hint = Wyślij /devices do bota Ownify w Telegramie i wybierz „Dodaj urządzenie”: pokaże kod.
# Above the field for the code
sign-in-code = Kod
# Above the field for the name
sign-in-device = Nazwa tego urządzenia
# "Firefox on Linux"
sign-in-device-name = { $browser }, { $system }
sign-in-button = Zaloguj się
