### Parole mostrate sia dal bot sia dalla Mini App. Testo semplice, senza markup.

retry = Riprova
unknown = Sconosciuto
artist-albums =
    { $count ->
        [one] { $count } album nella libreria
       *[other] { $count } album nella libreria
    }
artist-similar = Artisti simili
album-count =
    { $count ->
        [one] { $count } album
       *[other] { $count } album
    }
track-count =
    { $count ->
        [one] { $count } brano
       *[other] { $count } brani
    }
artist-count =
    { $count ->
        [one] { $count } artista
       *[other] { $count } artisti
    }
stats-lyrics = Testi: { $translated } tradotti, { $synced } sincronizzati
stats-size = { $size } su disco
weekly-title = Album della settimana
notify-lyrics = Richieste dalla Mini App
notify-scans = Scansioni della libreria

## Problemi: perché qualcosa è stato rifiutato o non è riuscito. La fine
## dell'id è il codice del backend.

problem-auth_invalid = Accesso non confermato. Riapri la Mini App da Telegram; se non basta, controlla la configurazione del server.
problem-user_not_allowed = Non hai accesso a Ownify
problem-not_owner = Questo appartiene a un altro utente
problem-admin_only = Può farlo solo un amministratore
problem-invitation_invalid = Questo invito non è più valido. Chiedine uno nuovo.
problem-nothing_shared = Questo link non porta a nulla: forse la musica è stata eliminata.
problem-user_not_found = Questa persona non ha più accesso
problem-not_removable = Questa persona è indicata nel file di configurazione del server
problem-request_not_found = Questa richiesta non esiste
problem-track_not_found = In questa richiesta non c'è questo brano
problem-lyrics_not_found = Non c'è nessun testo salvato per questo brano
problem-lyrics_changed = Nel frattempo il testo è cambiato
problem-lyrics_busy = Il testo di questo brano è in lavorazione
problem-invalid_line = Questo testo non può stare in una riga del testo
problem-lyrics_edited = Questo testo è stato corretto a mano
problem-lyrics_not_written = Impossibile scrivere il file del testo
problem-invalid_range = Devono restare almeno 5 secondi del brano e qualcosa va tolto
problem-track_changed = Nel frattempo il brano è cambiato. Dagli un’altra occhiata.
problem-trim_failed = Non è stato possibile tagliare il brano. Il file è rimasto com’era.
problem-invalid_term = Questo non può essere un termine del glossario
problem-glossary_full = Questo artista ha già il numero massimo di termini
problem-term_not_found = Questo termine non esiste più
problem-library_item_not_found = Questo non è nella libreria
problem-artist_not_found = Questo artista non esiste
problem-invalid_request = C'è qualcosa di sbagliato nella richiesta: controllala e riprova
problem-invalid_setting = Questo valore non è consentito
problem-already_running =
    { $what ->
        [lyrics] I testi sono già in elaborazione: aspetta che finisca
        [audio] L'analisi del volume è già in corso
        [request] Una richiesta uguale è già in corso
        [scan] La scansione della libreria è già in corso: il risultato arriva a breve
       *[other] È già in corso
    }
problem-wrong_state = La richiesta è ancora in corso: aspetta che finisca
problem-not_retryable = Si può ripetere solo una richiesta non riuscita
problem-album_busy = Una richiesta sta ancora lavorando su questi file: aspetta che finisca
problem-cleanup_running = La pulizia è già in corso
problem-not_registered = Ownify non conosce ancora questi file. Scansiona la libreria e riprova
problem-no_tracks = Questa richiesta non ha brani nella libreria
problem-up_to_date = I testi sono già aggiornati
problem-translation_disabled = La traduzione è disattivata su questo server
problem-weekly_album_disabled = L’album della settimana è disattivato su questo server
problem-rate_limited =
    { $seconds ->
        [one] Troppe richieste: riprova tra { $seconds } secondo
       *[other] Troppe richieste: riprova tra { $seconds } secondi
    }
problem-daily_limit = Hai raggiunto il limite giornaliero di richieste: { $limit }. Riprova domani.
problem-active_limit = Richieste in corso insieme: al massimo { $limit }. Aspetta che una finisca.
problem-translation_limit = Hai raggiunto il limite di traduzione di oggi. Riprova domani.
problem-navidrome_unavailable = La libreria musicale (Navidrome) non risponde. Riprova più tardi.
problem-not_ready = Ownify non è ancora pronto. Riprova tra un minuto.
problem-extension_unavailable = Questo modulo non risponde. Riprova più tardi.
problem-extension_refused = Il modulo non può farlo adesso
problem-extension_timeout = Il modulo ha impiegato troppo tempo e l’attesa è stata interrotta. Riprova.
problem-extension_failed = Il modulo non è riuscito a finire. I dettagli sono nel suo registro.
problem-extension_not_permitted = Il modulo non è autorizzato a farlo
problem-llm_unavailable = Su questo server non è configurato alcun modello linguistico
problem-llm_limit_reached = Il limite giornaliero del modello linguistico è esaurito. Riprova domani.
problem-translation_paused = Il budget del modello per oggi è esaurito: fino a domani non si traduce nulla
problem-no_answer = Non risponde
problem-database_not_writable = Impossibile scrivere nel database: controlla il disco e i permessi
problem-navidrome_no_login = Nessun accesso impostato: NAVIDROME_USER e NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome non accetta l’accesso delle impostazioni
problem-llm_no_key = Nessuna chiave impostata, quindi non si traduce nulla: LLM_API_KEY
problem-llm_key_rejected = Il modello linguistico non accetta la chiave: controlla LLM_API_KEY
problem-llm_no_answer = Il modello linguistico non risponde
problem-budget_without_prices = Senza prezzi il budget non ha effetto: imposta LLM_PRICE_INPUT e LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Nessun servizio di testi risponde
problem-disk_low = Il disco è quasi pieno
problem-backup_missing = Nessun backup negli ultimi due giorni
problem-backup_unreadable = L’ultimo backup non è leggibile. Fanne uno nuovo e controlla il disco.
problem-offsite_no_answer = Il servizio che invia le copie non risponde
problem-offsite_failed = L’ultima copia non è stata inviata. I dettagli sono nel log del server.
problem-unexpected = Qualcosa è andato storto. I dettagli sono nel log del server.
problem-unknown = Non ha funzionato: { $detail }

