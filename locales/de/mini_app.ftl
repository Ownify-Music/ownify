### Bildschirme der Mini App. Reiner Text; ein Tag wie <link>…</link> markiert
### einen Teil, den der Bildschirm in ein Element verwandelt, und bleibt erhalten.

## Fehler

error-unreachable = Ownify antwortet nicht. Bitte versuche es noch einmal.
error-session-expired = Die Sitzung ist abgelaufen. Öffne die App noch einmal in Telegram.
error-unexpected = Etwas ist schiefgelaufen. Bitte versuche es noch einmal.

## Markierungen auf Covern (höchstens zwei kurze Wörter)

cover-hi-res = Hi-Res
cover-lossy = Lossy

## Seite, die es nicht gibt

not-found-title = Seite nicht gefunden
not-found-hint = Dieser Teil der App ist auf dem Server ausgeschaltet, oder der Link ist veraltet.
not-found-home-button = Zur Startseite

## Navigation

nav-home = Start
nav-library = Bibliothek
nav-search = Suche
nav-queue = Aufträge
nav-settings = Einstellungen

nav-more = Mehr

nav-label = Seiten der App
nav-back = Zurück

nav-queue-waiting =
    { $count ->
        [one] { $count } Auftrag wartet auf deine Antwort
       *[other] { $count } Aufträge warten auf deine Antwort
    }

## An mehreren Stellen

open = Öffnen
close = Schließen

more-actions = Weitere Aktionen
remote-actions-button = Mehr
remote-done = Fertig: { $action }
load-more-button = Mehr laden
clear-filters-button = Filter zurücksetzen
select-button = Auswählen
selection-count = Ausgewählt: { $count }
names-more = und { $count } weitere
picker-search = Suchen
picker-nothing = Keine Treffer
search-clear = Suche leeren

setting-default = Standard
setting-reset-button = Auf Standard zurücksetzen

step-of = { $step } von { $count } · { $name }

## Status eines Auftrags, auf einem kleinen Etikett

request-status-queued = Wartet
request-status-importing = Import
request-status-imported = Importiert
request-status-processing_lyrics = Songtexte
request-status-completed = Fertig

request-status-completed_partial = Teilweise
request-status-failed = Fehler
request-status-cancelled = Abgebrochen

## Songtext eines Tracks, auf einem kleinen Etikett

lyrics-chip-translated = Übersetzt
lyrics-chip-translated_low_quality = Teilweise übersetzt

lyrics-chip-untranslated = Nur Original
lyrics-chip-instrumental = Instrumental
lyrics-chip-not_found = Kein Songtext
lyrics-chip-pending = Wartet
lyrics-chip-failed = Fehler

lyrics-synced = synchronisiert

track-not-requested = nicht angefordert

## Songtexte: was man tun kann

lyrics-translate-button =
    { $count ->
        [one] { $count } Track übersetzen
       *[other] { $count } Tracks übersetzen
    }
lyrics-language-title = Übersetzen in
lyrics-retry-button = Songtexte erneut suchen
lyrics-retry-hint = Sucht noch einmal nach fehlenden Songtexten und übersetzt, was noch keine gute Übersetzung hat.
lyrics-replace-title = Korrigierten Songtext ersetzen?
lyrics-edited-chip = Bearbeitet
lyrics-edit-hint = Zum Korrigieren auf eine Zeile tippen
lyrics-line-original = Original
lyrics-line-translation = Übersetzung
lyrics-line-text = Text
lyrics-line-saved = Zeile gespeichert
lyrics-line-conflict = Der Songtext hat sich inzwischen geändert. Die Zeile lautet jetzt:
save-button = Speichern
discard-button = Verwerfen
discard-title = Ohne Speichern schließen?
discard-hint = Der eingegebene Text geht verloren.
lyrics-retranslate-button = Neu übersetzen …
lyrics-retranslate-hint = Übersetzt alle Tracks noch einmal, in eine beliebige Sprache.
lyrics-run-started =
    { $count ->
        [one] Songtext von { $count } Track wird verarbeitet
       *[other] Songtexte von { $count } Tracks werden verarbeitet
    }

## Dateien eines Albums

album-gapless = Ohne Pausen

album-not-continuous = Mit Pausen

## Start

home-greeting = Hallo, { $name }!

stat-artists =
    { $count ->
        [one] Interpret
       *[other] Interpreten
    }
stat-albums =
    { $count ->
        [one] Album
       *[other] Alben
    }
stat-tracks =
    { $count ->
        [one] Track
       *[other] Tracks
    }
