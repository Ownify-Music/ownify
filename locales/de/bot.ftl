### Nachrichten des Telegram-Bots. Telegram-HTML: nur <b>, <i> und <code>;
### "<", ">" und "&" außerhalb des Markups werden &lt; &gt; &amp; geschrieben

bot-description =
    🎵 Ownify kümmert sich um deine eigene Musikbibliothek: synchronisierte Songtexte mit Übersetzung, gleichmäßige Lautstärke und eine bequeme Bibliothek in der Mini App.

    Ein privater Bot: Er antwortet nur Personen, die der Besitzer freigegeben hat.
bot-short-description = Deine Musikbibliothek: synchronisierte Songtexte, Übersetzung, gleichmäßige Lautstärke.

start-text =
    🎵 <b>Willkommen bei Ownify!</b>

    Ownify kümmert sich um deine Musikbibliothek: synchronisierte Songtexte samt Übersetzung, gleichmäßige Lautstärke und eine bequeme Bibliothek in der Mini App.

help-text =
    📖 <b>Befehle:</b>
    /start – Begrüßung
    /help – diese Hilfe
    /library – die Bibliothek in der Mini App öffnen
    /artist <code>Name</code> – über einen Interpreten
    /status – Status deines letzten Auftrags
    /status <code>id</code> – Status eines bestimmten Auftrags
    /history – deine Aufträge; <code>/history kino</code> sucht darin
    /queue – was gerade für alle läuft
    /retranslate <code>id</code> [force] [lang:xx] – die Songtexte eines Auftrags neu verarbeiten
    /lyrics <code>id</code> <code>track</code> – den Songtext eines Tracks anzeigen
    /retrylyrics <code>id</code> <code>track</code> – einen einzelnen Track neu übersetzen
    /scan – neue Ordner der Bibliothek hinzufügen
    /stats – die Bibliothek in Zahlen
    /coverage – wie viel der Bibliothek Songtexte hat
    /cost – was das Sprachmodell kostet
    /settings – deine Einstellungen für Übersetzung, Sprache und Design
    /devices – Browser und Programme, in denen du angemeldet bist

    🎶 So kommt Musik dazu: Leg sie in den Bibliotheksordner und sende /scan (oder warte auf den nächsten Scan).

invitation-accepted = 👋 Du hast jetzt Zugang.
invitation-known = Du hast schon Zugang: Der Link funktioniert noch für jemand anderen.
invitation-text =
    🔗 <b>Einladung</b>

    { $link }

    Eine Person kann diesen Link bis zum { $date } benutzen. Er wird nicht noch einmal angezeigt.
invitation-revoked = 🔗 Die Einladung ist zurückgezogen: Der Link funktioniert nicht mehr.
help-invite = 🔗 /invite – ein Link, der einer weiteren Person Zugang gibt (du verwaltest diesen Server)
help-doctor = 🩺 /doctor – was funktioniert und was nicht eingerichtet ist

## Antworten, die jeder Befehl geben kann

unknown-message = 🤔 Diese Nachricht verstehe ich nicht. Das kann ich: /help
backend-down = 🛠 Der Server ist nicht erreichbar. Bitte versuche es später noch einmal.
unexpected-error = 💥 Unerwarteter Fehler. Er wurde protokolliert.
invalid-selection-alert = Ungültige Auswahl
something-wrong-alert = Etwas ist schiefgelaufen
button-expired-alert = Dieser Button funktioniert nicht mehr
unknown-error = Unbekannter Fehler
list-separator = { ", " }
and-more = … und { $count } weitere

## Befehlsmenü in Telegram

