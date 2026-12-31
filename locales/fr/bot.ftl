### Messages du bot Telegram. HTML de Telegram : seulement <b>, <i> et <code>;
### "<", ">" et "&" hors balises s'écrivent &lt; &gt; &amp;

bot-description =
    🎵 Ownify prend soin de votre bibliothèque musicale : paroles synchronisées avec traduction, volume homogène et une bibliothèque pratique dans la Mini App.

    Un bot privé : il ne répond qu’aux personnes autorisées par son propriétaire.
bot-short-description = Votre bibliothèque musicale : paroles synchronisées, traduction, volume homogène.

start-text =
    🎵 <b>Bienvenue sur Ownify !</b>

    Ownify prend soin de votre bibliothèque musicale : paroles synchronisées et leur traduction, volume homogène, bibliothèque pratique dans la Mini App.

help-text =
    📖 <b>Commandes :</b>
    /start — message de bienvenue
    /help — cette aide
    /library — ouvrir la bibliothèque dans la Mini App
    /artist <code>nom</code> — à propos d’un artiste
    /status — état de votre dernière demande
    /status <code>id</code> — état d’une demande précise
    /history — vos demandes ; <code>/history kino</code> pour en trouver une
    /queue — ce qui est en cours pour tout le monde
    /retranslate <code>id</code> [force] [lang:xx] — retraiter les paroles d’une demande
    /lyrics <code>id</code> <code>morceau</code> — afficher les paroles d’un morceau
    /retrylyrics <code>id</code> <code>morceau</code> — retraduire un seul morceau
    /scan — ajouter les nouveaux dossiers de la bibliothèque
    /stats — la bibliothèque en chiffres
    /coverage — quelle part de la bibliothèque a des paroles
    /cost — ce que coûte le modèle de langage
    /settings — vos paramètres de traduction, de langue et de thème
    /devices — navigateurs et programmes où vous êtes connecté

    🎶 Pour ajouter de la musique, placez-la dans le dossier de la bibliothèque, puis envoyez /scan (ou attendez le prochain scan).

invitation-accepted = 👋 Vous avez maintenant accès.
invitation-known = Vous avez déjà accès : le lien peut encore servir à quelqu’un d’autre.
invitation-text =
    🔗 <b>Invitation</b>

    { $link }

    Une personne peut utiliser ce lien jusqu’au { $date }. Il ne sera plus affiché.
invitation-revoked = 🔗 Invitation révoquée : le lien ne fonctionne plus.
help-invite = 🔗 /invite — un lien qui donne accès à une personne de plus (vous êtes administrateur)
help-doctor = 🩺 /doctor — ce qui marche et ce qui n’est pas configuré

## Réponses communes à toutes les commandes

unknown-message = 🤔 Je ne comprends pas ce message. Voici ce que je sais faire : /help
backend-down = 🛠 Le serveur est indisponible. Réessayez plus tard.
unexpected-error = 💥 Erreur inattendue. Elle a été consignée dans le journal.
invalid-selection-alert = Choix non valide
something-wrong-alert = Une erreur s’est produite
button-expired-alert = Ce bouton ne fonctionne plus
unknown-error = Erreur inconnue
list-separator = { ", " }
and-more = … et { $count } de plus

## Menu des commandes dans Telegram

start-command = Message de bienvenue
help-command = Aide et syntaxe des commandes
library-command = Ouvrir la bibliothèque dans la Mini App
artist-command = &lt;nom&gt; — à propos d’un artiste
status-command = [id] — état de la demande (par défaut : la dernière)
history-command = Vos demandes récentes
queue-command = Ce qui est en cours pour tout le monde
scan-command = Ajouter les nouveaux dossiers de la bibliothèque
stats-command = Statistiques de la bibliothèque
coverage-command = Quelle part de la bibliothèque a des paroles
cost-command = Ce que coûte le modèle de langage
doctor-command = Ce qui marche et ce qui n’est pas configuré
retranslate-command = &lt;id&gt; [force] [lang:code] — retraiter les paroles
lyrics-command = &lt;id&gt; &lt;morceau&gt; — afficher les paroles
retrylyrics-command = &lt;id&gt; &lt;morceau&gt; — retraduire un morceau
settings-command = Traduction, langue, thème

## La Mini App

library-menu-button = 📚 Bibliothèque
library-open = 📚 Votre bibliothèque dans la Mini App. Touchez le bouton ci-dessous pour l’ouvrir.
library-open-button = 📚 Ouvrir la bibliothèque
library-not-configured = 🛠 La Mini App n’est pas configurée. Renseignez MINI_APP_URL dans le fichier .env du serveur.

## Artiste: /artist

