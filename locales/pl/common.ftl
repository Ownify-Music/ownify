### Słowa wspólne dla bota i Mini App. Zwykły tekst, bez znaczników.

retry = Ponów
unknown = Brak danych
artist-albums =
    { $count ->
        [one] { $count } album w bibliotece
        [few] { $count } albumy w bibliotece
        [many] { $count } albumów w bibliotece
       *[other] { $count } albumu w bibliotece
    }
artist-similar = Podobni wykonawcy
album-count =
    { $count ->
        [one] { $count } album
        [few] { $count } albumy
        [many] { $count } albumów
       *[other] { $count } albumu
    }
track-count =
    { $count ->
        [one] { $count } utwór
        [few] { $count } utwory
        [many] { $count } utworów
       *[other] { $count } utworu
    }
artist-count =
    { $count ->
        [one] { $count } wykonawca
        [few] { $count } wykonawcy
        [many] { $count } wykonawców
       *[other] { $count } wykonawcy
    }
stats-lyrics = Teksty: przetłumaczone { $translated }, zsynchronizowane { $synced }
stats-size = { $size } na dysku
weekly-title = Album tygodnia
notify-lyrics = Zlecenia z Mini App
notify-scans = Skanowanie biblioteki

## Dlaczego coś odrzucono lub się nie udało. Koniec id to kod backendu.

problem-auth_invalid = Nie potwierdzono dostępu. Otwórz Mini App z Telegrama jeszcze raz; jeśli to nie pomoże, sprawdź ustawienia serwera.
problem-user_not_allowed = Nie masz dostępu do Ownify
problem-not_owner = To należy do innego użytkownika
problem-admin_only = Może to zrobić tylko administrator
problem-invitation_invalid = To zaproszenie już nie działa. Poproś o nowe.
problem-nothing_shared = Ten link prowadzi donikąd: być może muzykę usunięto.
problem-user_not_found = Ta osoba nie ma już dostępu
problem-not_removable = Ta osoba jest wpisana w pliku ustawień serwera
problem-request_not_found = Nie ma takiego zlecenia
problem-track_not_found = W tym zleceniu nie ma takiego utworu
problem-lyrics_not_found = Ten utwór nie ma zapisanego tekstu
problem-lyrics_changed = Tekst piosenki w międzyczasie się zmienił
problem-lyrics_busy = Trwa praca nad tekstem tego utworu
problem-invalid_line = Ten tekst nie może być wierszem piosenki
problem-lyrics_edited = Ten tekst poprawiono ręcznie
problem-lyrics_not_written = Nie można zapisać pliku z tekstem
problem-invalid_range = Musi zostać co najmniej 5 sekund utworu i coś trzeba wyciąć
problem-track_changed = Utwór w międzyczasie się zmienił. Spójrz na niego jeszcze raz.
problem-trim_failed = Nie udało się przyciąć utworu. Plik jest taki jak był.
problem-invalid_term = To nie może być hasło glosariusza
problem-glossary_full = Ten wykonawca ma już maksymalną liczbę haseł
problem-term_not_found = Tego hasła już nie ma
problem-library_item_not_found = Tego nie ma w bibliotece
problem-artist_not_found = Nie ma takiego wykonawcy
problem-invalid_request = Coś w zleceniu się nie zgadza: sprawdź je i spróbuj ponownie
problem-invalid_setting = Ta wartość jest niedozwolona
problem-already_running =
    { $what ->
        [lyrics] Teksty są już przetwarzane: poczekaj na zakończenie
        [audio] Analiza głośności już trwa
        [request] Takie samo zlecenie jest już w toku
        [scan] Skanowanie biblioteki już trwa: raport wkrótce
       *[other] To już trwa
    }
