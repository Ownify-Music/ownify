### Texte, die Bot und Mini App gemeinsam nutzen. Reiner Text ohne Markup.

retry = Erneut versuchen
unknown = Unbekannt
artist-albums =
    { $count ->
        [one] { $count } Album in der Bibliothek
       *[other] { $count } Alben in der Bibliothek
    }
artist-similar = Ähnliche Interpreten
album-count =
    { $count ->
        [one] { $count } Album
       *[other] { $count } Alben
    }
track-count =
    { $count ->
        [one] { $count } Track
       *[other] { $count } Tracks
    }
artist-count =
    { $count ->
        [one] { $count } Interpret
       *[other] { $count } Interpreten
    }
stats-lyrics = Songtexte: { $translated } übersetzt, { $synced } synchronisiert
stats-size = { $size } auf der Festplatte
weekly-title = Album der Woche
notify-lyrics = Aufträge aus der Mini App
notify-scans = Bibliotheks-Scans

## Probleme: warum etwas abgelehnt wurde oder fehlgeschlagen ist. Das Ende der
## id ist der Code des Backends.

problem-auth_invalid = Der Zugriff wurde nicht bestätigt. Öffne die Mini App noch einmal in Telegram. Wenn das nicht hilft, prüfe die Einstellungen des Servers.
problem-user_not_allowed = Du hast keinen Zugriff auf Ownify
problem-not_owner = Das gehört einem anderen Nutzer
problem-admin_only = Das darf nur die Administration
problem-invitation_invalid = Diese Einladung gilt nicht mehr. Bitte um eine neue.
problem-nothing_shared = Dieser Link führt ins Leere: Vielleicht wurde die Musik gelöscht.
problem-user_not_found = Diese Person hat keinen Zugang mehr
problem-not_removable = Diese Person steht in der Konfigurationsdatei des Servers
problem-request_not_found = Diesen Auftrag gibt es nicht
problem-track_not_found = Diesen Track gibt es in diesem Auftrag nicht
problem-lyrics_not_found = Für diesen Track ist kein Songtext gespeichert
problem-lyrics_changed = Der Songtext hat sich inzwischen geändert
problem-lyrics_busy = Am Songtext dieses Titels wird gerade gearbeitet
problem-invalid_line = Dieser Text kann nicht in einer Zeile des Songtexts stehen
problem-lyrics_edited = Dieser Songtext wurde von Hand korrigiert
problem-lyrics_not_written = Die Songtext-Datei kann nicht geschrieben werden
problem-invalid_range = Mindestens 5 Sekunden des Titels müssen bleiben, und etwas muss wegfallen
problem-track_changed = Der Titel hat sich inzwischen geändert. Sieh ihn dir noch einmal an.
problem-trim_failed = Der Titel ließ sich nicht kürzen. Die Datei ist unverändert.
problem-invalid_term = Das kann kein Glossareintrag sein
problem-glossary_full = Für diesen Künstler gibt es bereits die Höchstzahl an Begriffen
problem-term_not_found = Diesen Begriff gibt es nicht mehr
problem-library_item_not_found = Das ist nicht in der Bibliothek
problem-artist_not_found = Diesen Interpreten gibt es nicht
problem-invalid_request = Etwas an der Anfrage stimmt nicht: Prüfe sie und versuche es noch einmal
problem-invalid_setting = Dieser Wert ist nicht erlaubt
problem-already_running =
    { $what ->
        [lyrics] Die Songtexte werden schon verarbeitet: Warte, bis das fertig ist
        [audio] Die Lautstärke wird schon analysiert
        [request] Derselbe Auftrag läuft bereits
        [scan] Ein Scan der Bibliothek läuft schon: Der Bericht kommt gleich
       *[other] Das läuft bereits
    }