artist-button = 🎤 À propos de l’artiste
artist-looking-up = 🎤 Recherche d’informations sur l’artiste…
artist-unknown = On ne sait encore rien de cet artiste.
artist-open-button = 📚 Voir dans la bibliothèque
remote-open-button = 📱 Ouvrir
remote-more-button = 🧩 Plus
remote-started-alert = 🧩 C’est lancé. Le résultat arrivera dans un message.
remote-settings-text = Touchez une valeur pour la modifier.
artist-usage-name = nom

## Statistiques de la bibliothèque: /stats

stats-title = 📚 Votre bibliothèque
stats-catalog-down = ⚠️ Navidrome n’a pas répondu : pas d’albums ni de genres pour l’instant
weekly-hint = Et si vous l’écoutiez ?
night-title = 🌙 <b>Pendant les heures calmes</b>

clearcache-title = 🧹 Ce que le serveur garde en mémoire
clearcache-lyrics-hint = Les paroles trouvées sur Internet. Sans elles, la prochaine recherche interrogera à nouveau les services de paroles.
clearcache-translations-hint = Les traductions terminées. Sans elles, les mêmes chansons seront payées à nouveau.
clearcache-lyrics-button = Vider les paroles
clearcache-translations-button = Vider les traductions
clearcache-done =
    🧹 { $count ->
        [one] { $count } entrée supprimée
        [many] { $count } d’entrées supprimées
       *[other] { $count } entrées supprimées
    }

## Scan de la bibliothèque

scan-started = 🔎 Scan de la bibliothèque en cours… Je vous dirai ce que je trouve.
scan-nothing-new = 📚 Scan de la bibliothèque : rien de nouveau.
scan-added =
    { $count ->
        [one] 📚 Scan de la bibliothèque : { $count } nouveau dossier ajouté.
       *[other] 📚 Scan de la bibliothèque : { $count } nouveaux dossiers ajoutés.
    }
scan-single-track = Morceau seul
scan-next = 🔎 Les paroles et le volume suivront pour chaque dossier.
scan-settling =
    { $count ->
        [one] ⏳ { $count } dossier est encore en cours de copie — le prochain scan l’ajoutera.
       *[other] ⏳ { $count } dossiers sont encore en cours de copie — le prochain scan les ajoutera.
    }
scan-finished =
    { $count ->
        [one] ✅ Scan de la bibliothèque terminé : { $count } dossier prêt, paroles et volume compris.
       *[other] ✅ Scan de la bibliothèque terminé : { $count } dossiers prêts, paroles et volume compris.
    }
scan-failed = ⚠️ Dont en échec : { $count } — voir /history.
inbox-title = 📥 Import terminé
inbox-nothing-new = 📥 Import terminé : rien de nouveau
inbox-tracks = Nouveaux titres : { $count }
inbox-present = Déjà dans la bibliothèque : { $count }
inbox-left = ⚠️ Laissés de côté : { $count }. La Mini App indique pourquoi.
inbox-stopped-cancelled = ⏹ L’import a été arrêté.
inbox-stopped-disk-full = ⚠️ L’import s’est interrompu : le disque est presque plein.
inbox-stopped-failed = ⚠️ L’import s’est interrompu à cause d’une erreur.

## Demandes : /status et /history

status-queued = En attente
status-queued-emoji = ⏳
status-importing = Importation en cours
status-importing-emoji = 📚
status-imported = Importation terminée, traitement des paroles
status-imported-emoji = 📥
status-processing_lyrics = Traitement des paroles
status-processing_lyrics-emoji = 📝
status-completed = Terminé
status-completed-emoji = ✅
status-completed_partial = Terminé en partie
status-completed_partial-emoji = ✅
status-failed = Échec
status-failed-emoji = ❌
status-cancelled = Annulé
status-cancelled-emoji = 🚫
request-status = ℹ️ État : { $status }
request-status-usage = Utilisation : <code>/status</code> — votre dernière demande, ou <code>/status &lt;id de la demande&gt;</code> — l’id de 32 caractères indiqué sur la fiche de la demande.
no-requests = 📭 Vous n’avez encore aucune demande.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Aucun résultat.
history-page = Page { $page } sur { $pages }
queue-title = ⏳ <b>En cours pour tout le monde</b>
queue-empty = ✅ Rien n’est en cours pour le moment.
queue-percent = { $percent } %
queue-own = 👤 vous
queue-more = … et { $count } de plus

## Shared links

shared-gone = Absent de la bibliothèque pour le moment.
shared-request-button = ➕ Demander
shared-requested = ⏳ Demande acceptée.
retry-button = 🔁 Réessayer
retry-started = 🔁 Nouvel essai…
status-delete-button = 🗑 Supprimer de la bibliothèque
deletion-ask-again = Cette question est ancienne : vérifiez encore une fois
request-failed = ❌ La demande a échoué à l’étape <i>{ $stage }</i> : { $error }
lossy-format = ⚠️ Format avec perte : { $format }
lossy-format-unknown = ⚠️ Format avec perte

