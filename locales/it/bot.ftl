### Messaggi del bot di Telegram. HTML di Telegram: solo <b>, <i> e <code>;
### i segni "<", ">" e "&" fuori dal markup si scrivono &lt; &gt; &amp;

bot-description =
    🎵 Ownify si prende cura della tua libreria musicale: testi sincronizzati con traduzione, volume uniforme e una comoda libreria nella Mini App.

    È un bot privato: risponde solo a chi ha ricevuto l'accesso dal proprietario.
bot-short-description = La tua libreria musicale: testi sincronizzati, traduzione, volume uniforme.

start-text =
    🎵 <b>Ti diamo il benvenuto in Ownify!</b>

    Ownify si prende cura della tua libreria musicale: testi sincronizzati e la loro traduzione, volume uniforme, una comoda libreria nella Mini App.

help-text =
    📖 <b>Comandi:</b>
    /start — messaggio di benvenuto
    /help — questa guida
    /library — apri la libreria nella Mini App
    /artist <code>nome</code> — informazioni su un artista
    /status — stato della tua ultima richiesta
    /status <code>id</code> — stato di una richiesta specifica
    /history — le tue richieste; <code>/history kino</code> ne trova una
    /queue — cosa è in corso per tutti
    /retranslate <code>id</code> [force] [lang:xx] — rielabora i testi di una richiesta
    /lyrics <code>id</code> <code>brano</code> — mostra il testo di un brano
    /retrylyrics <code>id</code> <code>brano</code> — ritraduci un solo brano
    /scan — aggiungi le nuove cartelle della libreria
    /stats — la libreria in numeri
    /coverage — quanta parte della libreria ha i testi
    /cost — quanto costa il modello linguistico
    /settings — le tue impostazioni di traduzione, lingua e tema
    /devices — browser e programmi in cui hai effettuato l’accesso

    🎶 Per aggiungere musica, mettila nella cartella della libreria e invia /scan (o aspetta la prossima scansione).

invitation-accepted = 👋 Ora hai accesso.
invitation-known = Hai già accesso: il link vale ancora per qualcun altro.
invitation-text =
    🔗 <b>Invito</b>

    { $link }

    Una persona può usare questo link fino al { $date }. Non verrà mostrato di nuovo.
invitation-revoked = 🔗 Invito revocato: il link non funziona più.
help-invite = 🔗 /invite: un link che dà accesso a un’altra persona (sei amministratore)
help-doctor = 🩺 /doctor — che cosa funziona e che cosa manca

## Risposte che può dare qualsiasi comando

unknown-message = 🤔 Non capisco questo messaggio. Ecco cosa so fare: /help
backend-down = 🛠 Il server non è disponibile. Riprova più tardi.
unexpected-error = 💥 Errore imprevisto. È stato registrato nel log.
invalid-selection-alert = Selezione non valida
something-wrong-alert = Qualcosa è andato storto
button-expired-alert = Questo pulsante non funziona più
unknown-error = Errore sconosciuto
list-separator = { ", " }
and-more = …e altri { $count }

## Menu dei comandi in Telegram

