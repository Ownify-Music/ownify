### Schermate della Mini App. Testo semplice; un tag come <link>…</link> indica
### la parte che la schermata trasforma in elemento e resta nella traduzione.

## Errori

error-unreachable = Ownify non risponde. Riprova.
error-session-expired = Sessione scaduta. Riapri l'app da Telegram.
error-unexpected = Qualcosa è andato storto. Riprova.

## Etichette sulle copertine (al massimo due parole brevi)

cover-hi-res = Hi-Res
cover-lossy = Lossy

## Pagina che non esiste

not-found-title = Pagina non trovata
not-found-hint = Questa parte dell'app è disattivata sul server oppure il link è vecchio.
not-found-home-button = Vai alla home

## Navigazione

nav-home = Home
nav-library = Libreria
nav-search = Cerca
nav-queue = Coda
nav-settings = Impostazioni

nav-more = Altro

nav-label = Pagine dell'app
nav-back = Indietro

nav-queue-waiting =
    { $count ->
        [one] { $count } richiesta aspetta la tua risposta
       *[other] { $count } richieste aspettano la tua risposta
    }

## In più punti

open = Apri
close = Chiudi

more-actions = Altre azioni
remote-actions-button = Altro
remote-done = Fatto: { $action }
load-more-button = Carica altro
clear-filters-button = Azzera i filtri
select-button = Seleziona
selection-count = Selezionati: { $count }
names-more = e altri { $count }
picker-search = Cerca
picker-nothing = Nessuna corrispondenza
search-clear = Cancella la ricerca

setting-default = predefinito
setting-reset-button = Ripristina predefinito

step-of = { $step } di { $count } · { $name }

## Stato di una richiesta, su una piccola etichetta

request-status-queued = In coda
request-status-importing = Importazione
request-status-imported = Importata
request-status-processing_lyrics = Testi
request-status-completed = Completata

request-status-completed_partial = Parziale
request-status-failed = Non riuscita
request-status-cancelled = Annullata

## Testo di un brano, su una piccola etichetta

lyrics-chip-translated = Tradotto
lyrics-chip-translated_low_quality = Tradotto in parte

lyrics-chip-untranslated = Solo originale
lyrics-chip-instrumental = Strumentale
lyrics-chip-not_found = Senza testo
lyrics-chip-pending = In attesa
lyrics-chip-failed = Errore

lyrics-synced = sincronizzato

track-not-requested = non richiesto

## Testi: cosa si può fare

lyrics-translate-button =
    { $count ->
        [one] Traduci { $count } brano
       *[other] Traduci { $count } brani
    }
lyrics-language-title = Traduci in
lyrics-retry-button = Riprova con i testi
lyrics-retry-hint = Cerca di nuovo i testi non trovati e traduce ciò che non ha ancora una buona traduzione.
lyrics-replace-title = Sostituire il testo corretto?
lyrics-edited-chip = Modificato
lyrics-edit-hint = Tocca una riga per correggerla
lyrics-line-original = Originale
lyrics-line-translation = Traduzione
lyrics-line-text = Testo
lyrics-line-saved = Riga salvata
lyrics-line-conflict = Nel frattempo il testo è cambiato. Ora la riga è:
save-button = Salva
discard-button = Scarta
discard-title = Uscire senza salvare?
discard-hint = Il testo inserito andrà perso.
lyrics-retranslate-button = Ritraduci…
lyrics-retranslate-hint = Traduce di nuovo tutti i brani, in qualsiasi lingua.
lyrics-run-started =
    { $count ->
        [one] Elaborazione del testo di { $count } brano
       *[other] Elaborazione dei testi di { $count } brani
    }

## File di un album

album-gapless = Album senza pause

album-not-continuous = Con pause

## Home

home-greeting = Ciao, { $name }!

stat-artists =
    { $count ->
        [one] artista
       *[other] artisti
    }
stat-albums =
    { $count ->
        [one] album
       *[other] album
    }
stat-tracks =
    { $count ->
        [one] brano
       *[other] brani
    }