start-command = Begrüßung
help-command = Hilfe und Schreibweise der Befehle
library-command = Bibliothek in der Mini App öffnen
artist-command = &lt;Name&gt; – über einen Interpreten
status-command = [id] – Status des Auftrags (ohne id: des letzten)
history-command = Deine letzten Aufträge
queue-command = Was gerade für alle läuft
scan-command = Neue Ordner der Bibliothek hinzufügen
stats-command = Statistik der Bibliothek
coverage-command = Wie viel der Bibliothek Songtexte hat
cost-command = Was das Sprachmodell kostet
doctor-command = Was funktioniert und was nicht eingerichtet ist
retranslate-command = &lt;id&gt; [force] [lang:code] – Songtexte neu verarbeiten
lyrics-command = &lt;id&gt; &lt;track&gt; – Songtext eines Tracks anzeigen
retrylyrics-command = &lt;id&gt; &lt;track&gt; – einen Track neu übersetzen
settings-command = Übersetzung, Sprache, Design

## Die Mini App

library-menu-button = 📚 Bibliothek
library-open = 📚 Deine Bibliothek in der Mini App. Tippe unten, um sie zu öffnen.
library-open-button = 📚 Bibliothek öffnen
library-not-configured = 🛠 Die Mini App ist nicht eingerichtet. Setze MINI_APP_URL in der .env des Servers.

## Interpret: /artist

artist-button = 🎤 Über den Interpreten
artist-looking-up = 🎤 Infos zum Interpreten werden gesucht …
artist-unknown = Über diesen Interpreten ist noch nichts bekannt.
artist-open-button = 📚 In Bibliothek öffnen
remote-open-button = 📱 Öffnen
remote-more-button = 🧩 Mehr
remote-started-alert = 🧩 Gestartet. Das Ergebnis kommt als Nachricht.
remote-settings-text = Tippe auf einen Wert, um ihn zu ändern.
artist-usage-name = Name

## Statistik der Bibliothek: /stats

stats-title = 📚 Deine Bibliothek
stats-catalog-down = ⚠️ Navidrome hat nicht geantwortet: vorerst keine Alben und Genres
weekly-hint = Vielleicht mal wieder reinhören?
night-title = 🌙 <b>Während der Ruhezeit</b>

clearcache-title = 🧹 Was der Server sich merkt
clearcache-lyrics-hint = Songtexte aus dem Internet. Ohne sie fragt die nächste Suche die Songtextdienste erneut.
clearcache-translations-hint = Fertige Übersetzungen. Ohne sie kosten dieselben Songs erneut Geld.
clearcache-lyrics-button = Songtexte leeren
clearcache-translations-button = Übersetzungen leeren
clearcache-done =
    🧹 { $count ->
        [one] { $count } Eintrag gelöscht
       *[other] { $count } Einträge gelöscht
    }

## Scan der Bibliothek

scan-started = 🔎 Ich scanne die Bibliothek … Was ich finde, melde ich dir.
scan-nothing-new = 📚 Scan der Bibliothek: nichts Neues.
scan-added =
    { $count ->
        [one] 📚 Scan der Bibliothek: { $count } neuer Ordner hinzugefügt.
       *[other] 📚 Scan der Bibliothek: { $count } neue Ordner hinzugefügt.
    }
scan-single-track = Einzelner Track
scan-next = 🔎 Songtexte und Lautstärke folgen für jeden Ordner.
scan-settling =
    { $count ->
        [one] ⏳ { $count } Ordner wird noch kopiert – der nächste Scan fügt ihn hinzu.
       *[other] ⏳ { $count } Ordner werden noch kopiert – der nächste Scan fügt sie hinzu.
    }
scan-finished =
    { $count ->
        [one] ✅ Scan der Bibliothek abgeschlossen: { $count } Ordner fertig, mit Songtexten und Lautstärke.
       *[other] ✅ Scan der Bibliothek abgeschlossen: { $count } Ordner fertig, mit Songtexten und Lautstärke.
    }
