### Pantallas de la Mini App. Texto sin formato; una etiqueta como <link>…</link>
### marca la parte que la pantalla convierte en elemento y se conserva.

## Errores

error-unreachable = Ownify no responde. Inténtalo de nuevo.
error-session-expired = La sesión ha caducado. Vuelve a abrir la app desde Telegram.
error-unexpected = Algo ha salido mal. Inténtalo de nuevo.

## Etiquetas en las portadas (dos palabras cortas como máximo)

cover-hi-res = Hi-Res
cover-lossy = Con pérdida

## Página que no existe

not-found-title = Página no encontrada
not-found-hint = Esta parte de la app está desactivada en el servidor o el enlace es antiguo.
not-found-home-button = Ir al inicio

## Navegación

nav-home = Inicio
nav-library = Biblioteca
nav-search = Buscar
nav-queue = Cola
nav-settings = Ajustes

nav-more = Más

nav-label = Páginas de la app
nav-back = Atrás

nav-queue-waiting =
    { $count ->
        [one] { $count } solicitud espera tu respuesta
       *[other] { $count } solicitudes esperan tu respuesta
    }

## En varios sitios

open = Abrir
close = Cerrar

more-actions = Más acciones
remote-actions-button = Más
remote-done = Listo: { $action }
load-more-button = Cargar más
clear-filters-button = Quitar filtros
select-button = Seleccionar
selection-count = Seleccionados: { $count }
names-more = y { $count } más
picker-search = Buscar
picker-nothing = Sin coincidencias
search-clear = Borrar la búsqueda

setting-default = predeterminado
setting-reset-button = Restablecer

step-of = { $step } de { $count } · { $name }

## Estado de una solicitud, en una etiqueta pequeña

request-status-queued = En cola
request-status-importing = Importando
request-status-imported = Importada
request-status-processing_lyrics = Letras
request-status-completed = Completada

request-status-completed_partial = Parcial
request-status-failed = Fallida
request-status-cancelled = Cancelada

## Letra de una pista, en una etiqueta pequeña

lyrics-chip-translated = Traducida
lyrics-chip-translated_low_quality = Traducida en parte

lyrics-chip-untranslated = Solo original
lyrics-chip-instrumental = Instrumental
lyrics-chip-not_found = Sin letra
lyrics-chip-pending = Pendiente
lyrics-chip-failed = Error

lyrics-synced = sincronizada

track-not-requested = no solicitada

## Letras: qué se puede hacer

lyrics-translate-button =
    { $count ->
        [one] Traducir { $count } pista
       *[other] Traducir { $count } pistas
    }
lyrics-language-title = Traducir a
lyrics-retry-button = Reintentar letras
lyrics-retry-hint = Vuelve a buscar las letras que no se encontraron y traduce lo que aún no tiene una buena traducción.
lyrics-replace-title = ¿Reemplazar la letra corregida?
lyrics-edited-chip = Corregida
lyrics-edit-hint = Toca una línea para corregirla
lyrics-line-original = Original
lyrics-line-translation = Traducción
lyrics-line-text = Texto
lyrics-line-saved = Línea guardada
lyrics-line-conflict = La letra ha cambiado mientras tanto. Ahora la línea es:
save-button = Guardar
discard-button = Descartar
discard-title = ¿Salir sin guardar?
discard-hint = Se perderá lo que has escrito.
lyrics-retranslate-button = Volver a traducir…
lyrics-retranslate-hint = Traduce de nuevo todas las pistas, al idioma que quieras.
lyrics-run-started =
    { $count ->
        [one] Procesando la letra de { $count } pista
       *[other] Procesando las letras de { $count } pistas
    }

## Archivos de un álbum

album-gapless = Álbum sin pausas

album-not-continuous = Con pausas

## Inicio

home-greeting = ¡Hola, { $name }!

stat-artists =
    { $count ->
        [one] artista
       *[other] artistas
    }
stat-albums =
    { $count ->
        [one] álbum
       *[other] álbumes
    }
stat-tracks =
    { $count ->
        [one] pista
       *[other] pistas
    }