home-library-unavailable = Le statistiche della libreria non sono disponibili
home-library-unavailable-hint = Navidrome non ha risposto. Le richieste e le impostazioni funzionano comunque.
home-in-progress = In corso
home-open-queue = Apri la coda
home-weekly-open = Riascoltalo
home-newest = Album più recenti
home-all-albums = Tutti gli album

## Libreria

library-title = Libreria

library-views = Cosa mostrare
library-albums = Album
library-artists = Artisti
library-empty-title = La tua libreria è vuota
library-empty-hint = Metti gli album nella cartella della musica sul server, poi avvia la scansione.
scan-button = Scansiona libreria
scan-running-button = Scansione…
library-scan-added =
    { $count ->
        [one] { $count } nuova cartella aggiunta: ora tocca ai testi e al volume.
       *[other] { $count } nuove cartelle aggiunte: ora tocca ai testi e al volume.
    }
library-scan-nothing-new = Niente di nuovo nella cartella della libreria.
library-scan-settling =
    { $count ->
        [one] { $count } cartella è ancora in fase di copia: ripeti la scansione più tardi.
       *[other] { $count } cartelle sono ancora in fase di copia: ripeti la scansione più tardi.
    }

album-order = Ordine degli album
album-order-newest = Più recenti
album-order-recent = Ultimi ascoltati

album-order-frequent = Più ascoltati
album-order-random = Casuale
album-order-by-name = A–Z

genre-filter = Genere
genre-any = Tutti i generi

quality-filter = Formato
quality-any = Tutti i formati
quality-hires = Hi-Res
quality-lossless = Lossless
quality-lossy = Lossy
albums-none-match = Nessun album trovato
albums-none-played = Non hai ancora ascoltato nulla
albums-none-played-hint = Gli album compaiono qui quando il player comunica gli ascolti a Navidrome, con lo stesso account usato da Ownify.

artists-index = Artisti per lettera

## Artista

artist-in-library = Nella tua libreria
artist-empty = Ancora niente di questo artista
artist-about = Informazioni sull’artista
artist-genres-source = Generi: { $source }
artist-library-chip = Nella libreria
show-more-button = Mostra altro
show-less-button = Mostra meno

## Album

album-label = Album
album-disc = Disco { $number }
album-lyrics-title = Testi
album-lyrics-untranslated =
    { $count ->
        [one] { $count } brano ha solo il testo originale
       *[other] { $count } brani hanno solo il testo originale
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } brano senza testo
       *[other] { $count } brani senza testo
    }
album-lyrics-complete = Qui non manca niente.
album-from-request = Dalla tua richiesta
album-from-scan = Trovato con una scansione della libreria
album-open-request = Apri la richiesta
delete-album-button = Elimina album…
delete-track-button = Elimina brano…

## Ricerca

search-field = Cerca nella tua libreria

search-field-links = Artista, album, canzone o link
search-button = Cerca
search-send-link-button = Invia link
search-too-short = Scrivi almeno { $min } caratteri.
search-too-long = La ricerca può avere al massimo { $max } caratteri.
search-in-library = Nella tua libreria
search-none-in-library = Niente nella tua libreria.

search-kind-artist = Artista
search-kind-song = Canzone
search-empty-title = Cerca nella tua libreria
search-empty-hint = Trova artisti, album e canzoni che hai già.
search-link-hint = I link non si cercano: scrivi un artista, un album o una canzone.

## Coda e cronologia

queue-views = Richieste da mostrare
queue-active = Attive
queue-everyone = Tutti
queue-history = Cronologia
queue-empty-title = Niente in corso
queue-empty-hint = Qui compaiono le importazioni e le elaborazioni dei testi.
queue-everyone-empty = Qui compaiono le richieste di chi usa questo server.
queue-somebody = Qualcuno
queue-recent = Finite da poco
queue-all-history = Tutta la cronologia
queue-select = Scegli una richiesta
history-field = Artista o titolo, in qualsiasi alfabeto

history-filter = Stato
history-any-status = Tutti gli stati
history-none-match = Nessuna richiesta trovata
history-empty-title = Ancora nessuna richiesta

## Richiesta