home-library-unavailable = Die Zahlen zur Bibliothek sind nicht verfügbar
home-library-unavailable-hint = Navidrome hat nicht geantwortet. Aufträge und Einstellungen funktionieren weiterhin.
home-in-progress = In Arbeit
home-open-queue = Aufträge öffnen
home-weekly-open = Wieder anhören
home-newest = Neueste Alben
home-all-albums = Alle Alben

## Bibliothek

library-title = Bibliothek

library-views = Was angezeigt wird
library-albums = Alben
library-artists = Interpreten
library-empty-title = Deine Bibliothek ist leer
library-empty-hint = Leg Alben in den Musikordner auf dem Server und starte dann einen Scan.
scan-button = Bibliothek scannen
scan-running-button = Scan läuft …
library-scan-added =
    { $count ->
        [one] { $count } neuer Ordner hinzugefügt: Songtexte und Lautstärke folgen.
       *[other] { $count } neue Ordner hinzugefügt: Songtexte und Lautstärke folgen.
    }
library-scan-nothing-new = Nichts Neues im Bibliotheksordner.
library-scan-settling =
    { $count ->
        [one] { $count } Ordner wird noch kopiert: Scanne später noch einmal.
       *[other] { $count } Ordner werden noch kopiert: Scanne später noch einmal.
    }

album-order = Reihenfolge der Alben
album-order-newest = Neueste
album-order-recent = Zuletzt gehört

album-order-frequent = Oft gehört
album-order-random = Zufällig
album-order-by-name = A–Z

genre-filter = Genre
genre-any = Alle Genres

quality-filter = Format
quality-any = Alle Formate
quality-hires = Hi-Res
quality-lossless = Lossless
quality-lossy = Lossy
albums-none-match = Keine passenden Alben
albums-none-played = Noch nichts gehört
albums-none-played-hint = Alben erscheinen hier, wenn der Player gehörte Titel an Navidrome meldet – über dasselbe Konto, das Ownify verwendet.

artists-index = Interpreten nach Buchstaben

## Interpret

artist-in-library = In deiner Bibliothek
artist-empty = Noch nichts von diesem Interpreten
artist-about = Über diesen Interpreten
artist-genres-source = Genres: { $source }
artist-library-chip = In der Bibliothek
show-more-button = Mehr anzeigen
show-less-button = Weniger anzeigen

## Album

album-label = Album
album-disc = CD { $number }
album-lyrics-title = Songtexte
album-lyrics-untranslated =
    { $count ->
        [one] { $count } Track nur mit Originaltext
       *[other] { $count } Tracks nur mit Originaltext
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } Track ohne Songtext
       *[other] { $count } Tracks ohne Songtext
    }
album-lyrics-complete = Hier fehlt nichts.
album-from-request = Aus deinem Auftrag
album-from-scan = Bei einem Scan der Bibliothek gefunden
album-open-request = Auftrag öffnen
delete-album-button = Album löschen …
delete-track-button = Titel löschen …

## Suche

search-field = Bibliothek durchsuchen

search-field-links = Interpret, Album, Song oder Link
search-button = Suchen
search-send-link-button = Link senden
search-too-short = Gib mindestens { $min } Zeichen ein.
search-too-long = Eine Suche darf höchstens { $max } Zeichen lang sein.
search-in-library = In deiner Bibliothek
search-none-in-library = Nichts in deiner Bibliothek.

search-kind-artist = Interpret
search-kind-song = Song
search-empty-title = Bibliothek durchsuchen
search-empty-hint = Finde Interpreten, Alben und Songs, die du schon hast.
search-link-hint = Nach Links wird nicht gesucht: Gib einen Interpreten, ein Album oder einen Song ein.

## Aufträge und Verlauf

queue-views = Welche Aufträge angezeigt werden
queue-active = Aktiv
queue-everyone = Alle
queue-history = Verlauf
queue-empty-title = Gerade läuft nichts
queue-empty-hint = Hier siehst du, was importiert wird und welche Songtexte verarbeitet werden.
queue-everyone-empty = Hier siehst du die Aufträge aller, die den Server nutzen.
queue-somebody = Jemand
queue-recent = Kürzlich fertig
queue-all-history = Gesamter Verlauf
queue-select = Wähle einen Auftrag
history-field = Interpret oder Titel, jede Schrift

history-filter = Status
history-any-status = Jeder Status
history-none-match = Keine passenden Aufträge
history-empty-title = Noch keine Aufträge