## Eliminare dalla libreria

delete-button = Elimina
cancel-button = Annulla
invitation-share = Ecco l’accesso alla mia libreria musicale. Apri il link e premi Avvia.
share-button = Condividi
revoke-button = Revoca
deletion-title = Eliminare dalla libreria?
deletion-tracks = Brani: { $count }
deletion-frees = Libera { $size }
deletion-shared = { $size } restano occupati: gli stessi file servono in un'altra cartella
deletion-unknown = Brani che restano perché Ownify non conosce i loro file: { $count }
deletion-others = Lo ha richiesto anche un altro utente: sparisce per entrambi
deletion-final = I file vengono eliminati dal disco insieme ai testi. Non si può annullare.
deletion-done = Brani eliminati: { $count } · liberati { $size }
deletion-failed = Impossibile eliminare: { $titles }
deletion-mark = Eliminato dalla libreria
lyrics-replace-question = Questo testo è stato corretto a mano. Una nuova ricerca lo sostituisce e le correzioni vanno perse.
lyrics-replace-button = Sostituisci
lyrics-edited-left = Corretti a mano, lasciati così: { $count }
storage-title = Archiviazione
storage-free = { $free } liberi su { $total }
disk-low-title = Lo spazio su disco sta finendo

## Limiti di una persona

limit-requests = Richieste al giorno
limit-active = Richieste insieme
limit-tokens = Token di traduzione al giorno
limit-budget = Budget giornaliero del modello
limit-none = nessun limite

## What works and what is not set up; a check is named by the last word of its id

checks-title = Controllo della configurazione
checks-all-good = Tutto è configurato
checks-problems = Problemi: { $count }
# A service nobody switched on
checks-off = disattivato
check-bot = Bot di Telegram
check-database = Database
check-translation = Traduzione
check-lyrics = Ricerca dei testi
check-disk = Spazio su disco
check-backups = Backup
# Copies of the backups in the cloud or on another computer
check-offsite = Copie fuori da questo computer

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Modello linguistico
usage-today = Oggi
usage-week = Questa settimana
usage-month = Questo mese
# How often the language model was asked
usage-calls = Chiamate: { $count }
usage-tokens = Token: { $count }
usage-everyone = Tutti
usage-budget = Budget di oggi: { $spent } su { $budget }
usage-no-prices = Il costo si conosce quando LLM_PRICE_INPUT e LLM_PRICE_OUTPUT sono impostati sul server.
usage-by-person = Per persona questo mese
usage-by-module = Per modulo questo mese
usage-by-model = Per modello questo mese
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Circa { $tokens } token

## Long silence at the ends of tracks

silence-at-start = Silenzio all’inizio: { $length }
silence-at-end = Silenzio alla fine: { $length }
silence-trim-button = Taglia
silence-leave-button = Lascia

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Dispositivi
# Under the title
devices-hint = Dove hai effettuato l’accesso fuori da Telegram
# Instead of the list
devices-none = Non hai effettuato l’accesso da nessuna parte fuori da Telegram.
# $date: "Jan 10, 2026"
device-last-used = Ultimo uso: { $date }
# Shows a code that is typed on the new device
device-add-button = Aggiungi dispositivo
# Ends the session on a device; also on the page of the browser itself
device-end-button = Disconnetti
# $name: "Firefox on Linux"
device-end-question = Disconnettere questo dispositivo: { $name }?
# Under the code
device-code-hint = Apri Ownify sul nuovo dispositivo e scrivi lì questo codice. Funziona una volta, entro 10 minuti. Non darlo a nessuno: apre il tuo account.
# Signing in on a device
problem-code_invalid = Questo codice è sbagliato, già usato o scaduto. Chiedine uno nuovo.
problem-too_many_devices = Hai già il massimo dei dispositivi. Prima disconnettine uno.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Nel browser si accede solo tramite HTTPS. Apri Ownify dal suo indirizzo che inizia con https://
problem-telegram_only = Funziona solo in Telegram
problem-device_not_found = Questo dispositivo è già disconnesso
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Questo non arriva da una pagina di Ownify. Ricarica la pagina e riprova.
# $name: "Firefox on Linux"
device-ended = Dispositivo disconnesso: { $name }