request-kind-album = Album
request-kind-track = Brano
request-kind-playlist = Playlist
request-kind-scan = Scansione della libreria
request-open-album-button = Apri nella libreria
share-title = Condividi
share-hint = Solo chi ha accesso a questo server può aprire il link.
request-retried = La richiesta è stata inviata di nuovo
request-no-tracks = I brani compaiono qui quando sono nella libreria.

## Suono di un brano, come è stato misurato

sound-loudness = Volume
sound-track-gain = Guadagno del brano
sound-album-gain = Guadagno dell'album
sound-peak = Picco

sound-padding = Ritardo / riempimento

sound-silence = Silenzio, ms
sound-not-analyzed = Il volume non è ancora stato misurato.
sound-range = Intervallo di volume
sound-bit-depth = Profondità di bit
sound-sample-rate = Frequenza di campionamento
sound-bitrate = Bitrate
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = Traccia { $number }
track-position-disc = Traccia { $number } · disco { $disc }
track-sound-title = Suono
track-sound-analyzed = Analizzato
track-sound-pending = Analisi in attesa
track-sound-unknown = Non analizzato
track-sound-pending-hint = Il file viene analizzato poco dopo il suo arrivo.
track-sound-unknown-hint = La scansione della libreria non ha ancora trovato questo album.
track-gain-hint = Un lettore con ReplayGain alza o abbassa il volume di questo valore, così tutta la musica suona con la stessa intensità.
track-lyrics-all = Mostra tutto il testo
track-similar-title = Brani simili
track-similar-source = In base ai dati di ListenBrainz
track-in-library = In libreria
track-in-queue = In coda

## Impostazioni

settings-group-messages = Notifiche
notify-lyrics-hint = Quando è pronto ciò che hai richiesto qui. Alle richieste dalla chat il bot risponde sempre.
notify-scans-hint = Cosa ha trovato la scansione periodica e i lunghi silenzi nei brani
quiet-title = Ore di silenzio
quiet-hint = Nelle ore di silenzio arrivano solo le domande, senza suono. Il resto arriva in un unico messaggio al mattino. L’ora è quella del server.
quiet-from = Dalle
quiet-to = Alle
settings-weekly-hint = Una volta alla settimana, un messaggio silenzioso su un album che forse hai dimenticato
settings-group-interface = Interfaccia
settings-interface-language = Lingua dell'interfaccia
settings-interface-language-hint = L'app e il bot

settings-as-in-telegram = Come in Telegram

settings-machine-translated = traduzione automatica
settings-look = Tema

theme-system = Sistema
theme-light = Chiaro
theme-dark = Scuro
settings-group-lyrics = Testi
settings-translate = Traduzione
settings-translate-hint = Manuale: i testi restano in lingua originale finché non tocchi «Traduci».
translate-auto = Automatica
translate-manual = Manuale
settings-lyrics-language = Lingua dei testi
settings-lyrics-language-hint = I testi vengono tradotti in questa lingua

glossary-title = Glossario
glossary-about = Parole di un artista tradotte sempre allo stesso modo
glossary-lead = Questi termini sono sempre tradotti allo stesso modo per l’artista. Sono condivisi da tutti su questo server.
glossary-artist = Artista
glossary-choose = Scegli un artista
glossary-terms = Termini: { $count }
glossary-empty = Ancora nessun termine.
glossary-empty-hint = Vale la pena aggiungere nomi, luoghi e immagini ricorrenti.
glossary-add-button = Aggiungi termine
glossary-add-line = Al glossario
glossary-note = Nota (facoltativa)
glossary-note-example = tono confidenziale
glossary-saved = Termine salvato
glossary-affected = Brani tradotti che lo contengono: { $count }. Ritraduci i loro album per applicarlo.
glossary-hints-title = Tradotto in modi diversi
glossary-hints-lead = Queste righe compaiono in più brani. Toccane una per farne un termine.
glossary-delete-title = Eliminare questo termine?
glossary-delete-hint = Le traduzioni fatte con esso restano come sono.

