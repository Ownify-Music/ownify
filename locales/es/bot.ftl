### Mensajes del bot de Telegram. HTML de Telegram: solo <b>, <i> y <code>;
### los signos "<", ">" y "&" que no son formato se escriben &lt; &gt; &amp;

bot-description =
    🎵 Ownify cuida tu propia biblioteca de música: letras sincronizadas con traducción, volumen uniforme y una biblioteca cómoda en la Mini App.

    Es un bot privado: solo responde a las personas a las que su propietario ha dado acceso.
bot-short-description = Tu biblioteca de música: letras sincronizadas, traducción y volumen uniforme.

start-text =
    🎵 <b>¡Te damos la bienvenida a Ownify!</b>

    Ownify cuida tu biblioteca de música: letras sincronizadas y su traducción, volumen uniforme y una biblioteca cómoda en la Mini App.

help-text =
    📖 <b>Comandos:</b>
    /start — mensaje de bienvenida
    /help — esta ayuda
    /library — abrir la biblioteca en la Mini App
    /artist <code>nombre</code> — sobre un artista
    /status — estado de tu última solicitud
    /status <code>id</code> — estado de una solicitud concreta
    /history — tus solicitudes; <code>/history kino</code> encuentra una
    /queue — lo que está en curso para todos
    /retranslate <code>id</code> [force] [lang:xx] — volver a procesar las letras de una solicitud
    /lyrics <code>id</code> <code>pista</code> — ver la letra de una pista
    /retrylyrics <code>id</code> <code>pista</code> — volver a traducir una sola pista
    /scan — añadir las carpetas nuevas de la biblioteca
    /stats — la biblioteca en cifras
    /coverage — cuánta biblioteca tiene letra
    /cost — lo que cuesta el modelo de lenguaje
    /settings — tus ajustes de traducción, idioma y tema
    /devices — navegadores y programas donde has iniciado sesión

    🎶 Para añadir música, ponla en la carpeta de la biblioteca y envía /scan (o espera al próximo escaneo).

invitation-accepted = 👋 Ya tienes acceso.
invitation-known = Ya tienes acceso: el enlace todavía sirve para otra persona.
invitation-text =
    🔗 <b>Invitación</b>

    { $link }

    Una persona puede usar este enlace hasta el { $date }. No se vuelve a mostrar.
invitation-revoked = 🔗 Invitación anulada: el enlace ya no funciona.
help-invite = 🔗 /invite: un enlace que da acceso a una persona más (eres administrador)
help-doctor = 🩺 /doctor — qué funciona y qué falta por configurar

## Respuestas que puede dar cualquier comando

unknown-message = 🤔 No entiendo este mensaje. Esto es lo que sé hacer: /help
backend-down = 🛠 El servidor no está disponible. Inténtalo más tarde.
unexpected-error = 💥 Error inesperado. Ha quedado anotado en el registro.
invalid-selection-alert = Selección no válida
something-wrong-alert = Algo ha salido mal
button-expired-alert = Este botón ya no funciona
unknown-error = Error desconocido
list-separator = { ", " }
and-more = …y { $count } más

## Menú de comandos en Telegram

start-command = Mensaje de bienvenida
help-command = Ayuda y sintaxis de los comandos
library-command = Abrir la biblioteca en la Mini App
artist-command = &lt;nombre&gt; — sobre un artista
status-command = [id] — estado de la solicitud (sin id, la última)
history-command = Tus solicitudes recientes
queue-command = Lo que está en curso para todos
scan-command = Añadir las carpetas nuevas de la biblioteca
stats-command = Estadísticas de la biblioteca
coverage-command = Cuánta biblioteca tiene letra
cost-command = Lo que cuesta el modelo de lenguaje
doctor-command = Qué funciona y qué falta por configurar
retranslate-command = &lt;id&gt; [force] [lang:xx] — reprocesar las letras
lyrics-command = &lt;id&gt; &lt;pista&gt; — ver la letra de una pista
retrylyrics-command = &lt;id&gt; &lt;pista&gt; — volver a traducir una pista
settings-command = Traducción, idioma y tema

## La Mini App

library-menu-button = 📚 Biblioteca
library-open = 📚 Tu biblioteca, a la vista. Toca abajo para abrir la Mini App.
library-open-button = 📚 Abrir la biblioteca
library-not-configured = 🛠 La Mini App no está configurada. Define MINI_APP_URL en el .env del servidor.

## Artista: /artist