## Paroles d'un morceau : ce qu'elles sont devenues

lyrics-status-pending = en attente
lyrics-status-not_found = paroles introuvables
lyrics-status-translated = paroles traduites
lyrics-status-translated_low_quality = paroles traduites en partie
lyrics-status-failed = échec
lyrics-status-instrumental = instrumental
lyrics-status-untranslated = paroles non traduites

## Traitement des paroles

lyrics-started =
    { $count ->
        [one] 🔎 Recherche et traduction des paroles : <b>{ $artist } — { $title }</b> <i>({ $count } morceau)</i>
       *[other] 🔎 Recherche et traduction des paroles : <b>{ $artist } — { $title }</b> <i>({ $count } morceaux)</i>
    }
retranslation-complete = 🔄 Nouvelle traduction terminée.
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b> : { $count } morceau enregistré ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b> : { $count } morceaux enregistrés ({ $details })
    }
lyrics-kind-synced = paroles synchronisées
lyrics-kind-plain = paroles non synchronisées
lyrics-kind-mixed = { $synced } avec synchronisation, { $plain } sans
lyrics-count-instrumental =
    { $count ->
        [one] { $count } instrumental
       *[other] { $count } instrumentaux
    }
lyrics-count-translated =
    { $count ->
        [one] { $count } traduit
       *[other] { $count } traduits
    }
lyrics-all-translated = avec traduction
lyrics-problems = ⚠️ { $not_found } sans paroles, { $failed } en échec
lyrics-problems-partial = ⚠️ { $not_found } sans paroles, { $failed } en échec, { $partial } avec traduction partielle
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ Il manque { $count } morceau de l’album
       *[other] ⚠️ Il manque { $count } morceaux de l’album
    }
lyrics-untranslated = 🌐 { $count } sans traduction — paroles originales enregistrées
translate-tracks-button =
    { $count ->
        [one] 🌐 Traduire ({ $count } morceau)
       *[other] 🌐 Traduire ({ $count } morceaux)
    }
lyrics-track-retried =
    🔄 Morceau { $number } retraité : { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate

command-usage =
    Utilisation : { $usage }

    Exemple : { $example }
command-usage-examples =
    Utilisation : { $usage }

    Exemples :
    { $examples }
lyrics-preview =
    🎤 { $title } ({ $number })
    État : { $status } · Langue : { $language }
lyrics-unknown = inconnu
lyrics-truncated = ⋯ paroles tronquées
lyrics-retry-started = 🔄 Nouvelle traduction du morceau { $number } de <code>{ $id }</code>. Je vous préviendrai quand ce sera prêt.
retranslate-started =
    { $count ->
        [one] 🔄 Nouvelle traduction lancée pour <code>{ $id }</code> : { $count } morceau en attente (déjà à jour : { $skipped }). Je vous préviendrai quand ce sera prêt.
       *[other] 🔄 Nouvelle traduction lancée pour <code>{ $id }</code> : { $count } morceaux en attente (déjà à jour : { $skipped }). Je vous préviendrai quand ce sera prêt.
    }
choose-language = 🌐 Choisissez la langue de traduction :
retranslate-all-button = ⚡ Tout retraduire

## /settings

settings-title = ⚙️ <b>Paramètres</b>
settings-default-mark = <i>par défaut</i>
settings-translation =
    { $value ->
        [manual] 🌐 Traduction : manuelle (bouton « 🌐 Traduire »)
        [off] 🌐 Traduction : désactivée
       *[auto] 🌐 Traduction : automatique
    }
settings-translation-locked = 🌐 Traduction : désactivée — { $reason }
settings-language = 🗣 Langue : { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Paroles : original + traduction
       *[translated] 📝 Paroles : traduction seule
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanisation CJC : activée
       *[off] 🈁 Romanisation CJC : désactivée
    }
settings-quiet = 🌙 Heures calmes : { $hours }
settings-quiet-off = désactivées
settings-interface = 🌍 Interface : { $language }
settings-interface-follows = <i>comme dans Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Thème de la Mini App : clair
        [dark] 🎨 Thème de la Mini App : sombre
       *[system] 🎨 Thème de la Mini App : comme sur l’appareil
    }
settings-translation-button =
    { $target ->
        [manual] 🌐 Traduire manuellement
       *[auto] 🌐 Traduire automatiquement
    }