start-command = Messaggio di benvenuto
help-command = Guida e sintassi dei comandi
library-command = Apri la libreria nella Mini App
artist-command = &lt;nome&gt; — informazioni su un artista
status-command = [id] — stato della richiesta (senza id: l'ultima)
history-command = Le tue richieste recenti
queue-command = Cosa è in corso per tutti
scan-command = Aggiungi le nuove cartelle della libreria
stats-command = Statistiche della libreria
coverage-command = Quanta parte della libreria ha i testi
cost-command = Quanto costa il modello linguistico
doctor-command = Che cosa funziona e che cosa manca
retranslate-command = &lt;id&gt; [force] [lang:xx] — rielabora i testi
lyrics-command = &lt;id&gt; &lt;brano&gt; — mostra il testo di un brano
retrylyrics-command = &lt;id&gt; &lt;brano&gt; — ritraduci un brano
settings-command = Traduzione, lingua, tema

## La Mini App

library-menu-button = 📚 Libreria
library-open = 📚 La tua libreria, a colpo d'occhio. Tocca qui sotto per aprire la Mini App.
library-open-button = 📚 Apri la libreria
library-not-configured = 🛠 La Mini App non è configurata. Imposta MINI_APP_URL nel file .env del server.

## Artista: /artist

artist-button = 🎤 Informazioni sull’artista
artist-looking-up = 🎤 Cerco informazioni sull’artista…
artist-unknown = Di questo artista non si sa ancora nulla.
artist-open-button = 📚 Apri nella libreria
remote-open-button = 📱 Apri
remote-more-button = 🧩 Altro
remote-started-alert = 🧩 Avviato. Il risultato arriverà in un messaggio.
remote-settings-text = Tocca un valore per cambiarlo.
artist-usage-name = nome

## Statistiche della libreria: /stats

stats-title = 📚 La tua libreria
stats-catalog-down = ⚠️ Navidrome non ha risposto: per ora niente album e generi
weekly-hint = E se lo ascoltassi?
night-title = 🌙 <b>Durante le ore di silenzio</b>

clearcache-title = 🧹 Cosa ricorda il server
clearcache-lyrics-hint = I testi trovati su internet. Senza di essi, la prossima ricerca interrogherà di nuovo i servizi di testi.
clearcache-translations-hint = Le traduzioni già fatte. Senza di esse, gli stessi brani si pagheranno di nuovo.
clearcache-lyrics-button = Svuota testi
clearcache-translations-button = Svuota traduzioni
clearcache-done =
    🧹 { $count ->
        [one] { $count } voce eliminata
        [many] { $count } di voci eliminate
       *[other] { $count } voci eliminate
    }

## Scansione della libreria

scan-started = 🔎 Scansione della libreria in corso… Ti dirò cosa trovo.
scan-nothing-new = 📚 Scansione della libreria: niente di nuovo.
scan-added =
    { $count ->
        [one] 📚 Scansione della libreria: { $count } nuova cartella aggiunta.
       *[other] 📚 Scansione della libreria: { $count } nuove cartelle aggiunte.
    }
scan-single-track = Brano singolo
scan-next = 🔎 Ora tocca ai testi e al volume di ognuna.
scan-settling =
    { $count ->
        [one] ⏳ { $count } cartella è ancora in fase di copia: sarà aggiunta alla prossima scansione.
       *[other] ⏳ { $count } cartelle sono ancora in fase di copia: saranno aggiunte alla prossima scansione.
    }
scan-finished =
    { $count ->
        [one] ✅ Scansione della libreria completata: { $count } cartella pronta, con testi e volume elaborati.
       *[other] ✅ Scansione della libreria completata: { $count } cartelle pronte, con testi e volume elaborati.
    }
scan-failed = ⚠️ Non riuscite: { $count }. Vedi /history.
inbox-title = 📥 Importazione terminata
inbox-nothing-new = 📥 Importazione terminata: niente di nuovo
inbox-tracks = Nuovi brani: { $count }
inbox-present = Già nella libreria: { $count }
inbox-left = ⚠️ Esclusi: { $count }. La Mini App spiega perché.
inbox-stopped-cancelled = ⏹ L'importazione è stata fermata.
inbox-stopped-disk-full = ⚠️ L'importazione si è interrotta: il disco è quasi pieno.
inbox-stopped-failed = ⚠️ L'importazione si è interrotta per un errore.

## Richieste: /status e /history

status-queued = In coda
status-queued-emoji = ⏳
status-importing = Importazione in corso
status-importing-emoji = 📚
status-imported = Importata, testi in elaborazione
status-imported-emoji = 📥
status-processing_lyrics = Testi in elaborazione
status-processing_lyrics-emoji = 📝
status-completed = Completata
status-completed-emoji = ✅
status-completed_partial = Completata in parte
status-completed_partial-emoji = ✅
status-failed = Non riuscita
status-failed-emoji = ❌
status-cancelled = Annullata
status-cancelled-emoji = 🚫
request-status = ℹ️ Stato: { $status }
request-status-usage = Uso: <code>/status</code> — la tua ultima richiesta, oppure <code>/status &lt;id della richiesta&gt;</code> — l'identificativo di 32 caratteri che trovi nella scheda della richiesta.
no-requests = 📭 Non hai ancora richieste.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Nessun risultato.
history-page = Pagina { $page } di { $pages }
queue-title = ⏳ <b>In corso per tutti</b>
queue-empty = ✅ Al momento non c’è niente in corso.
queue-percent = { $percent }%
queue-own = 👤 tu
queue-more = … e altre { $count }

## Shared links

shared-gone = Al momento non è nella libreria.
shared-request-button = ➕ Richiedi
shared-requested = ⏳ Richiesta accettata.
retry-button = 🔁 Riprova
retry-started = 🔁 Nuovo tentativo in corso…
status-delete-button = 🗑 Elimina dalla libreria
deletion-ask-again = Questa domanda è vecchia: ricontrolla
request-failed = ❌ Richiesta non riuscita in <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Formato lossy: { $format }
lossy-format-unknown = ⚠️ Formato lossy

## Testo di un brano: com'è andata

lyrics-status-pending = in attesa
lyrics-status-not_found = testo non trovato
lyrics-status-translated = tradotto
lyrics-status-translated_low_quality = tradotto in parte
lyrics-status-failed = errore
lyrics-status-instrumental = strumentale
lyrics-status-untranslated = non tradotto

## Elaborazione dei testi

lyrics-started =
    { $count ->
        [one] 🔎 Ricerca e traduzione dei testi: <b>{ $artist } — { $title }</b> <i>({ $count } brano)</i>
       *[other] 🔎 Ricerca e traduzione dei testi: <b>{ $artist } — { $title }</b> <i>({ $count } brani)</i>
    }
retranslation-complete = 🔄 La nuova traduzione è pronta.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: { $count } brano salvato ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } brani salvati ({ $details })
    }