home-library-unavailable = Las estadísticas de la biblioteca no están disponibles
home-library-unavailable-hint = Navidrome no ha respondido. Las solicitudes y los ajustes siguen funcionando.
home-in-progress = En curso
home-open-queue = Abrir la cola
home-weekly-open = Volver a él
home-newest = Álbumes más recientes
home-all-albums = Todos los álbumes

## Biblioteca

library-title = Biblioteca

library-views = Qué mostrar
library-albums = Álbumes
library-artists = Artistas
library-empty-title = Tu biblioteca está vacía
library-empty-hint = Pon álbumes en la carpeta de música del servidor y luego escanea la biblioteca.
scan-button = Escanear biblioteca
scan-running-button = Escaneando…
library-scan-added =
    { $count ->
        [one] { $count } carpeta nueva añadida: ahora se procesan las letras y el volumen.
       *[other] { $count } carpetas nuevas añadidas: ahora se procesan las letras y el volumen.
    }
library-scan-nothing-new = No hay nada nuevo en la carpeta de la biblioteca.
library-scan-settling =
    { $count ->
        [one] { $count } carpeta aún se está copiando: vuelve a escanear más tarde.
       *[other] { $count } carpetas aún se están copiando: vuelve a escanear más tarde.
    }

album-order = Orden de los álbumes
album-order-newest = Más recientes
album-order-recent = Últimos escuchados

album-order-frequent = Más escuchados
album-order-random = Al azar
album-order-by-name = A–Z

genre-filter = Género
genre-any = Cualquier género

quality-filter = Formato
quality-any = Cualquier formato
quality-hires = Hi-Res
quality-lossless = Sin pérdida
quality-lossy = Con pérdida
albums-none-match = Ningún álbum coincide
albums-none-played = Aún no has escuchado nada
albums-none-played-hint = Los álbumes aparecen aquí cuando el reproductor informa a Navidrome de lo que escuchas, con la misma cuenta que usa Ownify.

artists-index = Artistas por letra

## Artista

artist-in-library = En tu biblioteca
artist-empty = Aún no hay nada de este artista
artist-about = Sobre este artista
artist-genres-source = Géneros: { $source }
artist-library-chip = En la biblioteca
show-more-button = Mostrar más
show-less-button = Mostrar menos

## Álbum

album-label = Álbum
album-disc = Disco { $number }
album-lyrics-title = Letras
album-lyrics-untranslated =
    { $count ->
        [one] { $count } pista solo tiene la letra original
       *[other] { $count } pistas solo tienen la letra original
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } pista sin letra
       *[other] { $count } pistas sin letra
    }
album-lyrics-complete = Aquí no falta nada.
album-from-request = De tu solicitud
album-from-scan = Encontrado al escanear la biblioteca
album-open-request = Abrir la solicitud
delete-album-button = Eliminar álbum…
delete-track-button = Eliminar pista…

## Búsqueda

search-field = Busca en tu biblioteca

search-field-links = Artista, álbum, canción o enlace
search-button = Buscar
search-send-link-button = Enviar enlace
search-too-short = Escribe al menos { $min } caracteres.
search-too-long = La búsqueda admite como máximo { $max } caracteres.
search-in-library = En tu biblioteca
search-none-in-library = No hay nada en tu biblioteca.

search-kind-artist = Artista
search-kind-song = Canción
search-empty-title = Busca en tu biblioteca
search-empty-hint = Encuentra artistas, álbumes y canciones que ya tienes.
search-link-hint = Los enlaces no se buscan: escribe un artista, un álbum o una canción.

## Cola e historial

queue-views = Solicitudes que mostrar
queue-active = Activas
queue-everyone = Todos
queue-history = Historial
queue-empty-title = No hay nada en curso
queue-empty-hint = Aquí aparecen las importaciones y el procesamiento de letras.
queue-everyone-empty = Aquí aparecen las solicitudes de todos los que usan el servidor.
queue-somebody = Alguien
queue-recent = Terminadas hace poco
queue-all-history = Todo el historial
queue-select = Elige una solicitud
history-field = Artista o título, en cualquier alfabeto

history-filter = Estado
history-any-status = Cualquier estado
history-none-match = Ninguna solicitud coincide
history-empty-title = Aún no hay solicitudes

