### Écrans de la Mini App. Texte brut ; une balise comme <link>…</link> marque
### une partie que l'écran transforme en élément et reste dans la traduction.

## Erreurs

error-unreachable = Ownify ne répond pas. Veuillez réessayer.
error-session-expired = La session a expiré. Rouvrez l’application depuis Telegram.
error-unexpected = Une erreur s’est produite. Veuillez réessayer.

## Étiquettes sur les pochettes (deux mots courts au plus)

cover-hi-res = Hi-Res
cover-lossy = Avec perte

## Page qui n'existe pas

not-found-title = Page introuvable
not-found-hint = Cette partie de l’application est désactivée sur le serveur, ou le lien est ancien.
not-found-home-button = Retour à l’accueil

## Navigation

nav-home = Accueil
nav-library = Bibliothèque
nav-search = Recherche
nav-queue = Demandes
nav-settings = Paramètres

nav-more = Plus

nav-label = Pages de l’application
nav-back = Retour

nav-queue-waiting =
    { $count ->
        [one] { $count } demande attend votre réponse
       *[other] { $count } demandes attendent votre réponse
    }

## À plusieurs endroits

open = Ouvrir
close = Fermer

more-actions = Autres actions
remote-actions-button = Plus
remote-done = Terminé : { $action }
load-more-button = Afficher plus
clear-filters-button = Effacer les filtres
select-button = Sélectionner
selection-count = Sélection : { $count }
names-more = et { $count } de plus
picker-search = Rechercher
picker-nothing = Aucun résultat
search-clear = Effacer la recherche

setting-default = par défaut
setting-reset-button = Rétablir la valeur par défaut

step-of = { $step } sur { $count } · { $name }

## État d'une demande, sur une petite étiquette

request-status-queued = En attente
request-status-importing = Importation
request-status-imported = Importé
request-status-processing_lyrics = Paroles
request-status-completed = Terminé

request-status-completed_partial = Partiel
request-status-failed = Échec
request-status-cancelled = Annulé

## Paroles d'un morceau, sur une petite étiquette

lyrics-chip-translated = Traduites
lyrics-chip-translated_low_quality = Traduites en partie

lyrics-chip-untranslated = Original seul
lyrics-chip-instrumental = Instrumental
lyrics-chip-not_found = Sans paroles
lyrics-chip-pending = En attente
lyrics-chip-failed = Échec

lyrics-synced = synchronisées

track-not-requested = non demandé

## Paroles : ce qu'on peut faire

lyrics-translate-button =
    { $count ->
        [one] Traduire { $count } morceau
       *[other] Traduire { $count } morceaux
    }
lyrics-language-title = Traduire en
lyrics-retry-button = Chercher à nouveau les paroles
lyrics-retry-hint = Recherche à nouveau les paroles introuvables et traduit ce qui n’a pas encore de bonne traduction.
lyrics-replace-title = Remplacer les paroles corrigées ?
lyrics-edited-chip = Modifiées
lyrics-edit-hint = Touchez une ligne pour la corriger
lyrics-line-original = Original
lyrics-line-translation = Traduction
lyrics-line-text = Texte
lyrics-line-saved = Ligne enregistrée
lyrics-line-conflict = Les paroles ont changé entre-temps. La ligne est maintenant :
save-button = Enregistrer
discard-button = Abandonner
discard-title = Fermer sans enregistrer ?
discard-hint = Le texte saisi sera perdu.
lyrics-retranslate-button = Retraduire…
lyrics-retranslate-hint = Traduit à nouveau tous les morceaux, dans la langue de votre choix.
lyrics-run-started =
    { $count ->
        [one] Traitement des paroles de { $count } morceau
       *[other] Traitement des paroles de { $count } morceaux
    }

## Fichiers d'un album

album-gapless = Enchaîné sans blanc

album-not-continuous = Avec pauses

## Accueil

home-greeting = Bonjour, { $name } !

stat-artists =
    { $count ->
        [one] artiste
       *[other] artistes
    }
stat-albums =
    { $count ->
        [one] album
       *[other] albums
    }
stat-tracks =
    { $count ->
        [one] morceau
       *[other] morceaux
    }