problem-wrong_state = Der Auftrag läuft noch: Warte, bis er fertig ist
problem-not_retryable = Nur fehlgeschlagene Aufträge lassen sich wiederholen
problem-album_busy = Ein Auftrag arbeitet noch an diesen Dateien: Warte, bis er fertig ist
problem-cleanup_running = Die Bereinigung läuft bereits
problem-not_registered = Ownify kennt diese Dateien noch nicht. Scanne die Bibliothek und versuch es noch einmal
problem-no_tracks = Von diesem Auftrag sind keine Tracks in der Bibliothek
problem-up_to_date = Die Songtexte sind schon aktuell
problem-translation_disabled = Die Übersetzung ist auf diesem Server deaktiviert
problem-weekly_album_disabled = Das Album der Woche ist auf diesem Server deaktiviert
problem-rate_limited =
    { $seconds ->
        [one] Zu viele Anfragen: Versuche es in { $seconds } Sekunde noch einmal
       *[other] Zu viele Anfragen: Versuche es in { $seconds } Sekunden noch einmal
    }
problem-daily_limit = Dein Tageslimit für Aufträge ist erreicht: { $limit }. Versuche es morgen wieder.
problem-active_limit = Gleichzeitig laufende Aufträge: höchstens { $limit }. Warte, bis einer fertig ist.
problem-translation_limit = Dein Übersetzungslimit für heute ist erreicht. Versuche es morgen wieder.
problem-navidrome_unavailable = Die Musikbibliothek (Navidrome) antwortet nicht. Versuche es später noch einmal.
problem-not_ready = Ownify ist noch nicht bereit. Versuche es in einer Minute noch einmal.
problem-extension_unavailable = Dieses Modul antwortet nicht. Versuche es später noch einmal.
problem-extension_refused = Das Modul kann das gerade nicht tun
problem-extension_timeout = Das Modul hat zu lange gebraucht, das Warten wurde beendet. Versuche es noch einmal.
problem-extension_failed = Das Modul konnte die Aufgabe nicht abschließen. Einzelheiten stehen in seinem Protokoll.
problem-extension_not_permitted = Das Modul darf das nicht tun
problem-llm_unavailable = Auf diesem Server ist kein Sprachmodell eingerichtet
problem-llm_limit_reached = Das Tageslimit des Sprachmodells ist aufgebraucht. Versuche es morgen noch einmal.
problem-translation_paused = Das Budget des Modells für heute ist aufgebraucht: Bis morgen wird nichts übersetzt
problem-no_answer = Keine Antwort
problem-database_not_writable = In die Datenbank kann nicht geschrieben werden: Prüfe den Datenträger und seine Rechte
problem-navidrome_no_login = Keine Anmeldung gesetzt: NAVIDROME_USER und NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome nimmt die Anmeldung aus den Einstellungen nicht an
problem-llm_no_key = Kein Schlüssel gesetzt, daher wird nichts übersetzt: LLM_API_KEY
problem-llm_key_rejected = Das Sprachmodell nimmt den Schlüssel nicht an: Prüfe LLM_API_KEY
problem-llm_no_answer = Das Sprachmodell antwortet nicht
problem-budget_without_prices = Ohne Preise wirkt das Budget nicht: Setze LLM_PRICE_INPUT und LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Keiner der Songtextdienste antwortet
problem-disk_low = Der Speicherplatz wird knapp
problem-backup_missing = Aus den letzten zwei Tagen gibt es keine Sicherung
problem-backup_unreadable = Die letzte Sicherung ließ sich nicht lesen. Erstelle eine neue und prüfe den Datenträger.
problem-offsite_no_answer = Der Dienst, der die Kopien verschickt, antwortet nicht
problem-offsite_failed = Die letzte Kopie konnte nicht verschickt werden. Details stehen im Serverprotokoll.
problem-unexpected = Etwas ist schiefgelaufen. Details stehen im Serverprotokoll.
problem-unknown = Das hat nicht geklappt: { $detail }

## Aus der Bibliothek löschen