## Solicitud

request-kind-album = Álbum
request-kind-track = Pista
request-kind-playlist = Playlist
request-kind-scan = Escaneo de la biblioteca
request-open-album-button = Abrir en la biblioteca
share-title = Compartir
share-hint = Solo pueden abrir el enlace quienes tienen acceso a este servidor.
request-retried = La solicitud se ha enviado de nuevo
request-no-tracks = Las pistas aparecerán aquí cuando estén en la biblioteca.

## Sonido de una pista, tal como se ha medido

sound-loudness = Volumen
sound-track-gain = Ganancia de la pista
sound-album-gain = Ganancia del álbum
sound-peak = Pico

sound-padding = Retardo / relleno

sound-silence = Silencio, ms
sound-not-analyzed = El volumen aún no se ha medido.
sound-range = Rango de volumen
sound-bit-depth = Profundidad de bits
sound-sample-rate = Frecuencia de muestreo
sound-bitrate = Tasa de bits
sound-bits = { $value } bits
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

track-position = Pista { $number }
track-position-disc = Pista { $number } · disco { $disc }
track-sound-title = Sonido
track-sound-analyzed = Analizado
track-sound-pending = Pendiente de análisis
track-sound-unknown = Sin analizar
track-sound-pending-hint = El archivo se analiza poco después de llegar.
track-sound-unknown-hint = El escaneo de la biblioteca aún no ha encontrado este álbum.
track-gain-hint = Un reproductor con ReplayGain sube o baja el volumen en esta medida para que toda la música suene igual de fuerte.
track-lyrics-all = Mostrar todo el texto
track-similar-title = Pistas parecidas
track-similar-source = Según los datos de ListenBrainz
track-in-library = En la biblioteca
track-in-queue = En cola

## Ajustes

settings-group-messages = Notificaciones
notify-lyrics-hint = Cuando está listo lo que pediste aquí. Las solicitudes del chat siempre reciben respuesta allí.
notify-scans-hint = Lo que encontró el escaneo periódico y los silencios largos en las pistas
quiet-title = Horas de silencio
quiet-hint = En las horas de silencio solo llegan preguntas, sin sonido. Lo demás espera a un único mensaje por la mañana. La hora es la del servidor.
quiet-from = Desde
quiet-to = Hasta
settings-weekly-hint = Una vez por semana, un mensaje sin sonido sobre un álbum que quizá olvidaste
settings-group-interface = Interfaz
settings-interface-language = Idioma de la interfaz
settings-interface-language-hint = La app y el bot

settings-as-in-telegram = Como en Telegram

settings-machine-translated = traducción automática
settings-look = Tema

theme-system = Sistema
theme-light = Claro
theme-dark = Oscuro
settings-group-lyrics = Letras
settings-translate = Traducción
settings-translate-hint = Manual: las letras se quedan en el idioma original hasta que toques «Traducir».
translate-auto = Automática
translate-manual = Manual
settings-lyrics-language = Idioma de las letras
settings-lyrics-language-hint = Las letras se traducen a este idioma

glossary-title = Glosario
glossary-about = Palabras de un artista que siempre se traducen igual
glossary-lead = Estos términos se traducen siempre igual para este artista. Los comparten todos en este servidor.
glossary-artist = Artista
glossary-choose = Elegir artista
glossary-terms = Términos: { $count }
glossary-empty = Aún no hay términos.
glossary-empty-hint = Conviene añadir nombres, lugares e imágenes recurrentes.
glossary-add-button = Añadir término
glossary-add-line = Al glosario
glossary-note = Nota (opcional)
glossary-note-example = trato informal
glossary-saved = Término guardado
glossary-affected = Canciones traducidas que lo contienen: { $count }. Vuelve a traducir sus álbumes para aplicarlo.
glossary-hints-title = Traducido de distintas formas
glossary-hints-lead = Estas líneas aparecen en varias canciones. Toca una para convertirla en término.
glossary-delete-title = ¿Eliminar este término?
glossary-delete-hint = Las traducciones hechas con él no cambian.