artist-button = 🎤 Sobre el artista
artist-looking-up = 🎤 Buscando información del artista…
artist-unknown = Aún no se sabe nada de este artista.
artist-open-button = 📚 Abrir en la biblioteca
remote-open-button = 📱 Abrir
remote-more-button = 🧩 Más
remote-started-alert = 🧩 En marcha. El resultado llegará en un mensaje.
remote-settings-text = Toca un valor para cambiarlo.
artist-usage-name = nombre

## Estadísticas de la biblioteca: /stats

stats-title = 📚 Tu biblioteca
stats-catalog-down = ⚠️ Navidrome no respondió: por ahora, sin álbumes ni géneros
weekly-hint = ¿Y si lo escuchas?
night-title = 🌙 <b>Mientras había silencio</b>

clearcache-title = 🧹 Lo que recuerda el servidor
clearcache-lyrics-hint = Las letras encontradas en internet. Sin ellas, la próxima búsqueda volverá a consultar los servicios de letras.
clearcache-translations-hint = Las traducciones terminadas. Sin ellas, habrá que volver a pagar por las mismas canciones.
clearcache-lyrics-button = Vaciar letras
clearcache-translations-button = Vaciar traducciones
clearcache-done =
    🧹 { $count ->
        [one] { $count } entrada eliminada
        [many] { $count } de entradas eliminadas
       *[other] { $count } entradas eliminadas
    }

## Escaneo de la biblioteca

scan-started = 🔎 Escaneando la biblioteca… Te contaré lo que encuentre.
scan-nothing-new = 📚 Escaneo de la biblioteca: nada nuevo.
scan-added =
    { $count ->
        [one] 📚 Escaneo de la biblioteca: { $count } carpeta nueva añadida.
       *[other] 📚 Escaneo de la biblioteca: { $count } carpetas nuevas añadidas.
    }
scan-single-track = Pista suelta
scan-next = 🔎 Ahora toca procesar las letras y el volumen de cada una.
scan-settling =
    { $count ->
        [one] ⏳ { $count } carpeta aún se está copiando: se añadirá en el próximo escaneo.
       *[other] ⏳ { $count } carpetas aún se están copiando: se añadirán en el próximo escaneo.
    }
scan-finished =
    { $count ->
        [one] ✅ Escaneo de la biblioteca terminado: { $count } carpeta lista, con letras y volumen procesados.
       *[other] ✅ Escaneo de la biblioteca terminado: { $count } carpetas listas, con letras y volumen procesados.
    }
scan-failed = ⚠️ Con errores: { $count }. Consulta /history.
inbox-title = 📥 Importación terminada
inbox-nothing-new = 📥 Importación terminada: nada nuevo
inbox-tracks = Pistas nuevas: { $count }
inbox-present = Ya estaban en la biblioteca: { $count }
inbox-left = ⚠️ Omitidos: { $count }. La Mini App indica el motivo.
inbox-stopped-cancelled = ⏹ La importación se ha detenido.
inbox-stopped-disk-full = ⚠️ La importación se ha interrumpido: el disco está casi lleno.
inbox-stopped-failed = ⚠️ La importación se ha interrumpido por un error.

## Solicitudes: /status y /history

status-queued = En cola
status-queued-emoji = ⏳
status-importing = Importando
status-importing-emoji = 📚
status-imported = Importada, procesando las letras
status-imported-emoji = 📥
status-processing_lyrics = Procesando las letras
status-processing_lyrics-emoji = 📝
status-completed = Completada
status-completed-emoji = ✅
status-completed_partial = Completada en parte
status-completed_partial-emoji = ✅
status-failed = Fallida
status-failed-emoji = ❌
status-cancelled = Cancelada
status-cancelled-emoji = 🚫
request-status = ℹ️ Estado: { $status }
request-status-usage = Uso: <code>/status</code> — tu última solicitud, o <code>/status &lt;id de la solicitud&gt;</code> — el identificador de 32 caracteres que aparece en la tarjeta de la solicitud.
no-requests = 📭 Aún no tienes solicitudes.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = No se ha encontrado nada.
history-page = Página { $page } de { $pages }
queue-title = ⏳ <b>En curso para todos</b>
queue-empty = ✅ Ahora mismo no hay nada en curso.
queue-percent = { $percent } %
queue-own = 👤 tú
queue-more = … y { $count } más

## Shared links