problem-wrong_state = Zlecenie jest jeszcze w toku: poczekaj na zakończenie
problem-not_retryable = Ponowić można tylko nieudane zlecenie
problem-album_busy = Zlecenie wciąż pracuje na tych plikach: poczekaj na zakończenie
problem-cleanup_running = Czyszczenie już trwa
problem-not_registered = Ownify nie zna jeszcze tych plików. Przeskanuj bibliotekę i spróbuj ponownie
problem-no_tracks = W bibliotece nie ma utworów z tego zlecenia
problem-up_to_date = Teksty są już aktualne
problem-translation_disabled = Tłumaczenie jest wyłączone na tym serwerze
problem-weekly_album_disabled = Album tygodnia jest wyłączony na tym serwerze
problem-rate_limited =
    { $seconds ->
        [one] Za dużo zleceń: spróbuj ponownie za { $seconds } sekundę
        [few] Za dużo zleceń: spróbuj ponownie za { $seconds } sekundy
        [many] Za dużo zleceń: spróbuj ponownie za { $seconds } sekund
       *[other] Za dużo zleceń: spróbuj ponownie za { $seconds } sekundy
    }
problem-daily_limit = Dzienny limit zleceń został wykorzystany: { $limit }. Spróbuj jutro.
problem-active_limit = Najwięcej zleceń w toku jednocześnie: { $limit }. Poczekaj, aż któreś się zakończy.
problem-translation_limit = Dzisiejszy limit tłumaczeń został wykorzystany. Spróbuj jutro.
problem-navidrome_unavailable = Biblioteka muzyczna (Navidrome) nie odpowiada. Spróbuj później.
problem-not_ready = Ownify jeszcze się uruchamia. Spróbuj za minutę.
problem-extension_unavailable = Ten moduł nie odpowiada. Spróbuj później.
problem-extension_refused = Moduł nie może tego teraz zrobić
problem-extension_timeout = Moduł działał zbyt długo, oczekiwanie przerwano. Spróbuj ponownie.
problem-extension_failed = Moduł nie dokończył zadania. Szczegóły są w jego dzienniku.
problem-extension_not_permitted = Moduł nie ma na to pozwolenia
problem-llm_unavailable = Na tym serwerze nie skonfigurowano modelu językowego
problem-llm_limit_reached = Dzienny limit modelu językowego został wyczerpany. Spróbuj jutro.
problem-translation_paused = Dzisiejszy budżet modelu jest wyczerpany: do jutra nic nie jest tłumaczone
problem-no_answer = Brak odpowiedzi
problem-database_not_writable = Nie można zapisać w bazie danych: sprawdź dysk i uprawnienia
problem-navidrome_no_login = Brak loginu i hasła: NAVIDROME_USER i NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome nie przyjmuje loginu i hasła z ustawień
problem-llm_no_key = Brak klucza, więc nic nie jest tłumaczone: LLM_API_KEY
problem-llm_key_rejected = Model językowy nie przyjmuje klucza: sprawdź LLM_API_KEY
problem-llm_no_answer = Model językowy nie odpowiada
problem-budget_without_prices = Bez cen budżet nie działa: ustaw LLM_PRICE_INPUT i LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Żaden serwis z tekstami nie odpowiada
problem-disk_low = Na dysku kończy się miejsce
problem-backup_missing = Nie ma kopii z ostatnich dwóch dni
problem-backup_unreadable = Nie udało się odczytać ostatniej kopii. Zrób nową i sprawdź dysk.
problem-offsite_no_answer = Usługa wysyłająca kopie nie odpowiada
problem-offsite_failed = Nie udało się wysłać ostatniej kopii. Szczegóły są w dzienniku serwera.
problem-unexpected = Coś poszło nie tak. Szczegóły są w dzienniku serwera.
problem-unknown = Nie udało się: { $detail }

## Usuwanie z biblioteki