storage-area-library = Biblioteca
storage-area-backups = Copias de seguridad
storage-area-import = Pendientes de importar
storage-area-cleanable = Se puede liberar: { $size }
storage-scan = Búsqueda de música nueva
storage-scan-every = cada { $hours } h
storage-scan-manual = al iniciar y a mano
storage-clean-button = Limpiar
storage-clean-title = ¿Limpiar el disco?
storage-clean-hint = Se eliminan los archivos temporales y los restos de trabajos interrumpidos. La música de la biblioteca se queda.
storage-clean-done = Liberado: { $size }

server-settings-title = Ajustes del servidor
server-settings-hint = Estos ajustes se aplican a todos.
server-translate-hint = Desactivada: no se traducen las letras de nadie.
server-group-defaults = Para quienes no han elegido
server-as-interface = Como la interfaz
server-interface-language-hint = Para quienes usan Telegram en un idioma que Ownify no tiene.
server-group-limits = Límites por persona
limit-requests-hint = Una playlist o una importación cuenta como una.
limit-tokens-hint = Una canción usa unos 2000. Después, las letras quedan sin traducir.
limit-as-server = Como todos: { $value }

settings-group-administration = Administración
people-title = Personas
people-hint = Quién puede usar el bot y la Mini App
people-you-chip = tú
people-admin = Administrador
people-named = Definido en la configuración del servidor
people-use-today = Hoy: solicitudes { $requests }, tokens de traducción { $tokens }
people-limits-button = Límites
people-limits-title = Límites: { $name }
people-joined = Por invitación, { $date }
people-unnamed = Usuario { $id }
people-remove-button = Quitar
people-remove-title = ¿Quitar el acceso a { $name }?
people-remove-hint = El bot y la Mini App dejarán de responder en un minuto. La música y el historial se quedan.
people-removed = Acceso quitado: { $name }
invitations-open = Invitaciones abiertas
invitation-until = Hasta el { $date }
invitation-made = Creada el { $date }
invitation-made-by = De { $name }, { $date }
invitation-new-button = Nueva invitación
invitation-title = Invitación
invitation-hint = Una persona puede usar este enlace hasta el { $date }. No se vuelve a mostrar.
invitation-revoked-toast = El enlace ya no funciona
link-copy-button = Copiar enlace
link-copied = Enlace copiado
link-no-bot = Aún no se conoce la dirección del bot: inícialo y vuelve a abrir esta página.

settings-lines = Líneas
lines-translated = Solo traducción
lines-bilingual = Original + traducción
settings-romanized = Romanizar CJK
settings-romanized-hint = Añade la lectura en alfabeto latino a las líneas en chino, japonés y coreano
settings-group-about = Acerca de
about-version = Versión
about-modules = Módulos

about-no-modules = ninguno
about-changes = Novedades
about-changes-button = Lista de cambios

## Configuration check

checks-again-button = Comprobar de nuevo
checks-just-now = Comprobado ahora mismo
server-budget-hint = Para todo el servidor. Cuando se agota, no se traduce nada hasta el día siguiente.

## Import of own files