shared-gone = Ahora no está en la biblioteca.
shared-request-button = ➕ Solicitar
shared-requested = ⏳ Solicitud aceptada.
retry-button = 🔁 Reintentar
retry-started = 🔁 Intentándolo de nuevo…
status-delete-button = 🗑 Eliminar de la biblioteca
deletion-ask-again = Esta pregunta es antigua: revísala otra vez
request-failed = ❌ La solicitud ha fallado en <i>{ $stage }</i>: { $error }
lossy-format = ⚠️ Formato con pérdida: { $format }
lossy-format-unknown = ⚠️ Formato con pérdida

## Letra de una pista: en qué ha quedado

lyrics-status-pending = pendiente
lyrics-status-not_found = letra no encontrada
lyrics-status-translated = traducida
lyrics-status-translated_low_quality = traducida en parte
lyrics-status-failed = error
lyrics-status-instrumental = instrumental
lyrics-status-untranslated = sin traducir

## Procesamiento de las letras

lyrics-started =
    { $count ->
        [one] 🔎 Buscando y traduciendo las letras: <b>{ $artist } — { $title }</b> <i>({ $count } pista)</i>
       *[other] 🔎 Buscando y traduciendo las letras: <b>{ $artist } — { $title }</b> <i>({ $count } pistas)</i>
    }
retranslation-complete = 🔄 La nueva traducción está lista.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: { $count } pista guardada ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } pistas guardadas ({ $details })
    }
lyrics-kind-synced = letra sincronizada
lyrics-kind-plain = letra sin sincronizar
lyrics-kind-mixed = { $synced } con letra sincronizada, { $plain } sin sincronizar
lyrics-count-instrumental =
    { $count ->
        [one] { $count } instrumental
       *[other] { $count } instrumentales
    }
lyrics-count-translated = { $count } con traducción
lyrics-all-translated = con traducción
lyrics-problems = ⚠️ { $not_found } sin letra, { $failed } con error
lyrics-problems-partial = ⚠️ { $not_found } sin letra, { $failed } con error, { $partial } con traducción parcial
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ Falta { $count } pista del álbum
       *[other] ⚠️ Faltan { $count } pistas del álbum
    }
lyrics-untranslated = 🌐 { $count } sin traducir: se ha guardado la letra original
translate-tracks-button =
    { $count ->
        [one] 🌐 Traducir ({ $count } pista)
       *[other] 🌐 Traducir ({ $count } pistas)
    }
lyrics-track-retried =
    🔄 Pista { $number } traducida de nuevo: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Uso: { $usage }

    Ejemplo: { $example }
command-usage-examples =
    Uso: { $usage }

    Ejemplos:
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    Estado: { $status } · Idioma: { $language }
lyrics-unknown = desconocido
lyrics-truncated = ⋯ texto recortado
lyrics-retry-started = 🔄 Traduciendo de nuevo la pista { $number } de <code>{ $id }</code>. Te avisaré cuando esté lista.
retranslate-started =
    { $count ->
        [one] 🔄 Nueva traducción en marcha para <code>{ $id }</code>: { $count } pista en cola (ya al día: { $skipped }). Te avisaré cuando esté lista.
       *[other] 🔄 Nueva traducción en marcha para <code>{ $id }</code>: { $count } pistas en cola (ya al día: { $skipped }). Te avisaré cuando esté lista.
    }
choose-language = 🌐 Elige el idioma de la traducción:
retranslate-all-button = ⚡ Volver a traducir todo

## /settings

settings-title = ⚙️ <b>Ajustes</b>
settings-default-mark = <i>predeterminado</i>
settings-translation =
    { $value ->
        [manual] 🌐 Traducción: manual (botón «🌐 Traducir»)
        [off] 🌐 Traducción: desactivada
       *[auto] 🌐 Traducción: automática
    }
settings-translation-locked = 🌐 Traducción: desactivada — { $reason }
settings-language = 🗣 Idioma: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Letras: original + traducción
       *[translated] 📝 Letras: solo traducción
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanizar CJK: sí
       *[off] 🈁 Romanizar CJK: no
    }
settings-quiet = 🌙 Horas de silencio: { $hours }
settings-quiet-off = desactivadas
settings-interface = 🌍 Interfaz: { $language }
settings-interface-follows = <i>como en Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Tema de la Mini App: claro
        [dark] 🎨 Tema de la Mini App: oscuro
       *[system] 🎨 Tema de la Mini App: como en el dispositivo
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Usar traducción manual
       *[auto] 🌐 Usar traducción automática
    }
settings-language-button = 🗣 Idioma
settings-mode-button = 📝 Letras
settings-messages-button = 🔔 Mensajes
settings-romanize-button =
    { $target ->
        [on] 🈁 Romanizar: sí
       *[off] 🈁 Romanizar: no
    }