home-library-unavailable = Les chiffres de la bibliothèque sont indisponibles
home-library-unavailable-hint = Navidrome n’a pas répondu. Les demandes et les paramètres fonctionnent toujours.
home-in-progress = En cours
home-open-queue = Voir les demandes
home-weekly-open = Le réécouter
home-newest = Derniers albums ajoutés
home-all-albums = Tous les albums

## Bibliothèque

library-title = Bibliothèque

library-views = Éléments à afficher
library-albums = Albums
library-artists = Artistes
library-empty-title = Votre bibliothèque est vide
library-empty-hint = Placez des albums dans le dossier de musique du serveur, puis lancez un scan.
scan-button = Scanner la bibliothèque
scan-running-button = Scan en cours…
library-scan-added =
    { $count ->
        [one] { $count } nouveau dossier ajouté : les paroles et le volume suivront.
       *[other] { $count } nouveaux dossiers ajoutés : les paroles et le volume suivront.
    }
library-scan-nothing-new = Rien de nouveau dans le dossier de la bibliothèque.
library-scan-settling =
    { $count ->
        [one] { $count } dossier est encore en cours de copie : relancez un scan plus tard.
       *[other] { $count } dossiers sont encore en cours de copie : relancez un scan plus tard.
    }

album-order = Ordre des albums
album-order-newest = Récents
album-order-recent = Écoutés récemment

album-order-frequent = Souvent écoutés
album-order-random = Aléatoire
album-order-by-name = A–Z

genre-filter = Genre
genre-any = Tous les genres

quality-filter = Format
quality-any = Tous les formats
quality-hires = Hi-Res
quality-lossless = Sans perte
quality-lossy = Avec perte
albums-none-match = Aucun album ne correspond
albums-none-played = Rien d’écouté pour l’instant
albums-none-played-hint = Les albums apparaissent ici quand le lecteur signale vos écoutes à Navidrome, avec le même compte que celui utilisé par Ownify.

artists-index = Artistes par lettre

## Artiste

artist-in-library = Dans votre bibliothèque
artist-empty = Encore rien de cet artiste
artist-about = À propos de cet artiste
artist-genres-source = Genres : { $source }
artist-library-chip = Dans la bibliothèque
show-more-button = Afficher plus
show-less-button = Afficher moins

## Album

album-label = Album
album-disc = Disque { $number }
album-lyrics-title = Paroles
album-lyrics-untranslated =
    { $count ->
        [one] { $count } morceau avec les paroles originales seules
       *[other] { $count } morceaux avec les paroles originales seules
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } morceau sans paroles
       *[other] { $count } morceaux sans paroles
    }
album-lyrics-complete = Il ne manque rien ici.
album-from-request = Issu de votre demande
album-from-scan = Trouvé par un scan de la bibliothèque
album-open-request = Ouvrir la demande
delete-album-button = Supprimer l’album…
delete-track-button = Supprimer le titre…

## Recherche

search-field = Rechercher dans la bibliothèque

search-field-links = Artiste, album, chanson ou lien
search-button = Rechercher
search-send-link-button = Envoyer le lien
search-too-short = Saisissez au moins { $min } caractères.
search-too-long = Une recherche ne peut pas dépasser { $max } caractères.
search-in-library = Dans votre bibliothèque
search-none-in-library = Rien dans votre bibliothèque.

search-kind-artist = Artiste
search-kind-song = Chanson
search-empty-title = Rechercher dans la bibliothèque
search-empty-hint = Retrouvez les artistes, les albums et les chansons que vous avez déjà.
search-link-hint = La recherche ne prend pas les liens : saisissez un artiste, un album ou une chanson.

## Demandes et historique

queue-views = Demandes à afficher
queue-active = Actives
queue-everyone = Tous
queue-history = Historique
queue-empty-title = Rien en cours
queue-empty-hint = Les importations et le traitement des paroles s’affichent ici.
queue-everyone-empty = Les demandes de tous ceux qui utilisent ce serveur s’affichent ici.
queue-somebody = Quelqu’un
queue-recent = Terminées récemment
queue-all-history = Tout l’historique
queue-select = Sélectionnez une demande
history-field = Artiste ou titre, tout alphabet

history-filter = État
history-any-status = Tous les états
history-none-match = Aucune demande ne correspond
history-empty-title = Aucune demande pour l’instant

## Demande

