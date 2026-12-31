### Palabras que muestran tanto el bot como la Mini App. Texto sin formato.

retry = Reintentar
unknown = Desconocido
artist-albums =
    { $count ->
        [one] { $count } álbum en la biblioteca
       *[other] { $count } álbumes en la biblioteca
    }
artist-similar = Artistas similares
album-count =
    { $count ->
        [one] { $count } álbum
       *[other] { $count } álbumes
    }
track-count =
    { $count ->
        [one] { $count } pista
       *[other] { $count } pistas
    }
artist-count =
    { $count ->
        [one] { $count } artista
       *[other] { $count } artistas
    }
stats-lyrics = Letras: { $translated } traducidas, { $synced } sincronizadas
stats-size = { $size } en disco
weekly-title = Álbum de la semana
notify-lyrics = Solicitudes de la Mini App
notify-scans = Escaneos de la biblioteca

## Problemas: por qué algo se rechazó o falló. El final del id es el código
## del backend.

problem-auth_invalid = No se pudo confirmar el acceso. Vuelve a abrir la Mini App desde Telegram; si no funciona, revisa la configuración del servidor.
problem-user_not_allowed = No tienes acceso a Ownify
problem-not_owner = Esto pertenece a otro usuario
problem-admin_only = Solo puede hacerlo un administrador
problem-invitation_invalid = Esta invitación ya no es válida. Pide otra.
problem-nothing_shared = Este enlace no lleva a nada: puede que la música se haya eliminado.
problem-user_not_found = Esta persona ya no tiene acceso
problem-not_removable = Esta persona figura en el archivo de configuración del servidor
problem-request_not_found = Esta solicitud no existe
problem-track_not_found = Esta solicitud no tiene esa pista
problem-lyrics_not_found = No hay ninguna letra guardada para esta pista
problem-lyrics_changed = La letra ha cambiado mientras tanto
problem-lyrics_busy = Se está trabajando en la letra de esta canción
problem-invalid_line = Este texto no puede ir en una línea de la letra
problem-lyrics_edited = Esta letra se corrigió a mano
problem-lyrics_not_written = No se puede escribir el archivo de la letra
problem-invalid_range = Deben quedar al menos 5 segundos de la pista y hay que quitar algo
problem-track_changed = La pista ha cambiado mientras tanto. Vuelve a mirarla.
problem-trim_failed = No se ha podido recortar la pista. El archivo sigue como estaba.
problem-invalid_term = Esto no puede ser un término del glosario
problem-glossary_full = Este artista ya tiene el máximo de términos
problem-term_not_found = Ese término ya no existe
problem-library_item_not_found = Esto no está en la biblioteca
problem-artist_not_found = No existe ese artista
problem-invalid_request = Hay algo incorrecto en la solicitud: revísala e inténtalo de nuevo
problem-invalid_setting = Este valor no está permitido
problem-already_running =
    { $what ->
        [lyrics] Las letras ya se están procesando: espera a que termine
        [audio] El análisis de volumen ya está en marcha
        [request] Ya hay una solicitud igual en curso
        [scan] Ya se está escaneando la biblioteca: pronto llegará el resultado
       *[other] Esto ya está en marcha
    }
problem-wrong_state = La solicitud sigue en curso: espera a que termine
problem-not_retryable = Solo se puede repetir una solicitud que ha fallado
problem-album_busy = Una solicitud aún trabaja con estos archivos: espera a que termine
problem-cleanup_running = La limpieza ya está en marcha
problem-not_registered = Ownify aún no conoce estos archivos. Escanea la biblioteca e inténtalo de nuevo
problem-no_tracks = Esta solicitud no tiene pistas en la biblioteca
problem-up_to_date = Las letras ya están al día
problem-translation_disabled = La traducción está desactivada en este servidor
problem-weekly_album_disabled = El álbum de la semana está desactivado en este servidor
problem-rate_limited =
    { $seconds ->
        [one] Demasiadas solicitudes: inténtalo de nuevo en { $seconds } segundo
       *[other] Demasiadas solicitudes: inténtalo de nuevo en { $seconds } segundos
    }
problem-daily_limit = Has agotado tu límite diario de solicitudes: { $limit }. Inténtalo mañana.
problem-active_limit = Solicitudes en curso a la vez: { $limit } como máximo. Espera a que termine una.
problem-translation_limit = Has agotado tu límite de traducción de hoy. Inténtalo mañana.
problem-navidrome_unavailable = La biblioteca de música (Navidrome) no responde. Inténtalo más tarde.
problem-not_ready = Ownify aún no está listo. Inténtalo de nuevo en un minuto.
problem-extension_unavailable = Este módulo no responde. Inténtalo más tarde.
problem-extension_refused = El módulo no puede hacer esto ahora
problem-extension_timeout = El módulo ha tardado demasiado y se ha dejado de esperar. Inténtalo de nuevo.
problem-extension_failed = El módulo no ha podido terminar. Los detalles están en su registro.
problem-extension_not_permitted = El módulo no tiene permiso para hacer esto
problem-llm_unavailable = En este servidor no hay ningún modelo de lenguaje configurado
problem-llm_limit_reached = Se ha agotado el límite diario del modelo de lenguaje. Inténtalo mañana.
problem-translation_paused = El presupuesto del modelo para hoy se ha agotado: no se traduce nada hasta mañana
problem-no_answer = No responde
problem-database_not_writable = No se puede escribir en la base de datos: revisa el disco y sus permisos
problem-navidrome_no_login = No hay usuario ni contraseña: NAVIDROME_USER y NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome no acepta el usuario y la contraseña de la configuración
problem-llm_no_key = No hay clave, así que no se traduce nada: LLM_API_KEY
problem-llm_key_rejected = El modelo de lenguaje no acepta la clave: revisa LLM_API_KEY
problem-llm_no_answer = El modelo de lenguaje no responde
problem-budget_without_prices = Sin precios el presupuesto no sirve: define LLM_PRICE_INPUT y LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Ningún servicio de letras responde
problem-disk_low = El disco se está llenando
problem-backup_missing = No hay ninguna copia de los últimos dos días
problem-backup_unreadable = No se pudo leer la última copia. Haz una nueva y revisa el disco.
problem-offsite_no_answer = El servicio que envía las copias no responde
problem-offsite_failed = No se pudo enviar la última copia. Los detalles están en el registro del servidor.
problem-unexpected = Algo ha salido mal. Los detalles están en el registro del servidor.
problem-unknown = No ha funcionado: { $detail }