scan-failed = ⚠️ Davon fehlgeschlagen: { $count } – siehe /history.
inbox-title = 📥 Import abgeschlossen
inbox-nothing-new = 📥 Import abgeschlossen: nichts Neues
inbox-tracks = Neue Titel: { $count }
inbox-present = Schon in der Bibliothek: { $count }
inbox-left = ⚠️ Ausgelassen: { $count }. Die Gründe stehen in der Mini App.
inbox-stopped-cancelled = ⏹ Der Import wurde angehalten.
inbox-stopped-disk-full = ⚠️ Der Import wurde abgebrochen: Der Speicherplatz ist fast voll.
inbox-stopped-failed = ⚠️ Der Import wurde wegen eines Fehlers abgebrochen.

## Aufträge: /status und /history

status-queued = In der Warteschlange
status-queued-emoji = ⏳
status-importing = Wird importiert
status-importing-emoji = 📚
status-imported = Importiert, Songtexte werden verarbeitet
status-imported-emoji = 📥
status-processing_lyrics = Songtexte werden verarbeitet
status-processing_lyrics-emoji = 📝
status-completed = Fertig
status-completed-emoji = ✅
status-completed_partial = Teilweise fertig
status-completed_partial-emoji = ✅
status-failed = Fehlgeschlagen
status-failed-emoji = ❌
status-cancelled = Abgebrochen
status-cancelled-emoji = 🚫
request-status = ℹ️ Status: { $status }
request-status-usage = So geht’s: <code>/status</code> – dein letzter Auftrag, <code>/status &lt;Auftrags-ID&gt;</code> – der Auftrag mit dieser ID (32 Zeichen, steht auf der Karte des Auftrags).
no-requests = 📭 Du hast noch keine Aufträge.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Nichts gefunden.
history-page = Seite { $page } von { $pages }
queue-title = ⏳ <b>Läuft gerade für alle</b>
queue-empty = ✅ Gerade läuft nichts.
queue-percent = { $percent } %
queue-own = 👤 du
queue-more = … und { $count } weitere

## Shared links

shared-gone = Zurzeit nicht in der Bibliothek.
shared-request-button = ➕ Anfordern
shared-requested = ⏳ Auftrag angenommen.
retry-button = 🔁 Erneut versuchen
retry-started = 🔁 Neuer Versuch …
status-delete-button = 🗑 Aus der Bibliothek löschen
deletion-ask-again = Diese Frage ist alt: Bitte prüf sie noch einmal
request-failed = ❌ Auftrag fehlgeschlagen bei <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Lossy-Format: { $format }
lossy-format-unknown = ⚠️ Lossy-Format

## Songtext eines Tracks: was daraus geworden ist

lyrics-status-pending = wartet
lyrics-status-not_found = kein Songtext gefunden
lyrics-status-translated = übersetzt
lyrics-status-translated_low_quality = teilweise übersetzt
lyrics-status-failed = fehlgeschlagen
lyrics-status-instrumental = instrumental
lyrics-status-untranslated = nicht übersetzt

## Verarbeitung der Songtexte

lyrics-started =
    { $count ->
        [one] 🔎 Songtexte werden gesucht und übersetzt: <b>{ $artist } – { $title }</b> <i>({ $count } Track)</i>
       *[other] 🔎 Songtexte werden gesucht und übersetzt: <b>{ $artist } – { $title }</b> <i>({ $count } Tracks)</i>
    }
retranslation-complete = 🔄 Neu übersetzt.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } – { $title }</b>: { $count } Track gespeichert ({ $details })
       *[other] ✅ <b>{ $artist } – { $title }</b>: { $count } Tracks gespeichert ({ $details })
    }
lyrics-kind-synced = synchronisierte Songtexte
lyrics-kind-plain = nicht synchronisierte Songtexte
lyrics-kind-mixed = { $synced } synchronisiert, { $plain } nicht synchronisiert
lyrics-count-instrumental = { $count } instrumental
lyrics-count-translated = { $count } übersetzt
lyrics-all-translated = übersetzt
lyrics-problems = ⚠️ { $not_found } ohne Songtext, { $failed } fehlgeschlagen
lyrics-problems-partial = ⚠️ { $not_found } ohne Songtext, { $failed } fehlgeschlagen, { $partial } teilweise übersetzt
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ { $count } Track des Albums fehlt
       *[other] ⚠️ { $count } Tracks des Albums fehlen
    }