request-kind-album = Album
request-kind-track = Morceau
request-kind-playlist = Playlist
request-kind-scan = Scan de la bibliothèque
request-open-album-button = Ouvrir dans la bibliothèque
share-title = Partager
share-hint = Seules les personnes ayant accès à ce serveur peuvent ouvrir le lien.
request-retried = La demande a été renvoyée
request-no-tracks = Les morceaux apparaîtront ici une fois dans la bibliothèque.

## Son d'un morceau, tel qu'il a été mesuré

sound-loudness = Volume
sound-track-gain = Gain du morceau
sound-album-gain = Gain de l’album
sound-peak = Crête

sound-padding = Délai / remplissage

sound-silence = Silence, ms
sound-not-analyzed = Le volume n’a pas encore été mesuré.
sound-range = Plage de volume
sound-bit-depth = Profondeur de bits
sound-sample-rate = Fréquence d’échantillonnage
sound-bitrate = Débit binaire
sound-bits = { $value } bits
sound-khz = { $value } kHz
sound-kbps = { $value } kbit/s

## A track of the library

track-position = Piste { $number }
track-position-disc = Piste { $number } · disque { $disc }
track-sound-title = Son
track-sound-analyzed = Analysé
track-sound-pending = Analyse en attente
track-sound-unknown = Non analysé
track-sound-pending-hint = Le fichier est analysé peu après son arrivée.
track-sound-unknown-hint = L’analyse de la bibliothèque n’a pas encore trouvé cet album.
track-gain-hint = Un lecteur compatible ReplayGain ajuste le volume d’autant, pour que toute la musique ait la même intensité.
track-lyrics-all = Afficher tout le texte
track-similar-title = Morceaux similaires
track-similar-source = D’après les données de ListenBrainz
track-in-library = En bibliothèque
track-in-queue = En attente

## Paramètres

settings-group-messages = Notifications
notify-lyrics-hint = Quand ce que vous avez demandé ici est prêt. Les demandes du chat y reçoivent toujours une réponse.
notify-scans-hint = Ce que le scan régulier a trouvé et les longs silences dans les titres
quiet-title = Heures calmes
quiet-hint = Pendant les heures calmes, seules les questions arrivent, sans son. Le reste attend un seul message le matin. L’heure est celle du serveur.
quiet-from = De
quiet-to = À
settings-weekly-hint = Une fois par semaine, un message silencieux sur un album que vous avez peut-être oublié
settings-group-interface = Interface
settings-interface-language = Langue de l’interface
settings-interface-language-hint = L’application et le bot

settings-as-in-telegram = Comme dans Telegram

settings-machine-translated = traduction automatique
settings-look = Thème

theme-system = Système
theme-light = Clair
theme-dark = Sombre
settings-group-lyrics = Paroles
settings-translate = Traduction
settings-translate-hint = Manuelle : les paroles restent en version originale jusqu’à ce que vous touchiez « Traduire ».
translate-auto = Automatique
translate-manual = Manuelle
settings-lyrics-language = Langue des paroles
settings-lyrics-language-hint = Les paroles sont traduites dans cette langue

glossary-title = Glossaire
glossary-about = Mots d’un artiste toujours traduits de la même façon
glossary-lead = Ces termes sont toujours traduits de la même façon pour cet artiste. Ils sont partagés par tous sur ce serveur.
glossary-artist = Artiste
glossary-choose = Choisir un artiste
glossary-terms = Termes : { $count }
glossary-empty = Aucun terme pour l’instant.
glossary-empty-hint = Ajoutez plutôt des noms, des lieux et des images récurrentes.
glossary-add-button = Ajouter un terme
glossary-add-line = Au glossaire
glossary-note = Note (facultatif)
glossary-note-example = tutoiement
glossary-saved = Terme enregistré
glossary-affected = Titres traduits qui le contiennent : { $count }. Retraduisez leurs albums pour l’appliquer.
glossary-hints-title = Traduit de différentes façons
glossary-hints-lead = Ces lignes figurent dans plusieurs titres. Touchez-en une pour en faire un terme.
glossary-delete-title = Supprimer ce terme ?
glossary-delete-hint = Les traductions faites avec lui restent telles quelles.

