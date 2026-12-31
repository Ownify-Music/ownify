### Textes communs au bot et à la Mini App. Texte brut, sans balises.

retry = Réessayer
unknown = Inconnu
artist-albums =
    { $count ->
        [one] { $count } album dans la bibliothèque
       *[other] { $count } albums dans la bibliothèque
    }
artist-similar = Artistes similaires
album-count =
    { $count ->
        [one] { $count } album
       *[other] { $count } albums
    }
track-count =
    { $count ->
        [one] { $count } morceau
       *[other] { $count } morceaux
    }
artist-count =
    { $count ->
        [one] { $count } artiste
       *[other] { $count } artistes
    }
stats-lyrics = Paroles : { $translated } traduites, { $synced } synchronisées
stats-size = { $size } sur le disque
weekly-title = Album de la semaine
notify-lyrics = Demandes de la Mini App
notify-scans = Scans de la bibliothèque

## Problèmes : pourquoi quelque chose a été refusé ou a échoué. La fin de l'id
## est le code du backend.

problem-auth_invalid = L’accès n’a pas été confirmé. Rouvrez la Mini App depuis Telegram ; si cela ne suffit pas, vérifiez les paramètres du serveur.
problem-user_not_allowed = Vous n’avez pas accès à Ownify
problem-not_owner = Cet élément appartient à un autre utilisateur
problem-admin_only = Seul un administrateur peut le faire
problem-invitation_invalid = Cette invitation n’est plus valable. Demandez-en une autre.
problem-nothing_shared = Ce lien ne mène nulle part : la musique a peut-être été supprimée.
problem-user_not_found = Cette personne n’a plus accès
problem-not_removable = Cette personne figure dans le fichier de configuration du serveur
problem-request_not_found = Cette demande n’existe pas
problem-track_not_found = Ce morceau ne figure pas dans cette demande
problem-lyrics_not_found = Aucune parole enregistrée pour ce morceau
problem-lyrics_changed = Les paroles ont changé entre-temps
problem-lyrics_busy = Les paroles de ce titre sont en cours de traitement
problem-invalid_line = Ce texte ne peut pas figurer sur une ligne des paroles
problem-lyrics_edited = Ces paroles ont été corrigées à la main
problem-lyrics_not_written = Impossible d’écrire le fichier des paroles
problem-invalid_range = Il doit rester au moins 5 secondes du titre, et il faut couper quelque chose
problem-track_changed = Le titre a changé entre-temps. Regardez-le à nouveau.
problem-trim_failed = Impossible de couper le titre. Son fichier est resté tel quel.
problem-invalid_term = Ceci ne peut pas être un terme du glossaire
problem-glossary_full = Cet artiste a déjà le nombre maximal de termes
problem-term_not_found = Ce terme n’existe plus
problem-library_item_not_found = Cet élément n’est pas dans la bibliothèque
problem-artist_not_found = Cet artiste n’existe pas
problem-invalid_request = Quelque chose ne va pas dans votre saisie : vérifiez-la et réessayez
problem-invalid_setting = Cette valeur n’est pas autorisée
problem-already_running =
    { $what ->
        [lyrics] Les paroles sont déjà en cours de traitement : attendez la fin
        [audio] L’analyse du volume est déjà en cours
        [request] La même demande est déjà en cours
        [scan] Un scan de la bibliothèque est déjà en cours : le résultat arrive bientôt
       *[other] C’est déjà en cours
    }
problem-wrong_state = La demande est encore en cours : attendez la fin
problem-not_retryable = Seule une demande qui a échoué peut être relancée
problem-album_busy = Une demande travaille encore sur ces fichiers : attendez la fin
problem-cleanup_running = Le nettoyage est déjà en cours
problem-not_registered = Ownify ne connaît pas encore ces fichiers. Analysez la bibliothèque, puis réessayez
problem-no_tracks = Aucun morceau de cette demande n’est dans la bibliothèque
problem-up_to_date = Les paroles sont déjà à jour
problem-translation_disabled = La traduction est désactivée sur ce serveur
problem-weekly_album_disabled = L’album de la semaine est désactivé sur ce serveur
problem-rate_limited =
    { $seconds ->
        [one] Trop de demandes : réessayez dans { $seconds } seconde
       *[other] Trop de demandes : réessayez dans { $seconds } secondes
    }
problem-daily_limit = Votre limite de demandes par jour est atteinte : { $limit }. Réessayez demain.
problem-active_limit = Demandes en cours à la fois : { $limit } au maximum. Attendez que l’une se termine.
problem-translation_limit = Votre limite de traduction du jour est atteinte. Réessayez demain.
problem-navidrome_unavailable = La bibliothèque musicale (Navidrome) ne répond pas. Réessayez plus tard.
problem-not_ready = Ownify n’est pas encore prêt. Réessayez dans une minute.
problem-extension_unavailable = Ce module ne répond pas. Réessayez plus tard.
problem-extension_refused = Le module ne peut pas faire cela pour le moment
problem-extension_timeout = Le module a mis trop de temps, l’attente a été interrompue. Réessayez.
problem-extension_failed = Le module n’a pas pu terminer. Les détails sont dans son journal.
problem-extension_not_permitted = Le module n’est pas autorisé à faire cela
problem-llm_unavailable = Aucun modèle de langage n’est configuré sur ce serveur
problem-llm_limit_reached = La limite quotidienne du modèle de langage est atteinte. Réessayez demain.
problem-translation_paused = Le budget du modèle pour aujourd’hui est épuisé : rien n’est traduit avant demain
problem-no_answer = Pas de réponse
problem-database_not_writable = Impossible d’écrire dans la base de données : vérifiez le disque et ses droits
problem-navidrome_no_login = Aucun identifiant défini : NAVIDROME_USER et NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome refuse les identifiants de la configuration
problem-llm_no_key = Aucune clé définie, rien n’est donc traduit : LLM_API_KEY
problem-llm_key_rejected = Le modèle de langage refuse la clé : vérifiez LLM_API_KEY
problem-llm_no_answer = Le modèle de langage ne répond pas
problem-budget_without_prices = Sans prix, le budget est sans effet : définissez LLM_PRICE_INPUT et LLM_PRICE_OUTPUT
problem-lyrics_no_answer = Aucun service de paroles ne répond
problem-disk_low = Le disque est presque plein
problem-backup_missing = Aucune sauvegarde ces deux derniers jours
problem-backup_unreadable = La dernière sauvegarde est illisible. Faites-en une nouvelle et vérifiez le disque.
problem-offsite_no_answer = Le service qui envoie les copies ne répond pas
problem-offsite_failed = La dernière copie n’a pas pu être envoyée. Les détails sont dans le journal du serveur.
problem-unexpected = Une erreur s’est produite. Les détails sont dans le journal du serveur.
problem-unknown = Cela n’a pas fonctionné : { $detail }