lyrics-kind-synced = testo sincronizzato
lyrics-kind-plain = testo non sincronizzato
lyrics-kind-mixed = { $synced } con testo sincronizzato, { $plain } con testo non sincronizzato
lyrics-count-instrumental =
    { $count ->
        [one] { $count } strumentale
       *[other] { $count } strumentali
    }
lyrics-count-translated = { $count } con traduzione
lyrics-all-translated = con traduzione
lyrics-problems = ⚠️ { $not_found } senza testo, { $failed } con errori
lyrics-problems-partial = ⚠️ { $not_found } senza testo, { $failed } con errori, { $partial } con traduzione parziale
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ Manca { $count } brano dell'album
       *[other] ⚠️ Mancano { $count } brani dell'album
    }
lyrics-untranslated = 🌐 { $count } senza traduzione: salvato il testo originale
translate-tracks-button =
    { $count ->
        [one] 🌐 Traduci ({ $count } brano)
       *[other] 🌐 Traduci ({ $count } brani)
    }
lyrics-track-retried =
    🔄 Brano { $number } ritradotto: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Uso: { $usage }

    Esempio: { $example }
command-usage-examples =
    Uso: { $usage }

    Esempi:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Stato: { $status } · Lingua: { $language }
lyrics-unknown = non disponibile
lyrics-truncated = ⋯ testo troncato
lyrics-retry-started = 🔄 Ritraduco il brano { $number } di <code>{ $id }</code>. Ti avviso quando è pronto.
retranslate-started =
    { $count ->
        [one] 🔄 Nuova traduzione avviata per <code>{ $id }</code>: { $count } brano in coda (già aggiornati: { $skipped }). Ti avviso quando è pronta.
       *[other] 🔄 Nuova traduzione avviata per <code>{ $id }</code>: { $count } brani in coda (già aggiornati: { $skipped }). Ti avviso quando è pronta.
    }
choose-language = 🌐 Scegli la lingua della traduzione:
retranslate-all-button = ⚡ Ritraduci tutto

## /settings

settings-title = ⚙️ <b>Impostazioni</b>
settings-default-mark = <i>predefinito</i>
settings-translation =
    { $value ->
        [manual] 🌐 Traduzione: manuale (pulsante «🌐 Traduci»)
        [off] 🌐 Traduzione: disattivata
       *[auto] 🌐 Traduzione: automatica
    }
settings-translation-locked = 🌐 Traduzione: disattivata — { $reason }
settings-language = 🗣 Lingua: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Testi: originale + traduzione
       *[translated] 📝 Testi: solo traduzione
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanizza CJK: sì
       *[off] 🈁 Romanizza CJK: no
    }
settings-quiet = 🌙 Ore di silenzio: { $hours }
settings-quiet-off = disattivate
settings-interface = 🌍 Interfaccia: { $language }
settings-interface-follows = <i>come in Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Tema della Mini App: chiaro
        [dark] 🎨 Tema della Mini App: scuro
       *[system] 🎨 Tema della Mini App: come sul dispositivo
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Usa traduzione manuale
       *[auto] 🌐 Usa traduzione automatica
    }
settings-language-button = 🗣 Lingua
settings-mode-button = 📝 Testi
settings-messages-button = 🔔 Messaggi
settings-romanize-button =
    { $target ->
        [on] 🈁 Romanizza: sì
       *[off] 🈁 Romanizza: no
    }