storage-area-library = Bibliothèque
storage-area-backups = Sauvegardes
storage-area-import = En attente d’import
storage-area-cleanable = Peut être libéré : { $size }
storage-scan = Recherche de nouvelle musique
storage-scan-every = toutes les { $hours } h
storage-scan-manual = au démarrage et à la demande
storage-clean-button = Nettoyer
storage-clean-title = Nettoyer le disque ?
storage-clean-hint = Les fichiers temporaires et les restes de travaux interrompus sont supprimés. La musique de la bibliothèque reste.
storage-clean-done = Libéré : { $size }

server-settings-title = Réglages du serveur
server-settings-hint = Ces réglages s’appliquent à tout le monde.
server-translate-hint = Désactivée : aucune parole n’est traduite.
server-group-defaults = Pour qui n’a rien choisi
server-as-interface = Comme l’interface
server-interface-language-hint = Pour les personnes dont Telegram est dans une langue absente d’Ownify.
server-group-limits = Limites par personne
limit-requests-hint = Une playlist ou un import compte pour une demande.
limit-tokens-hint = Une chanson en utilise environ 2000. Ensuite, les paroles ne sont plus traduites.
limit-as-server = Comme tout le monde : { $value }

settings-group-administration = Administration
people-title = Personnes
people-hint = Qui peut utiliser le bot et la Mini App
people-you-chip = vous
people-admin = Administrateur
people-named = Défini dans la configuration du serveur
people-use-today = Aujourd’hui : demandes { $requests }, jetons de traduction { $tokens }
people-limits-button = Limites
people-limits-title = Limites : { $name }
people-joined = Par invitation, { $date }
people-unnamed = Utilisateur { $id }
people-remove-button = Retirer
people-remove-title = Retirer l’accès à { $name } ?
people-remove-hint = Le bot et la Mini App cesseront de répondre dans la minute. La musique et l’historique restent.
people-removed = Accès retiré : { $name }
invitations-open = Invitations en cours
invitation-until = Jusqu’au { $date }
invitation-made = Créée le { $date }
invitation-made-by = De { $name }, { $date }
invitation-new-button = Nouvelle invitation
invitation-title = Invitation
invitation-hint = Une personne peut utiliser ce lien jusqu’au { $date }. Il ne sera plus affiché.
invitation-revoked-toast = Le lien ne fonctionne plus
link-copy-button = Copier le lien
link-copied = Lien copié
link-no-bot = L’adresse du bot n’est pas encore connue : démarrez le bot et rouvrez cette page.

settings-lines = Lignes
lines-translated = Traduction seule
lines-bilingual = Original + traduction
settings-romanized = Romanisation CJC
settings-romanized-hint = Ajoute la lecture en alphabet latin aux lignes en chinois, japonais et coréen
settings-group-about = À propos
about-version = Version
about-modules = Modules

about-no-modules = aucun
about-changes = Nouveautés
about-changes-button = Liste des changements

## Configuration check

checks-again-button = Vérifier à nouveau
checks-just-now = Vérifié à l’instant
server-budget-hint = Pour tout le serveur. Une fois épuisé, rien n’est traduit jusqu’au lendemain.

## Import of own files