delete-button = Usuń
cancel-button = Anuluj
invitation-share = Oto dostęp do mojej biblioteki muzycznej. Otwórz link i naciśnij Start.
share-button = Udostępnij
revoke-button = Wycofaj
deletion-title = Usunąć z biblioteki?
deletion-tracks = Utwory: { $count }
deletion-frees = Zwolni { $size }
deletion-shared = { $size } pozostanie zajęte: te same pliki są używane w innym folderze
deletion-unknown = Utwory, które zostaną, bo Ownify nie zna ich plików: { $count }
deletion-others = Prosił o to też ktoś inny: zniknie u was obu
deletion-final = Pliki znikną z dysku razem z tekstami. Tego nie da się cofnąć.
deletion-done = Usunięte utwory: { $count } · zwolniono { $size }
deletion-failed = Nie udało się usunąć: { $titles }
deletion-mark = Usunięto z biblioteki
lyrics-replace-question = Ten tekst poprawiono ręcznie. Nowe wyszukiwanie go zastąpi, a poprawki przepadną.
lyrics-replace-button = Zastąp
lyrics-edited-left = Poprawione ręcznie, bez zmian: { $count }
storage-title = Miejsce na dysku
storage-free = Wolne { $free } z { $total }
disk-low-title = Kończy się miejsce na dysku

## Limity osoby

limit-requests = Zleceń dziennie
limit-active = Zleceń jednocześnie
limit-tokens = Tokenów tłumaczenia dziennie
limit-budget = Dzienny budżet modelu
limit-none = bez limitu

## What works and what is not set up; a check is named by the last word of its id

checks-title = Sprawdzenie konfiguracji
checks-all-good = Wszystko jest skonfigurowane
checks-problems = Problemy: { $count }
# A service nobody switched on
checks-off = wyłączone
check-bot = Bot na Telegramie
check-database = Baza danych
check-translation = Tłumaczenie
check-lyrics = Wyszukiwanie tekstów
check-disk = Miejsce na dysku
check-backups = Kopie zapasowe
# Copies of the backups in the cloud or on another computer
check-offsite = Kopie poza tym komputerem

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Model językowy
usage-today = Dzisiaj
usage-week = Ten tydzień
usage-month = Ten miesiąc
# How often the language model was asked
usage-calls = Wywołania: { $count }
usage-tokens = Tokeny: { $count }
usage-everyone = Wszyscy
usage-budget = Budżet na dziś: { $spent } z { $budget }
usage-no-prices = Koszt będzie znany, gdy na serwerze są ustawione LLM_PRICE_INPUT i LLM_PRICE_OUTPUT.
usage-by-person = Według osób w tym miesiącu
usage-by-module = Według modułów w tym miesiącu
usage-by-model = Według modeli w tym miesiącu
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Około { $tokens } tokenów

## Long silence at the ends of tracks

silence-at-start = Cisza na początku: { $length }
silence-at-end = Cisza na końcu: { $length }
silence-trim-button = Przytnij
silence-leave-button = Zostaw

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Urządzenia
# Under the title
devices-hint = Gdzie jesteś zalogowany poza Telegramem
# Instead of the list
devices-none = Poza Telegramem nie jesteś nigdzie zalogowany.
# $date: "Jan 10, 2026"
device-last-used = Ostatnio używane: { $date }
# Shows a code that is typed on the new device
device-add-button = Dodaj urządzenie
# Ends the session on a device; also on the page of the browser itself
device-end-button = Wyloguj
# $name: "Firefox on Linux"
device-end-question = Wylogować to urządzenie: { $name }?
# Under the code
device-code-hint = Otwórz Ownify na nowym urządzeniu i wpisz tam ten kod. Działa raz, przez 10 minut. Nie podawaj go nikomu: otwiera twoje konto.
# Signing in on a device
problem-code_invalid = Ten kod jest błędny, zużyty albo za stary. Poproś o nowy.
problem-too_many_devices = Więcej urządzeń się nie zmieści. Najpierw wyloguj jedno z nich.
# HTTPS is the encrypted way to open a site
problem-insecure_address = W przeglądarce można się zalogować tylko przez HTTPS. Otwórz Ownify pod adresem zaczynającym się od https://
problem-telegram_only = To działa tylko w Telegramie
problem-device_not_found = To urządzenie jest już wylogowane
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = To nie przyszło ze strony Ownify. Odśwież stronę i spróbuj ponownie.
# $name: "Firefox on Linux"
device-ended = Wylogowano: { $name }