## Eliminar de la biblioteca

delete-button = Eliminar
cancel-button = Cancelar
invitation-share = Aquí tienes acceso a mi biblioteca musical. Abre el enlace y pulsa Iniciar.
share-button = Compartir
revoke-button = Anular
deletion-title = ¿Eliminar de la biblioteca?
deletion-tracks = Pistas: { $count }
deletion-frees = Libera { $size }
deletion-shared = { $size } seguirán ocupados: los mismos archivos se usan en otra carpeta
deletion-unknown = Pistas que se quedan porque Ownify no conoce sus archivos: { $count }
deletion-others = Otro usuario también lo pidió: desaparece para ambos
deletion-final = Los archivos se borran del disco con sus letras. No se puede deshacer.
deletion-done = Pistas eliminadas: { $count } · liberados { $size }
deletion-failed = No se pudo eliminar: { $titles }
deletion-mark = Eliminado de la biblioteca
lyrics-replace-question = Esta letra se corrigió a mano. Una nueva búsqueda la reemplaza y las correcciones se pierden.
lyrics-replace-button = Reemplazar
lyrics-edited-left = Corregidas a mano, sin cambios: { $count }
storage-title = Almacenamiento
storage-free = { $free } libres de { $total }
disk-low-title = Queda poco espacio en el disco

## Límites de una persona

limit-requests = Solicitudes al día
limit-active = Solicitudes a la vez
limit-tokens = Tokens de traducción al día
limit-budget = Presupuesto diario del modelo
limit-none = sin límite

## What works and what is not set up; a check is named by the last word of its id

checks-title = Comprobación de la configuración
checks-all-good = Todo está configurado
checks-problems = Problemas: { $count }
# A service nobody switched on
checks-off = desactivado
check-bot = Bot de Telegram
check-database = Base de datos
check-translation = Traducción
check-lyrics = Búsqueda de letras
check-disk = Espacio en disco
check-backups = Copias de seguridad
# Copies of the backups in the cloud or on another computer
check-offsite = Copias fuera de este equipo

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Modelo de lenguaje
usage-today = Hoy
usage-week = Esta semana
usage-month = Este mes
# How often the language model was asked
usage-calls = Llamadas: { $count }
usage-tokens = Tokens: { $count }
usage-everyone = Todos
usage-budget = Presupuesto de hoy: { $spent } de { $budget }
usage-no-prices = El coste se conoce cuando LLM_PRICE_INPUT y LLM_PRICE_OUTPUT están definidos en el servidor.
usage-by-person = Por persona este mes
usage-by-module = Por módulo este mes
usage-by-model = Por modelo este mes
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Unos { $tokens } tokens

## Long silence at the ends of tracks

silence-at-start = Silencio al principio: { $length }
silence-at-end = Silencio al final: { $length }
silence-trim-button = Recortar
silence-leave-button = Dejar

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Dispositivos
# Under the title
devices-hint = Dónde has iniciado sesión fuera de Telegram
# Instead of the list
devices-none = No has iniciado sesión en ningún sitio fuera de Telegram.
# $date: "Jan 10, 2026"
device-last-used = Último uso: { $date }
# Shows a code that is typed on the new device
device-add-button = Añadir dispositivo
# Ends the session on a device; also on the page of the browser itself
device-end-button = Cerrar sesión
# $name: "Firefox on Linux"
device-end-question = ¿Cerrar la sesión en este dispositivo: { $name }?
# Under the code
device-code-hint = Abre Ownify en el nuevo dispositivo y escribe allí este código. Funciona una vez, durante 10 minutos. No se lo des a nadie: abre tu cuenta.
# Signing in on a device
problem-code_invalid = Este código es incorrecto, ya se usó o ha caducado. Pide uno nuevo.
problem-too_many_devices = Ya tienes el máximo de dispositivos. Cierra antes la sesión en uno de ellos.
# HTTPS is the encrypted way to open a site
problem-insecure_address = En un navegador solo se inicia sesión por HTTPS. Abre Ownify con su dirección que empieza por https://
problem-telegram_only = Esto solo funciona en Telegram
problem-device_not_found = La sesión en este dispositivo ya está cerrada
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Esto no vino de una página de Ownify. Recarga la página e inténtalo de nuevo.
# $name: "Firefox on Linux"
device-ended = Sesión cerrada: { $name }