import-title = Import
import-hint = Vos fichiers depuis un dossier du serveur
import-intro = Ownify lit les tags et les noms des fichiers, les range dans la bibliothèque et ajoute paroles et pochettes. Le dossier sur le serveur :
import-open-files-button = Ouvrir les fichiers
import-originals = Fichiers d’origine
import-originals-keep = Garder
import-originals-move = Déplacer
import-originals-keep-hint = Ils restent dans le dossier. Avec la bibliothèque, ils peuvent occuper deux fois plus de place.
import-originals-move-hint = Ils quittent le dossier dès qu’ils sont dans la bibliothèque. Idéal pour une grande collection.
import-translate = Traduire les paroles
import-translate-hint = Consomme des requêtes au modèle de langage. Vous pourrez aussi traduire un album plus tard.
import-start-button = Importer
import-check-button = Vérifier d’abord
import-stop-button = Arrêter
import-checking = Examen des fichiers
import-running = Import en cours
import-cancelled = L’import a été arrêté. Ce qui est déjà dans la bibliothèque y reste.
import-disk-full = L’import s’est interrompu : le disque est presque plein.
import-failed = L’import s’est interrompu à cause d’une erreur.
import-nothing-new = Rien de nouveau dans le dossier.
import-result-check = Simple vérification : rien n’a été modifié
import-result-done = Le dernier import
import-stat-new = Nouveaux
import-stat-present = Déjà là
import-stat-left = Laissés de côté
import-settling = Fichiers encore en cours de copie : { $count }. Relancez l’import un peu plus tard.
import-recognition-failed = Le service qui reconnaît les morceaux à l’oreille n’a pas répondu. Certains fichiers sont peut-être restés sans nom.
import-left-title = Laissés de côté
import-albums-title = Albums et titres
import-reason-conflict = La bibliothèque contient un autre fichier de ce titre. Choisissez quoi faire, puis relancez l’import.
import-reason-unknown = Ni les tags ni le nom ne disent de quel morceau il s’agit.
import-reason-unreadable = Le fichier est abîmé ou n’est pas de la musique.
import-reason-not-replaced = Impossible de remplacer le fichier de la bibliothèque.
import-reason-failed = Impossible d’importer le fichier.
import-decide-skip = Ignorer
import-decide-replace = Remplacer
import-decide-both = Garder les deux

## Trimming a track, and the page of long silence

trim-title = Découpe
trim-hint = Ne gardez qu’une partie du titre, par exemple sans une longue fin.
trim-silence-button = Couper le silence
trim-choose-button = Choisir une partie
trim-start = Début
trim-end = Fin
trim-keep = Il reste : { $start } – { $end } · { $length }
trim-listen-button = Écouter
trim-listen-end-button = Écouter la fin
trim-stop-button = Arrêter
trim-question = Couper le titre ?
trim-question-hint = Sera définitivement coupé : { $length }. Les paroles se décalent avec la musique.
trim-done = C’est fait. Le titre dure maintenant { $length }
silence-page-title = Longs silences
silence-page-hint = Titres qui commencent ou finissent par un long silence. Ce qui est coupé est perdu.
silence-none = Aucun long silence
silence-trim-all-button = Tout couper
silence-all-question = Couper tous ces titres ?
silence-all-hint = Leur long silence sera définitivement coupé.
silence-all-done = Titres coupés : { $count }
silence-all-failed = Impossible à couper : { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Chanter
# What there is: times of every word; a copy without the voice
sing-chip-words = Mot à mot
sing-chip-instrumental = Sans la voix
sing-open-button = Ouvrir le karaoké
sing-remove-words-button = Supprimer le mot à mot…
sing-remove-instrumental-button = Supprimer l’instrumental…
sing-remove-words-question = Supprimer la synchronisation mot à mot ?
sing-remove-instrumental-question = Supprimer la version sans voix ?
sing-remove-hint = Le titre et ses paroles restent. Ce qui est supprimé peut être recréé.
sing-removed = Supprimé
# Instead of the text on the page of singing
sing-no-times = On ne sait pas encore quand chaque ligne est chantée.
# Labels for screen readers
sing-play = Écouter
sing-pause = Pause
sing-position = Position dans le titre
# With or without the voice of the singer
sing-version = Voix du chanteur
sing-without-voice = Sans la voix
sing-with-voice = Avec la voix

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = Cet appareil
# What a device is; also its name when nothing else is known
device-kind-browser = Navigateur
device-kind-program = Programme
device-kind-android = Application Android
# In a browser: a new device is added only from Telegram
device-add-in-telegram = Pour ajouter un appareil, envoyez /devices au bot Ownify dans Telegram.
# $name: "Firefox on Linux"
device-added = Appareil connecté : { $name }
# $time: "9:41"
device-code-left = Encore valable { $time }
device-code-expired = Ce code a expiré.
device-code-new-button = Nouveau code
device-code-copy-button = Copier le code
device-code-copied = Code copié
sign-in-title = Se connecter à Ownify
# Where the code comes from
sign-in-hint = Envoyez /devices au bot Ownify dans Telegram et choisissez « Ajouter un appareil » : il affiche un code.
# Above the field for the code
sign-in-code = Code
# Above the field for the name
sign-in-device = Nom de cet appareil
# "Firefox on Linux"
sign-in-device-name = { $browser } sous { $system }
sign-in-button = Se connecter