## Supprimer de la bibliothèque

delete-button = Supprimer
cancel-button = Annuler
invitation-share = Voici votre accès à ma bibliothèque musicale. Ouvrez le lien et appuyez sur Démarrer.
share-button = Partager
revoke-button = Révoquer
deletion-title = Supprimer de la bibliothèque ?
deletion-tracks = Titres : { $count }
deletion-frees = Libère { $size }
deletion-shared = { $size } resteront occupés : les mêmes fichiers servent dans un autre dossier
deletion-unknown = Titres conservés, car Ownify ne connaît pas leurs fichiers : { $count }
deletion-others = Quelqu’un d’autre l’a aussi demandé : ce sera supprimé pour vous deux
deletion-final = Les fichiers sont supprimés du disque avec leurs paroles. C’est irréversible.
deletion-done = Titres supprimés : { $count } · { $size } libérés
deletion-failed = Impossible de supprimer : { $titles }
deletion-mark = Supprimé de la bibliothèque
lyrics-replace-question = Ces paroles ont été corrigées à la main. Une nouvelle recherche les remplace et les corrections sont perdues.
lyrics-replace-button = Remplacer
lyrics-edited-left = Corrigés à la main, laissés tels quels : { $count }
storage-title = Stockage
storage-free = { $free } libres sur { $total }
disk-low-title = Le disque est presque plein

## Limites d’une personne

limit-requests = Demandes par jour
limit-active = Demandes simultanées
limit-tokens = Jetons de traduction par jour
limit-budget = Budget du modèle par jour
limit-none = sans limite

## What works and what is not set up; a check is named by the last word of its id

checks-title = Vérification de la configuration
checks-all-good = Tout est configuré
checks-problems = Problèmes : { $count }
# A service nobody switched on
checks-off = désactivé
check-bot = Bot Telegram
check-database = Base de données
check-translation = Traduction
check-lyrics = Recherche de paroles
check-disk = Espace disque
check-backups = Sauvegardes
# Copies of the backups in the cloud or on another computer
check-offsite = Copies hors de cet ordinateur

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Modèle de langage
usage-today = Aujourd’hui
usage-week = Cette semaine
usage-month = Ce mois-ci
# How often the language model was asked
usage-calls = Appels : { $count }
usage-tokens = Jetons : { $count }
usage-everyone = Tout le monde
usage-budget = Budget du jour : { $spent } sur { $budget }
usage-no-prices = Le coût est connu dès que LLM_PRICE_INPUT et LLM_PRICE_OUTPUT sont définis sur le serveur.
usage-by-person = Par personne ce mois-ci
usage-by-module = Par module ce mois-ci
usage-by-model = Par modèle ce mois-ci
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = Environ { $tokens } jetons

## Long silence at the ends of tracks

silence-at-start = Silence au début : { $length }
silence-at-end = Silence à la fin : { $length }
silence-trim-button = Couper
silence-leave-button = Laisser

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Appareils
# Under the title
devices-hint = Où vous êtes connecté en dehors de Telegram
# Instead of the list
devices-none = Vous n’êtes connecté nulle part en dehors de Telegram.
# $date: "Jan 10, 2026"
device-last-used = Dernière utilisation : { $date }
# Shows a code that is typed on the new device
device-add-button = Ajouter un appareil
# Ends the session on a device; also on the page of the browser itself
device-end-button = Déconnecter
# $name: "Firefox on Linux"
device-end-question = Se déconnecter de cet appareil : { $name } ?
# Under the code
device-code-hint = Ouvrez Ownify sur le nouvel appareil et saisissez-y ce code. Il fonctionne une fois, pendant 10 minutes. Ne le donnez à personne : il ouvre votre compte.
# Signing in on a device
problem-code_invalid = Ce code est faux, déjà utilisé ou expiré. Demandez-en un nouveau.
problem-too_many_devices = Le nombre maximal d’appareils est atteint. Déconnectez-en d’abord un.
# HTTPS is the encrypted way to open a site
problem-insecure_address = Dans un navigateur, la connexion n’est possible qu’en HTTPS. Ouvrez Ownify par son adresse qui commence par https://
problem-telegram_only = Cela ne fonctionne que dans Telegram
problem-device_not_found = Cet appareil est déjà déconnecté
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = Cela ne vient pas d’une page d’Ownify. Rechargez la page et réessayez.
# $name: "Firefox on Linux"
device-ended = Appareil déconnecté : { $name }