lyrics-untranslated = 🌐 { $count } nicht übersetzt – Originaltext gespeichert
translate-tracks-button =
    { $count ->
        [one] 🌐 Übersetzen ({ $count } Track)
       *[other] 🌐 Übersetzen ({ $count } Tracks)
    }
lyrics-track-retried =
    🔄 Track { $number } neu verarbeitet: { $status }
    <b>{ $artist } – { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    So geht’s: { $usage }

    Beispiel: { $example }
command-usage-examples =
    So geht’s: { $usage }

    Beispiele:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Status: { $status } · Sprache: { $language }
lyrics-unknown = unbekannt
lyrics-truncated = ⋯ gekürzt
lyrics-retry-started = 🔄 Track { $number } von <code>{ $id }</code> wird neu übersetzt. Ich melde mich, wenn es fertig ist.
retranslate-started =
    { $count ->
        [one] 🔄 Neue Übersetzung für <code>{ $id }</code> gestartet: { $count } Track in der Warteschlange ({ $skipped } schon aktuell). Ich melde mich, wenn es fertig ist.
       *[other] 🔄 Neue Übersetzung für <code>{ $id }</code> gestartet: { $count } Tracks in der Warteschlange ({ $skipped } schon aktuell). Ich melde mich, wenn es fertig ist.
    }
choose-language = 🌐 Wähle die Sprache der Übersetzung:
retranslate-all-button = ⚡ Alles neu übersetzen

## /settings

settings-title = ⚙️ <b>Einstellungen</b>
settings-default-mark = <i>Standard</i>
settings-translation =
    { $value ->
        [manual] 🌐 Übersetzung: manuell (Button „🌐 Übersetzen“)
        [off] 🌐 Übersetzung: aus
       *[auto] 🌐 Übersetzung: automatisch
    }
settings-translation-locked = 🌐 Übersetzung: aus – { $reason }
settings-language = 🗣 Sprache: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Songtexte: Original + Übersetzung
       *[translated] 📝 Songtexte: nur Übersetzung
    }
settings-romanize =
    { $value ->
        [on] 🈁 CJK-Umschrift: an
       *[off] 🈁 CJK-Umschrift: aus
    }
settings-quiet = 🌙 Ruhezeit: { $hours }
settings-quiet-off = aus
settings-interface = 🌍 Oberfläche: { $language }
settings-interface-follows = <i>wie in Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Design der Mini App: hell
        [dark] 🎨 Design der Mini App: dunkel
       *[system] 🎨 Design der Mini App: wie auf dem Gerät
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Manuell übersetzen
       *[auto] 🌐 Automatisch übersetzen
    }
settings-language-button = 🗣 Sprache
settings-mode-button = 📝 Songtexte
settings-messages-button = 🔔 Nachrichten
settings-romanize-button =
    { $target ->
        [on] 🈁 CJK-Umschrift: an
       *[off] 🈁 CJK-Umschrift: aus
    }
settings-interface-button = 🌍 Oberfläche
settings-interface-telegram-button = Wie in Telegram
settings-default-button = ↩️ Standard
settings-back-button = ‹ Zurück
settings-saved-alert = ✅ Gespeichert
settings-language-menu =
    🗣 <b>Sprache der Übersetzung</b>
    Wähle unten eine aus oder sende <code>/settings language xx</code> mit einem beliebigen zweistelligen Code.
settings-language-usage = So geht’s: <code>/settings language xx</code> – ein zweistelliger Sprachcode, z. B. <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Songtexte</b>
    Nur die Übersetzung oder die Originalzeile mit Übersetzung?