settings-interface-button = 🌍 Interfaccia
settings-interface-telegram-button = Come in Telegram
settings-default-button = ↩️ Predefinito
settings-back-button = ‹ Indietro
settings-saved-alert = ✅ Salvato
settings-language-menu =
    🗣 <b>Lingua della traduzione</b>
    Scegline una qui sotto o invia <code>/settings language xx</code> con un qualsiasi codice di due lettere.
settings-language-usage = Uso: <code>/settings language xx</code> — un codice lingua di due lettere, ad esempio <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Testi</b>
    Solo la traduzione o ogni riga originale con la sua traduzione?
settings-mode-translated-button = Solo traduzione
settings-mode-bilingual-button = Originale + traduzione
settings-messages-menu =
    🔔 <b>Messaggi</b>
    Tocca un tipo per attivarlo o disattivarlo. Domande ed errori arrivano sempre.

    🌙 Nelle ore di silenzio arrivano solo le domande, senza suono. Il resto arriva in un unico messaggio al mattino. L’ora è quella del server.
settings-interface-menu =
    🌍 <b>Interfaccia</b>
    La lingua del bot e della Mini App, e il tema della Mini App.
settings-interface-machine = * traduzione automatica: alcune frasi possono suonare strane
settings-theme-system-button = 📱 Come sul dispositivo
settings-theme-light-button = ☀️ Chiaro
settings-theme-dark-button = 🌙 Scuro
server-button = 🛠 Server
server-title =
    🛠 <b>Server</b>
    Queste impostazioni valgono per tutti.
server-translation =
    { $value ->
        [on] 🌐 Traduzione: attiva
       *[off] 🌐 Traduzione: disattivata
    }
server-translation-button =
    { $target ->
        [on] 🌐 Attiva la traduzione
       *[off] 🌐 Disattiva la traduzione
    }
server-defaults-title = Finché la persona non sceglie:
server-language-as-interface = come l’interfaccia
server-language-menu =
    🗣 <b>Lingua della traduzione</b>
    Per chi non ne ha scelta una.
server-interface-menu =
    🌍 <b>Interfaccia</b>
    Per chi usa Telegram in una lingua che Ownify non ha.
server-limits-button = 🚦 Limiti
server-limits-menu =
    🚦 <b>Limiti</b>
    Per tutti tranne gli amministratori.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Per tutto il server:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Testi della libreria</b>
coverage-synced = Sincronizzati
# Lyrics without a time for the lines
coverage-plain = Non sincronizzati
coverage-instrumental = Strumentali
coverage-missing = Senza testo
coverage-translated = Tradotti
# Above the names of the lyrics services
coverage-providers = Da dove vengono
coverage-empty = Non ci sono ancora brani da contare.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Speso il { $percent }% del budget di oggi del modello linguistico</b>: { $spent } su { $budget }
budget-spent = 💸 <b>Il budget di oggi del modello linguistico è esaurito</b>: { $spent } su { $budget }. I nuovi testi restano in originale fino a domani.
service-degraded = 🔴 <b>{ $name }</b>: non funziona
service-recovered = 🟢 <b>{ $name }</b>: funziona di nuovo
service-was-down = Fuori servizio: { $minutes } min

## Long silence was found

silence-title = Silenzio lungo
silence-question = Tagliarlo? La musica non cambia, ma ciò che viene tagliato è perso per sempre.
silence-working = Taglio in corso…
silence-trimmed = Fatto: { $length } di silenzio in meno
silence-failed = Non è stato possibile tagliare: { $titles }
silence-left = Il silenzio resta. Non verrà più chiesto.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Dove hai effettuato l’accesso fuori da Telegram
# Answer in a group
devices-private = 🔐 I dispositivi si vedono solo in una chat privata con me.
# Above the code
device-code-title = Codice per un nuovo dispositivo
# Of the server, or of the new device: "192.0.2.1"
device-address = Indirizzo: { $address }
# Replaces the message with the code
device-code-gone = 🔑 Il codice che era qui non vale più. Uno nuovo: /devices
device-signed-in = Accesso da un nuovo dispositivo
# Signs the new device out
device-not-me-button = Non sono stato io
# To an administrator. $count is at least 100
device-codes-guessed = Qualcuno prova dei codici di accesso: { $count } sbagliati in pochi minuti. Così non se ne indovina nessuno, ma se continua guarda chi contatta il tuo server.