## Auftrag

request-kind-album = Album
request-kind-track = Track
request-kind-playlist = Playlist
request-kind-scan = Scan der Bibliothek
request-open-album-button = In der Bibliothek öffnen
share-title = Teilen
share-hint = Nur wer Zugang zu diesem Server hat, kann den Link öffnen.
request-retried = Der Auftrag wurde noch einmal gesendet
request-no-tracks = Die Tracks erscheinen hier, sobald sie in der Bibliothek sind.

## Klang eines Tracks, wie er gemessen wurde

sound-loudness = Lautstärke
sound-track-gain = Track-Gain
sound-album-gain = Album-Gain
sound-peak = Spitzenpegel

sound-padding = Delay / Padding

sound-silence = Stille, ms
sound-not-analyzed = Die Lautstärke ist noch nicht gemessen.
sound-range = Lautheitsumfang
sound-bit-depth = Bittiefe
sound-sample-rate = Abtastrate
sound-bitrate = Bitrate
sound-bits = { $value } Bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbit/s

## A track of the library

track-position = Track { $number }
track-position-disc = Track { $number } · CD { $disc }
track-sound-title = Klang
track-sound-analyzed = Gemessen
track-sound-pending = Messung steht aus
track-sound-unknown = Nicht gemessen
track-sound-pending-hint = Die Datei wird kurz nach ihrer Ankunft gemessen.
track-sound-unknown-hint = Der Bibliotheksscan hat dieses Album noch nicht gefunden.
track-gain-hint = Um so viel ändert ein Player mit ReplayGain die Lautstärke, damit alle Musik gleich laut klingt.
track-lyrics-all = Ganzen Text anzeigen
track-similar-title = Ähnliche Tracks
track-similar-source = Nach Daten von ListenBrainz
track-in-library = In der Bibliothek
track-in-queue = In der Warteschlange

## Einstellungen

settings-group-messages = Benachrichtigungen
notify-lyrics-hint = Wenn etwas fertig ist, das du hier angefordert hast. Aufträge aus dem Chat werden dort immer beantwortet.
notify-scans-hint = Was der regelmäßige Scan gefunden hat, und lange Stille in Titeln
quiet-title = Ruhezeit
quiet-hint = In der Ruhezeit kommen nur Fragen, und zwar ohne Ton. Alles andere kommt morgens in einer Nachricht. Es gilt die Uhrzeit des Servers.
quiet-from = Von
quiet-to = Bis
settings-weekly-hint = Einmal pro Woche eine stumme Nachricht über ein Album, das du vielleicht vergessen hast
settings-group-interface = Oberfläche
settings-interface-language = Sprache der Oberfläche
settings-interface-language-hint = App und Bot

settings-as-in-telegram = Wie in Telegram

settings-machine-translated = maschinell übersetzt
settings-look = Design

theme-system = System
theme-light = Hell
theme-dark = Dunkel
settings-group-lyrics = Songtexte
settings-translate = Übersetzung
settings-translate-hint = Manuell: Songtexte bleiben im Original, bis du auf „Übersetzen“ tippst.
translate-auto = Automatisch
translate-manual = Manuell
settings-lyrics-language = Sprache der Songtexte
settings-lyrics-language-hint = In diese Sprache werden Songtexte übersetzt

glossary-title = Glossar
glossary-about = Wörter eines Künstlers, die immer gleich übersetzt werden
glossary-lead = Diese Begriffe werden für den Künstler immer gleich übersetzt. Alle auf diesem Server teilen sie.
glossary-artist = Künstler
glossary-choose = Künstler auswählen
glossary-terms = Begriffe: { $count }
glossary-empty = Noch keine Begriffe.
glossary-empty-hint = Es lohnt sich, Namen, Orte und wiederkehrende Bilder aufzunehmen.
glossary-add-button = Begriff hinzufügen
glossary-add-line = Ins Glossar
glossary-note = Hinweis (optional)
glossary-note-example = vertrauliche Anrede
glossary-saved = Begriff gespeichert
glossary-affected = Übersetzte Titel, die ihn enthalten: { $count }. Übersetze ihre Alben neu, um ihn anzuwenden.
glossary-hints-title = Unterschiedlich übersetzt
glossary-hints-lead = Diese Zeilen kommen in mehreren Titeln vor. Tippe auf eine, um sie zum Begriff zu machen.
glossary-delete-title = Diesen Begriff löschen?
glossary-delete-hint = Damit erstellte Übersetzungen bleiben, wie sie sind.