storage-area-library = Libreria
storage-area-backups = Backup
storage-area-import = In attesa di importazione
storage-area-cleanable = Si può liberare: { $size }
storage-scan = Ricerca di nuova musica
storage-scan-every = ogni { $hours } h
storage-scan-manual = all’avvio e a mano
storage-clean-button = Pulisci
storage-clean-title = Pulire il disco?
storage-clean-hint = Vengono rimossi i file temporanei e i resti dei lavori interrotti. La musica della libreria resta.
storage-clean-done = Liberati: { $size }

server-settings-title = Impostazioni del server
server-settings-hint = Queste impostazioni valgono per tutti.
server-translate-hint = Disattivata: i testi non vengono tradotti a nessuno.
server-group-defaults = Per chi non ha scelto
server-as-interface = Come l’interfaccia
server-interface-language-hint = Per chi usa Telegram in una lingua che Ownify non ha.
server-group-limits = Limiti a persona
limit-requests-hint = Una playlist o un’importazione vale come una.
limit-tokens-hint = Una canzone ne usa circa 2000. Poi i testi restano senza traduzione.
limit-as-server = Come per tutti: { $value }

settings-group-administration = Amministrazione
people-title = Persone
people-hint = Chi può usare il bot e la Mini App
people-you-chip = tu
people-admin = Amministratore
people-named = Indicato nella configurazione del server
people-use-today = Oggi: richieste { $requests }, token di traduzione { $tokens }
people-limits-button = Limiti
people-limits-title = Limiti: { $name }
people-joined = Su invito, { $date }
people-unnamed = Utente { $id }
people-remove-button = Rimuovi
people-remove-title = Togliere l’accesso a { $name }?
people-remove-hint = Il bot e la Mini App smetteranno di rispondere entro un minuto. La musica e la cronologia restano.
people-removed = Accesso tolto: { $name }
invitations-open = Inviti aperti
invitation-until = Fino al { $date }
invitation-made = Creato il { $date }
invitation-made-by = Di { $name }, { $date }
invitation-new-button = Nuovo invito
invitation-title = Invito
invitation-hint = Una persona può usare questo link fino al { $date }. Non verrà mostrato di nuovo.
invitation-revoked-toast = Il link non funziona più
link-copy-button = Copia link
link-copied = Link copiato
link-no-bot = L’indirizzo del bot non è ancora noto: avvia il bot e riapri la pagina.

settings-lines = Righe
lines-translated = Solo traduzione
lines-bilingual = Originale + traduzione
settings-romanized = Romanizza CJK
settings-romanized-hint = Aggiunge la lettura in caratteri latini alle righe in cinese, giapponese e coreano
settings-group-about = Informazioni
about-version = Versione
about-modules = Moduli

about-no-modules = nessuno
about-changes = Novità
about-changes-button = Elenco modifiche

## Configuration check

checks-again-button = Controlla di nuovo
checks-just-now = Controllato proprio ora
server-budget-hint = Per tutto il server. Quando è esaurito, non si traduce nulla fino al giorno dopo.

## Import of own files

import-title = Importazione
import-hint = I tuoi file da una cartella del server
import-intro = Ownify legge i tag e i nomi dei file, li sistema nella libreria e aggiunge testi e copertine. La cartella sul server:
import-open-files-button = Apri i file
import-originals = File originali
import-originals-keep = Conserva
import-originals-move = Sposta
import-originals-keep-hint = Restano nella cartella. Insieme alla libreria possono occupare il doppio dello spazio.
import-originals-move-hint = Lasciano la cartella appena sono nella libreria. Ideale per un archivio grande.
import-translate = Traduci i testi
import-translate-hint = Consuma richieste al modello linguistico. Puoi tradurre un album anche più tardi.
import-start-button = Importa
import-check-button = Prima controlla
import-stop-button = Ferma
import-checking = Esame dei file
import-running = Importazione in corso
import-cancelled = L'importazione è stata fermata. Ciò che è già nella libreria ci resta.
import-disk-full = L'importazione si è interrotta: il disco è quasi pieno.
import-failed = L'importazione si è interrotta per un errore.
import-nothing-new = Niente di nuovo nella cartella.
import-result-check = Solo un controllo: non è cambiato nulla
import-result-done = L'ultima importazione
import-stat-new = Nuovi
import-stat-present = Già presenti
import-stat-left = Esclusi
import-settling = File ancora in copia: { $count }. Ripeti l'importazione tra poco.
import-recognition-failed = Il servizio che riconosce i brani dal suono non ha risposto. Alcuni file potrebbero essere rimasti senza nome.
import-left-title = Esclusi
import-albums-title = Album e brani
import-reason-conflict = La libreria ha già un altro file di questo brano. Scegli cosa fare e ripeti l'importazione.
import-reason-unknown = Né i tag né il nome dicono che brano è.
import-reason-unreadable = Il file è danneggiato o non è musica.
import-reason-not-replaced = Non è stato possibile sostituire il file della libreria.
import-reason-failed = Non è stato possibile importare il file.
import-decide-skip = Salta
import-decide-replace = Sostituisci
import-decide-both = Tieni entrambi