settings-language-button = 🗣 Langue
settings-mode-button = 📝 Paroles
settings-messages-button = 🔔 Messages
settings-romanize-button =
    { $target ->
        [on] 🈁 Romanisation : oui
       *[off] 🈁 Romanisation : non
    }
settings-interface-button = 🌍 Interface
settings-interface-telegram-button = Comme dans Telegram
settings-default-button = ↩️ Par défaut
settings-back-button = ‹ Retour
settings-saved-alert = ✅ Enregistré
settings-language-menu =
    🗣 <b>Langue de traduction</b>
    Choisissez-en une ci-dessous ou envoyez <code>/settings language xx</code> avec n’importe quel code à deux lettres.
settings-language-usage = Utilisation : <code>/settings language xx</code> — un code de langue à deux lettres, par exemple <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Paroles</b>
    La traduction seule, ou la ligne originale avec sa traduction ?
settings-mode-translated-button = Traduction seule
settings-mode-bilingual-button = Original + traduction
settings-messages-menu =
    🔔 <b>Messages</b>
    Touchez un type pour l’activer ou le désactiver. Les questions et les échecs arrivent toujours.

    🌙 Pendant les heures calmes, seules les questions arrivent, sans son. Le reste attend un seul message le matin. L’heure est celle du serveur.
settings-interface-menu =
    🌍 <b>Interface</b>
    La langue du bot et de la Mini App, et le thème de la Mini App.
settings-interface-machine = * traduction automatique : certaines phrases peuvent sembler étranges
settings-theme-system-button = 📱 Comme sur l’appareil
settings-theme-light-button = ☀️ Clair
settings-theme-dark-button = 🌙 Sombre
server-button = 🛠 Serveur
server-title =
    🛠 <b>Serveur</b>
    Ces réglages s’appliquent à tout le monde.
server-translation =
    { $value ->
        [on] 🌐 Traduction : activée
       *[off] 🌐 Traduction : désactivée
    }
server-translation-button =
    { $target ->
        [on] 🌐 Activer la traduction
       *[off] 🌐 Désactiver la traduction
    }
server-defaults-title = Tant que la personne n’a rien choisi :
server-language-as-interface = comme l’interface
server-language-menu =
    🗣 <b>Langue de traduction</b>
    Pour les personnes qui n’en ont pas choisi.
server-interface-menu =
    🌍 <b>Interface</b>
    Pour les personnes dont Telegram est dans une langue absente d’Ownify.
server-limits-button = 🚦 Limites
server-limits-menu =
    🚦 <b>Limites</b>
    Pour tout le monde sauf les administrateurs.
server-limit-line = { $name } : { $value }
# Above the budget: it holds for everybody together
server-budget-note = Pour tout le serveur :

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Paroles de la bibliothèque</b>
coverage-synced = Synchronisées
# Lyrics without a time for the lines
coverage-plain = Non synchronisées
coverage-instrumental = Instrumentaux
coverage-missing = Sans paroles
coverage-translated = Traduites
# Above the names of the lyrics services
coverage-providers = D’où elles viennent
coverage-empty = Il n’y a pas encore de morceaux à compter.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>{ $percent } % du budget du jour du modèle de langage est dépensé</b> : { $spent } sur { $budget }
budget-spent = 💸 <b>Le budget du jour du modèle de langage est épuisé</b> : { $spent } sur { $budget }. Les nouvelles paroles restent dans la langue d’origine jusqu’à demain.
service-degraded = 🔴 <b>{ $name }</b> : ne marche pas
service-recovered = 🟢 <b>{ $name }</b> : marche de nouveau
service-was-down = En panne : { $minutes } min

## Long silence was found

silence-title = Long silence
silence-question = Le couper ? La musique ne change pas, mais ce qui est coupé est perdu.
silence-working = Découpe en cours…
silence-trimmed = C’est fait : { $length } de silence en moins
silence-failed = Impossible de couper : { $titles }
silence-left = Le silence reste. La question ne sera plus posée.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Où vous êtes connecté hors de Telegram
# Answer in a group
devices-private = 🔐 Les appareils ne s’affichent que dans une conversation privée avec moi.
# Above the code
device-code-title = Code pour un nouvel appareil
# Of the server, or of the new device: "192.0.2.1"
device-address = Adresse : { $address }
# Replaces the message with the code
device-code-gone = 🔑 Le code affiché ici ne fonctionne plus. Un nouveau : /devices
device-signed-in = Connexion sur un nouvel appareil
# Signs the new device out
device-not-me-button = Ce n’était pas moi
# To an administrator. $count is at least 100
device-codes-guessed = Quelqu’un essaie des codes de connexion : { $count } codes faux en quelques minutes. Impossible d’en deviner un ainsi, mais si cela continue, regardez qui interroge votre serveur.