storage-area-library = Bibliothek
storage-area-backups = Sicherungen
storage-area-import = Warten auf Import
storage-area-cleanable = Kann frei werden: { $size }
storage-scan = Suche nach neuer Musik
storage-scan-every = alle { $hours } Std.
storage-scan-manual = beim Start und von Hand
storage-clean-button = Bereinigen
storage-clean-title = Speicher bereinigen?
storage-clean-hint = Temporäre Dateien und Reste unterbrochener Arbeit werden entfernt. Die Musik der Bibliothek bleibt.
storage-clean-done = Frei geworden: { $size }

server-settings-title = Servereinstellungen
server-settings-hint = Diese Einstellungen gelten für alle.
server-translate-hint = Aus: Songtexte werden für niemanden übersetzt.
server-group-defaults = Für alle ohne eigene Wahl
server-as-interface = Wie die Oberfläche
server-interface-language-hint = Für alle, deren Telegram eine Sprache hat, die Ownify nicht kennt.
server-group-limits = Limits pro Person
limit-requests-hint = Eine Playlist oder ein Import zählt als einer.
limit-tokens-hint = Ein Lied braucht etwa 2000. Danach bleiben Songtexte unübersetzt.
limit-as-server = Wie für alle: { $value }

settings-group-administration = Verwaltung
people-title = Personen
people-hint = Wer den Bot und die Mini App benutzen darf
people-you-chip = du
people-admin = Administration
people-named = In der Konfiguration des Servers eingetragen
people-use-today = Heute: Aufträge { $requests }, Übersetzungs-Tokens { $tokens }
people-limits-button = Limits
people-limits-title = Limits: { $name }
people-joined = Per Einladung, { $date }
people-unnamed = Nutzer-ID { $id }
people-remove-button = Entfernen
people-remove-title = { $name } den Zugang entziehen?
people-remove-hint = Bot und Mini App antworten innerhalb einer Minute nicht mehr. Musik und Verlauf bleiben.
people-removed = Zugang entzogen: { $name }
invitations-open = Offene Einladungen
invitation-until = Bis { $date }
invitation-made = Erstellt am { $date }
invitation-made-by = Von { $name }, { $date }
invitation-new-button = Neue Einladung
invitation-title = Einladung
invitation-hint = Eine Person kann diesen Link bis zum { $date } benutzen. Er wird nicht noch einmal angezeigt.
invitation-revoked-toast = Der Link funktioniert nicht mehr
link-copy-button = Link kopieren
link-copied = Link kopiert
link-no-bot = Die Adresse des Bots ist noch nicht bekannt: Starte den Bot und öffne die Seite erneut.

settings-lines = Zeilen
lines-translated = Nur Übersetzung
lines-bilingual = Original + Übersetzung
settings-romanized = CJK-Umschrift
settings-romanized-hint = Ergänzt chinesische, japanische und koreanische Zeilen um die Aussprache in lateinischen Buchstaben
settings-group-about = Über die App
about-version = Version
about-modules = Module

about-no-modules = keine
about-changes = Was ist neu
about-changes-button = Änderungen

## Configuration check

checks-again-button = Erneut prüfen
checks-just-now = Gerade erneut geprüft
server-budget-hint = Für den ganzen Server. Ist es aufgebraucht, wird bis zum nächsten Tag nichts übersetzt.

## Import of own files