## Trimming a track, and the page of long silence

trim-title = Taglio
trim-hint = Tieni solo una parte del brano, per esempio senza un lungo finale.
trim-silence-button = Taglia il silenzio
trim-choose-button = Scegli una parte
trim-start = Inizio
trim-end = Fine
trim-keep = Resta: { $start } – { $end } · { $length }
trim-listen-button = Ascolta
trim-listen-end-button = Ascolta la fine
trim-stop-button = Ferma
trim-question = Tagliare il brano?
trim-question-hint = Verrà tagliato per sempre: { $length }. Il testo si sposta con la musica.
trim-done = Fatto. Ora il brano dura { $length }
silence-page-title = Silenzi lunghi
silence-page-hint = Brani che iniziano o finiscono con un lungo silenzio. Ciò che viene tagliato non si può recuperare.
silence-none = Nessun silenzio lungo
silence-trim-all-button = Taglia tutti
silence-all-question = Tagliare tutti questi brani?
silence-all-hint = Il loro lungo silenzio verrà tagliato per sempre.
silence-all-done = Brani tagliati: { $count }
silence-all-failed = Non è stato possibile tagliare: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Canta anche tu
# What there is: times of every word; a copy without the voice
sing-chip-words = Parola per parola
sing-chip-instrumental = Senza voce
sing-open-button = Apri il karaoke
sing-remove-words-button = Elimina i tempi…
sing-remove-instrumental-button = Elimina la strumentale…
sing-remove-words-question = Eliminare i tempi delle parole?
sing-remove-instrumental-question = Eliminare la versione senza voce?
sing-remove-hint = Il brano e il suo testo restano. Ciò che elimini si può ricreare.
sing-removed = Eliminato
# Instead of the text on the page of singing
sing-no-times = Non si sa ancora quando viene cantata ogni riga.
# Labels for screen readers
sing-play = Riproduci
sing-pause = Pausa
sing-position = Posizione nel brano
# With or without the voice of the singer
sing-version = Voce del cantante
sing-without-voice = Senza voce
sing-with-voice = Con la voce

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Questo dispositivo
# What a device is; also its name when nothing else is known
device-kind-browser = Browser
device-kind-program = Programma
device-kind-android = App per Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Per aggiungere un dispositivo, invia /devices al bot di Ownify in Telegram.
# $name: "Firefox on Linux"
device-added = Dispositivo connesso: { $name }
# $time: "9:41"
device-code-left = Valido ancora per { $time }
device-code-expired = Questo codice è scaduto.
device-code-new-button = Nuovo codice
device-code-copy-button = Copia codice
device-code-copied = Codice copiato
sign-in-title = Accedi a Ownify
# Where the code comes from
sign-in-hint = Invia /devices al bot di Ownify in Telegram e scegli «Aggiungi dispositivo»: ti mostra un codice.
# Above the field for the code
sign-in-code = Codice
# Above the field for the name
sign-in-device = Nome di questo dispositivo
# "Firefox on Linux"
sign-in-device-name = { $browser } su { $system }
sign-in-button = Accedi