delete-button = Löschen
cancel-button = Abbrechen
invitation-share = Hier ist dein Zugang zu meiner Musikbibliothek. Öffne den Link und tippe auf Start.
share-button = Teilen
revoke-button = Zurückziehen
deletion-title = Aus der Bibliothek löschen?
deletion-tracks = Titel: { $count }
deletion-frees = Macht { $size } frei
deletion-shared = { $size } bleiben belegt: dieselben Dateien werden in einem anderen Ordner gebraucht
deletion-unknown = Titel, die bleiben, weil Ownify ihre Dateien nicht kennt: { $count }
deletion-others = Auch jemand anderes hat das angefragt: Es verschwindet für beide
deletion-final = Die Dateien werden samt Songtexten von der Festplatte gelöscht. Das lässt sich nicht rückgängig machen.
deletion-done = Gelöschte Titel: { $count } · { $size } frei geworden
deletion-failed = Nicht gelöscht werden konnten: { $titles }
deletion-mark = Aus der Bibliothek gelöscht
lyrics-replace-question = Dieser Songtext wurde von Hand korrigiert. Eine neue Suche ersetzt ihn, die Korrekturen gehen verloren.
lyrics-replace-button = Ersetzen
lyrics-edited-left = Von Hand korrigiert, unverändert: { $count }
storage-title = Speicher
storage-free = { $free } von { $total } frei
disk-low-title = Der Speicherplatz wird knapp

## Limits einer Person

limit-requests = Aufträge pro Tag
limit-active = Aufträge gleichzeitig
limit-tokens = Übersetzungs-Tokens pro Tag
limit-budget = Modellbudget pro Tag
limit-none = kein Limit

## What works and what is not set up; a check is named by the last word of its id

checks-title = Konfigurationsprüfung
checks-all-good = Alles ist eingerichtet
checks-problems = Probleme: { $count }
# A service nobody switched on
checks-off = aus
check-bot = Telegram-Bot
check-database = Datenbank
check-translation = Übersetzung
check-lyrics = Songtextsuche
check-disk = Speicherplatz
check-backups = Sicherungen
# Copies of the backups in the cloud or on another computer
check-offsite = Kopien außerhalb dieses Computers

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Sprachmodell
usage-today = Heute
usage-week = Diese Woche
usage-month = Dieser Monat
# How often the language model was asked
usage-calls = Aufrufe: { $count }
usage-tokens = Tokens: { $count }
usage-everyone = Alle
usage-budget = Budget für heute: { $spent } von { $budget }
usage-no-prices = Die Kosten sind bekannt, sobald LLM_PRICE_INPUT und LLM_PRICE_OUTPUT auf dem Server gesetzt sind.
usage-by-person = Nach Person in diesem Monat
usage-by-module = Nach Modul in diesem Monat
usage-by-model = Nach Modell in diesem Monat
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Etwa { $tokens } Tokens

## Long silence at the ends of tracks

silence-at-start = Stille am Anfang: { $length }
silence-at-end = Stille am Ende: { $length }
silence-trim-button = Kürzen
silence-leave-button = Behalten

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Geräte
# Under the title
devices-hint = Wo du außerhalb von Telegram angemeldet bist
# Instead of the list
devices-none = Außerhalb von Telegram bist du nirgends angemeldet.
# $date: "Jan 10, 2026"
device-last-used = Zuletzt benutzt: { $date }
# Shows a code that is typed on the new device
device-add-button = Gerät hinzufügen
# Ends the session on a device; also on the page of the browser itself
device-end-button = Abmelden
# $name: "Firefox on Linux"
device-end-question = Auf diesem Gerät abmelden: { $name }?
# Under the code
device-code-hint = Öffne Ownify auf dem neuen Gerät und gib dort diesen Code ein. Er gilt einmal, 10 Minuten lang. Gib ihn niemandem: Er öffnet dein Konto.
# Signing in on a device
problem-code_invalid = Dieser Code ist falsch, schon benutzt oder zu alt. Hol dir einen neuen.
problem-too_many_devices = Mehr Geräte sind nicht möglich. Melde dich zuerst auf einem davon ab.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Im Browser geht die Anmeldung nur über HTTPS. Öffne Ownify über die Adresse, die mit https:// beginnt
problem-telegram_only = Das geht nur in Telegram
problem-device_not_found = Dieses Gerät ist schon abgemeldet
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Das kam nicht von einer Seite von Ownify. Lade die Seite neu und versuche es noch einmal.
# $name: "Firefox on Linux"
device-ended = Abgemeldet: { $name }