settings-mode-translated-button = Nur Übersetzung
settings-mode-bilingual-button = Original + Übersetzung
settings-messages-menu =
    🔔 <b>Nachrichten</b>
    Tippen schaltet eine Art ein oder aus. Fragen und Fehler kommen immer.

    🌙 In der Ruhezeit kommen nur Fragen, und zwar ohne Ton. Alles andere kommt morgens in einer Nachricht. Es gilt die Uhrzeit des Servers.
settings-interface-menu =
    🌍 <b>Oberfläche</b>
    Die Sprache von Bot und Mini App und das Design der Mini App.
settings-interface-machine = * maschinell übersetzt: Manches kann seltsam klingen
settings-theme-system-button = 📱 Wie auf dem Gerät
settings-theme-light-button = ☀️ Hell
settings-theme-dark-button = 🌙 Dunkel
server-button = 🛠 Server
server-title =
    🛠 <b>Server</b>
    Diese Einstellungen gelten für alle.
server-translation =
    { $value ->
        [on] 🌐 Übersetzung: an
       *[off] 🌐 Übersetzung: aus
    }
server-translation-button =
    { $target ->
        [on] 🌐 Übersetzung einschalten
       *[off] 🌐 Übersetzung ausschalten
    }
server-defaults-title = Solange jemand nichts selbst gewählt hat:
server-language-as-interface = wie die Oberfläche
server-language-menu =
    🗣 <b>Sprache der Übersetzung</b>
    Für alle, die keine gewählt haben.
server-interface-menu =
    🌍 <b>Oberfläche</b>
    Für alle, deren Telegram eine Sprache hat, die Ownify nicht kennt.
server-limits-button = 🚦 Limits
server-limits-menu =
    🚦 <b>Limits</b>
    Für alle außer Administratoren.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Für den ganzen Server:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Songtexte der Bibliothek</b>
coverage-synced = Synchronisiert
# Lyrics without a time for the lines
coverage-plain = Nicht synchronisiert
coverage-instrumental = Instrumental
coverage-missing = Ohne Songtext
coverage-translated = Übersetzt
# Above the names of the lyrics services
coverage-providers = Woher sie kommen
coverage-empty = Es gibt noch keine Tracks zum Zählen.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>{ $percent } % des heutigen Budgets für das Sprachmodell sind verbraucht</b>: { $spent } von { $budget }
budget-spent = 💸 <b>Das heutige Budget für das Sprachmodell ist aufgebraucht</b>: { $spent } von { $budget }. Neue Songtexte bleiben bis morgen im Original.
service-degraded = 🔴 <b>{ $name }</b> funktioniert nicht
service-recovered = 🟢 <b>{ $name }</b> funktioniert wieder
service-was-down = Ausgefallen: { $minutes } Min.

## Long silence was found

silence-title = Lange Stille
silence-question = Wegschneiden? Die Musik bleibt unverändert, aber das Abgeschnittene ist endgültig weg.
silence-working = Wird gekürzt …
silence-trimmed = Gekürzt: { $length } weniger Stille
silence-failed = Ließ sich nicht kürzen: { $titles }
silence-left = Die Stille bleibt. Danach wird nicht noch einmal gefragt.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Wo du außerhalb von Telegram angemeldet bist
# Answer in a group
devices-private = 🔐 Geräte zeige ich nur im privaten Chat.
# Above the code
device-code-title = Code für ein neues Gerät
# Of the server, or of the new device: "192.0.2.1"
device-address = Adresse: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Der Code, der hier stand, gilt nicht mehr. Ein neuer: /devices
device-signed-in = Anmeldung auf einem neuen Gerät
# Signs the new device out
device-not-me-button = Das war ich nicht
# To an administrator. $count is at least 100
device-codes-guessed = Jemand probiert Anmeldecodes aus: { $count } falsche in wenigen Minuten. Erraten lässt sich so keiner, aber wenn es weitergeht, sieh nach, wer deinen Server anfragt.