import-title = Importación
import-hint = Tus archivos de una carpeta del servidor
import-intro = Ownify lee las etiquetas y los nombres de los archivos, los ordena en la biblioteca y añade letras y portadas. La carpeta del servidor:
import-open-files-button = Abrir archivos
import-originals = Archivos originales
import-originals-keep = Conservar
import-originals-move = Mover
import-originals-keep-hint = Se quedan en la carpeta. Junto con la biblioteca pueden ocupar el doble de espacio.
import-originals-move-hint = Salen de la carpeta en cuanto están en la biblioteca. Lo mejor para un archivo grande.
import-translate = Traducir las letras
import-translate-hint = Gasta solicitudes al modelo de lenguaje. También puedes traducir un álbum más tarde.
import-start-button = Importar
import-check-button = Comprobar antes
import-stop-button = Detener
import-checking = Revisando los archivos
import-running = Importando
import-cancelled = La importación se ha detenido. Lo que ya está en la biblioteca se queda ahí.
import-disk-full = La importación se ha interrumpido: el disco está casi lleno.
import-failed = La importación se ha interrumpido por un error.
import-nothing-new = No hay nada nuevo en la carpeta.
import-result-check = Solo es una comprobación: no se ha cambiado nada
import-result-done = La última importación
import-stat-new = Nuevos
import-stat-present = Ya en la biblioteca
import-stat-left = Omitidos
import-settling = Archivos que aún se están copiando: { $count }. Vuelve a importar un poco más tarde.
import-recognition-failed = El servicio que reconoce canciones por su sonido no ha respondido. Puede que algunos archivos se hayan quedado sin nombre.
import-left-title = Omitidos
import-albums-title = Álbumes y pistas
import-reason-conflict = La biblioteca ya tiene otro archivo de esta pista. Elige qué hacer y vuelve a importar.
import-reason-unknown = Ni las etiquetas ni el nombre dicen qué canción es.
import-reason-unreadable = El archivo está dañado o no es música.
import-reason-not-replaced = No se ha podido sustituir el archivo de la biblioteca.
import-reason-failed = No se ha podido importar el archivo.
import-decide-skip = Omitir
import-decide-replace = Sustituir
import-decide-both = Conservar ambos

## Trimming a track, and the page of long silence

trim-title = Recortar
trim-hint = Quédate solo con una parte de la pista, por ejemplo sin un final largo.
trim-silence-button = Quitar el silencio
trim-choose-button = Elegir una parte
trim-start = Principio
trim-end = Final
trim-keep = Queda: { $start } – { $end } · { $length }
trim-listen-button = Escuchar
trim-listen-end-button = Escuchar el final
trim-stop-button = Parar
trim-question = ¿Recortar la pista?
trim-question-hint = Se cortará para siempre: { $length }. La letra se desplaza con la música.
trim-done = Recortada. Ahora la pista dura { $length }
silence-page-title = Silencio largo
silence-page-hint = Pistas que empiezan o terminan con un silencio largo. Lo que se corta no se puede recuperar.
silence-none = No hay silencios largos
silence-trim-all-button = Recortar todas
silence-all-question = ¿Recortar todas estas pistas?
silence-all-hint = Su silencio largo se cortará para siempre.
silence-all-done = Pistas recortadas: { $count }
silence-all-failed = No se han podido recortar: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Canta tú
# What there is: times of every word; a copy without the voice
sing-chip-words = Palabra por palabra
sing-chip-instrumental = Sin voz
sing-open-button = Abrir karaoke
sing-remove-words-button = Eliminar los tiempos…
sing-remove-instrumental-button = Eliminar la instrumental…
sing-remove-words-question = ¿Eliminar los tiempos de las palabras?
sing-remove-instrumental-question = ¿Eliminar la versión sin voz?
sing-remove-hint = La pista y su letra se conservan. Lo eliminado se puede volver a crear.
sing-removed = Eliminado
# Instead of the text on the page of singing
sing-no-times = Aún no se sabe cuándo se canta cada línea.
# Labels for screen readers
sing-play = Reproducir
sing-pause = Pausa
sing-position = Posición en la pista
# With or without the voice of the singer
sing-version = Voz del cantante
sing-without-voice = Sin voz
sing-with-voice = Con voz

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Este dispositivo
# What a device is; also its name when nothing else is known
device-kind-browser = Navegador
device-kind-program = Programa
device-kind-android = Aplicación de Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Para añadir un dispositivo, envía /devices al bot de Ownify en Telegram.
# $name: "Firefox on Linux"
device-added = Sesión iniciada: { $name }
# $time: "9:41"
device-code-left = Válido durante { $time }
device-code-expired = Este código ha caducado.
device-code-new-button = Código nuevo
device-code-copy-button = Copiar código
device-code-copied = Código copiado
sign-in-title = Iniciar sesión en Ownify
# Where the code comes from
sign-in-hint = Envía /devices al bot de Ownify en Telegram y elige «Añadir dispositivo»: te mostrará un código.
# Above the field for the code
sign-in-code = Código
# Above the field for the name
sign-in-device = Nombre de este dispositivo
# "Firefox on Linux"
sign-in-device-name = { $browser } en { $system }
sign-in-button = Iniciar sesión