import-title = Import
import-hint = Eigene Dateien aus einem Ordner auf dem Server
import-intro = Ownify liest Tags und Dateinamen, sortiert die Musik in die Bibliothek ein und ergänzt Songtexte und Cover. Der Ordner auf dem Server:
import-open-files-button = Dateien öffnen
import-originals = Originaldateien
import-originals-keep = Behalten
import-originals-move = Verschieben
import-originals-keep-hint = Sie bleiben im Ordner. Zusammen mit der Bibliothek brauchen sie bis zu doppelt so viel Platz.
import-originals-move-hint = Sie verschwinden aus dem Ordner, sobald sie in der Bibliothek sind. Am besten für große Archive.
import-translate = Songtexte übersetzen
import-translate-hint = Verbraucht Anfragen an das Sprachmodell. Ein Album lässt sich auch später übersetzen.
import-start-button = Importieren
import-check-button = Erst prüfen
import-stop-button = Anhalten
import-checking = Dateien werden geprüft
import-running = Import läuft
import-cancelled = Der Import wurde angehalten. Was schon in der Bibliothek ist, bleibt dort.
import-disk-full = Der Import wurde abgebrochen: Der Speicherplatz ist fast voll.
import-failed = Der Import wurde wegen eines Fehlers abgebrochen.
import-nothing-new = Im Ordner ist nichts Neues.
import-result-check = Nur eine Prüfung: Es wurde nichts verändert
import-result-done = Der letzte Import
import-stat-new = Neu
import-stat-present = Schon vorhanden
import-stat-left = Ausgelassen
import-settling = Dateien, die noch kopiert werden: { $count }. Importiere etwas später noch einmal.
import-recognition-failed = Der Dienst, der Songs am Klang erkennt, hat nicht geantwortet. Manche Dateien blieben vielleicht ohne Namen.
import-left-title = Ausgelassen
import-albums-title = Alben und Titel
import-reason-conflict = Die Bibliothek hat schon eine andere Datei dieses Titels. Wähle aus, was passieren soll, und importiere erneut.
import-reason-unknown = Weder Tags noch Dateiname verraten, welcher Song das ist.
import-reason-unreadable = Die Datei ist beschädigt oder keine Musik.
import-reason-not-replaced = Die Datei in der Bibliothek ließ sich nicht ersetzen.
import-reason-failed = Die Datei ließ sich nicht importieren.
import-decide-skip = Auslassen
import-decide-replace = Ersetzen
import-decide-both = Beide behalten

## Trimming a track, and the page of long silence

trim-title = Kürzen
trim-hint = Behalte nur einen Teil des Titels, zum Beispiel ohne langes Ende.
trim-silence-button = Stille wegschneiden
trim-choose-button = Teil auswählen
trim-start = Anfang
trim-end = Ende
trim-keep = Es bleibt: { $start } – { $end } · { $length }
trim-listen-button = Anhören
trim-listen-end-button = Ende anhören
trim-stop-button = Stopp
trim-question = Titel kürzen?
trim-question-hint = Endgültig weggeschnitten wird: { $length }. Der Songtext verschiebt sich mit.
trim-done = Gekürzt. Der Titel dauert jetzt { $length }
silence-page-title = Lange Stille
silence-page-hint = Titel, die mit langer Stille anfangen oder enden. Abgeschnittenes lässt sich nicht zurückholen.
silence-none = Keine lange Stille
silence-trim-all-button = Alle kürzen
silence-all-question = Alle diese Titel kürzen?
silence-all-hint = Ihre lange Stille wird endgültig weggeschnitten.
silence-all-done = Gekürzte Titel: { $count }
silence-all-failed = Ließen sich nicht kürzen: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Mitsingen
# What there is: times of every word; a copy without the voice
sing-chip-words = Wort für Wort
sing-chip-instrumental = Ohne Gesang
sing-open-button = Karaoke öffnen
sing-remove-words-button = Wortzeiten löschen …
sing-remove-instrumental-button = Instrumental löschen …
sing-remove-words-question = Zeiten der Wörter löschen?
sing-remove-instrumental-question = Version ohne Gesang löschen?
sing-remove-hint = Der Track und sein Text bleiben. Das Gelöschte lässt sich neu erstellen.
sing-removed = Gelöscht
# Instead of the text on the page of singing
sing-no-times = Noch ist nicht bekannt, wann welche Zeile gesungen wird.
# Labels for screen readers
sing-play = Abspielen
sing-pause = Pause
sing-position = Position im Track
# With or without the voice of the singer
sing-version = Gesangsstimme
sing-without-voice = Ohne Gesang
sing-with-voice = Mit Gesang

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Dieses Gerät
# What a device is; also its name when nothing else is known
device-kind-browser = Browser
device-kind-program = Programm
device-kind-android = Android-App
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Um ein Gerät hinzuzufügen, sende /devices an den Ownify-Bot in Telegram.
# $name: "Firefox on Linux"
device-added = Angemeldet: { $name }
# $time: "9:41"
device-code-left = Noch { $time } gültig
device-code-expired = Dieser Code ist abgelaufen.
device-code-new-button = Neuer Code
device-code-copy-button = Code kopieren
device-code-copied = Code kopiert
sign-in-title = Bei Ownify anmelden
# Where the code comes from
sign-in-hint = Sende /devices an den Ownify-Bot in Telegram und wähle „Gerät hinzufügen“: Er zeigt einen Code.
# Above the field for the code
sign-in-code = Code
# Above the field for the name
sign-in-device = Name dieses Geräts
# "Firefox on Linux"
sign-in-device-name = { $browser } unter { $system }
sign-in-button = Anmelden