settings-interface-button = 🌍 Interfaz
settings-interface-telegram-button = Como en Telegram
settings-default-button = ↩️ Predeterminado
settings-back-button = ‹ Atrás
settings-saved-alert = ✅ Guardado
settings-language-menu =
    🗣 <b>Idioma de la traducción</b>
    Elige uno abajo o envía <code>/settings language xx</code> con cualquier código de dos letras.
settings-language-usage = Uso: <code>/settings language xx</code> — un código de idioma de dos letras, por ejemplo <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Letras</b>
    ¿Solo la traducción o cada línea original con su traducción?
settings-mode-translated-button = Solo traducción
settings-mode-bilingual-button = Original + traducción
settings-messages-menu =
    🔔 <b>Mensajes</b>
    Toca un tipo para activarlo o desactivarlo. Las preguntas y los errores llegan siempre.

    🌙 En las horas de silencio solo llegan preguntas, sin sonido. Lo demás espera a un único mensaje por la mañana. La hora es la del servidor.
settings-interface-menu =
    🌍 <b>Interfaz</b>
    El idioma del bot y de la Mini App, y el tema de la Mini App.
settings-interface-machine = * traducción automática: algunas frases pueden sonar raras
settings-theme-system-button = 📱 Como en el dispositivo
settings-theme-light-button = ☀️ Claro
settings-theme-dark-button = 🌙 Oscuro
server-button = 🛠 Servidor
server-title =
    🛠 <b>Servidor</b>
    Estos ajustes se aplican a todos.
server-translation =
    { $value ->
        [on] 🌐 Traducción: activada
       *[off] 🌐 Traducción: desactivada
    }
server-translation-button =
    { $target ->
        [on] 🌐 Activar la traducción
       *[off] 🌐 Desactivar la traducción
    }
server-defaults-title = Mientras la persona no elija otra cosa:
server-language-as-interface = como la interfaz
server-language-menu =
    🗣 <b>Idioma de traducción</b>
    Para quienes no han elegido uno.
server-interface-menu =
    🌍 <b>Interfaz</b>
    Para quienes usan Telegram en un idioma que Ownify no tiene.
server-limits-button = 🚦 Límites
server-limits-menu =
    🚦 <b>Límites</b>
    Para todos menos los administradores.
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = Para todo el servidor:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Letras de la biblioteca</b>
coverage-synced = Sincronizadas
# Lyrics without a time for the lines
coverage-plain = Sin sincronizar
coverage-instrumental = Instrumentales
coverage-missing = Sin letra
coverage-translated = Traducidas
# Above the names of the lyrics services
coverage-providers = De dónde vienen
coverage-empty = Todavía no hay pistas que contar.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>Se ha gastado el { $percent } % del presupuesto de hoy del modelo de lenguaje</b>: { $spent } de { $budget }
budget-spent = 💸 <b>Se ha agotado el presupuesto de hoy del modelo de lenguaje</b>: { $spent } de { $budget }. Las letras nuevas se quedan en el original hasta mañana.
service-degraded = 🔴 <b>{ $name }</b>: no funciona
service-recovered = 🟢 <b>{ $name }</b>: vuelve a funcionar
service-was-down = Sin funcionar: { $minutes } min

## Long silence was found

silence-title = Silencio largo
silence-question = ¿Recortarlo? La música no cambia, pero lo que se corta no se puede recuperar.
silence-working = Recortando…
silence-trimmed = Recortado: { $length } menos de silencio
silence-failed = No se ha podido recortar: { $titles }
silence-left = El silencio se queda. No se volverá a preguntar.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Dónde has iniciado sesión fuera de Telegram
# Answer in a group
devices-private = 🔐 Los dispositivos solo se muestran en un chat privado conmigo.
# Above the code
device-code-title = Código para un nuevo dispositivo
# Of the server, or of the new device: "192.0.2.1"
device-address = Dirección: { $address }
# Replaces the message with the code
device-code-gone = 🔑 El código que había aquí ya no sirve. Uno nuevo: /devices
device-signed-in = Inicio de sesión en un nuevo dispositivo
# Signs the new device out
device-not-me-button = No he sido yo
# To an administrator. $count is at least 100
device-codes-guessed = Alguien prueba códigos de acceso: { $count } incorrectos en unos minutos. Así no se adivina ninguno, pero si continúa, mira quién llama a tu servidor.
