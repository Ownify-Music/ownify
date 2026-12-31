### Messages of the Telegram bot. Telegram HTML: only <b>, <i> and <code>;
### "<", ">" and "&" that are not markup are written &lt; &gt; &amp;

# What the bot is: shown in an empty chat, before the first message. No markup.
bot-description =
    🎵 Ownify looks after your own music library: synced lyrics with translation, even loudness, and a convenient library in the Mini App.

    A private bot: it answers only the people its owner let in.
# One line in the bot's profile and when it is shared. No markup.
bot-short-description = Your music library: synced lyrics, translation, even loudness.

# Answer to /start
start-text =
    🎵 <b>Welcome to Ownify!</b>

    Ownify looks after your music library: synced lyrics and their translation, loudness, a convenient library in the Mini App.

# Answer to /help. Words in <code> after a command are values the user types;
# "force" and "lang:xx" are typed as they are.
help-text =
    📖 <b>Commands:</b>
    /start — welcome message
    /help — this help
    /library — open the Mini App library
    /artist <code>name</code> — about an artist
    /status — status of your latest request
    /status <code>id</code> — status of a specific request
    /history — your requests; <code>/history kino</code> finds one
    /queue — what is under way for everyone
    /retranslate <code>id</code> [force] [lang:xx] — re-run lyrics for a request
    /lyrics <code>id</code> <code>track</code> — preview a track's lyrics
    /retrylyrics <code>id</code> <code>track</code> — re-translate a single track
    /scan — add new folders of the library
    /stats — the library in numbers
    /coverage — how much of the library has lyrics
    /cost — what the language model costs
    /settings — your translation, language and theme settings
    /devices — browsers and programs you are signed in with

    🎶 To add music, put it into the library folder, then /scan (or wait for the next scan).

## A link that gives access, opened by the person it was sent to

invitation-accepted = 👋 You have access now.
invitation-known = You have access already: the link still works for somebody else.
invitation-text =
    🔗 <b>Invitation</b>

    { $link }

    One person can use this link until { $date }. It is not shown again.
invitation-revoked = 🔗 The invitation is revoked: its link no longer works.
# Added to /help for administrators
help-invite = 🔗 /invite — a link that lets one more person in (you are an administrator)
help-doctor = 🩺 /doctor — what works and what is not set up

## Answers any command can give

unknown-message = 🤔 I don't understand this message. Here is what I can do: /help
backend-down = 🛠 Backend is unavailable. Please try again later.
unexpected-error = 💥 Unexpected error. The issue has been logged.
invalid-selection-alert = Invalid selection
something-wrong-alert = Something went wrong
# A button of an old message
button-expired-alert = This button no longer works
# Stands for the reason of a failure that was not recorded
unknown-error = Unknown error
# Between the items of a list: "synced lyrics, 2 instrumental"
list-separator = { ", " }
# Closes a list that was cut
and-more = …and { $count } more

## Menu of commands in Telegram. Words in <…> and […] are typed by the
## user after the command; […] may be left out.

start-command = Welcome message
help-command = Help &amp; command syntax
library-command = Open the Mini App library
artist-command = &lt;name&gt; — about an artist
status-command = [id] — status of request (default: latest)
history-command = List your recent requests
queue-command = What is under way for everyone
scan-command = Add new folders of the library
stats-command = Library statistics
coverage-command = How much of the library has lyrics
cost-command = What the language model costs
doctor-command = What works and what is not set up
retranslate-command = &lt;id&gt; [force] [lang:code] — re-run lyrics
lyrics-command = &lt;id&gt; &lt;track&gt; — preview a track's lyrics
retrylyrics-command = &lt;id&gt; &lt;track&gt; — re-run one track
settings-command = Translation, language, theme

## The Mini App

# Next to the message field; at most 24 characters
library-menu-button = 📚 Library
library-open = 📚 Your library, visually. Tap below to open the Mini App.
library-open-button = 📚 Open Library
library-not-configured = 🛠 The Mini App is not configured. Set MINI_APP_URL in the server's .env.

## Artist: /artist

artist-button = 🎤 About the artist
artist-looking-up = 🎤 Looking up the artist…
artist-unknown = Nothing is known about this artist yet.
artist-open-button = 📚 Open in library
# A module (a part in a container of its own) finished; opens its page in the Mini App
remote-open-button = 📱 Open
remote-more-button = 🧩 More
remote-started-alert = 🧩 Started. The result will come as a message.
remote-settings-text = Tap a value to change it.
artist-usage-name = name

## Library statistics: /stats

stats-title = 📚 Your library
stats-catalog-down = ⚠️ Navidrome did not answer: no albums and genres for now
# Under the name of an album of the library
weekly-hint = Maybe it’s time to listen to it?
# Above the messages that waited for the end of the quiet hours
night-title = 🌙 <b>While it was quiet</b>

## /clearcache: found lyrics and translations are remembered; the owner may
## empty both. Files in the library do not change.

clearcache-title = 🧹 What the server remembers
clearcache-lyrics-hint = Lyrics found on the internet. Without them the next search asks the lyrics services again.
clearcache-translations-hint = Finished translations. Without them the same songs are paid for again.
clearcache-lyrics-button = Clear lyrics
clearcache-translations-button = Clear translations
clearcache-done =
    🧹 { $count ->
        [one] { $count } entry removed
       *[other] { $count } entries removed
    }

## Library scan

scan-started = 🔎 Scanning the library… I'll report what I find.
scan-nothing-new = 📚 Library scan: nothing new.
scan-added =
    { $count ->
        [one] 📚 Library scan: { $count } new folder added.
       *[other] 📚 Library scan: { $count } new folders added.
    }
# Instead of an album's name
scan-single-track = Single track
scan-next = 🔎 Lyrics and loudness follow for each.
scan-settling =
    { $count ->
        [one] ⏳ { $count } folder is still being copied — the next scan adds it.
       *[other] ⏳ { $count } folders are still being copied — the next scan adds them.
    }
scan-finished =
    { $count ->
        [one] ✅ Library scan finished: { $count } folder ready — lyrics and loudness done.
       *[other] ✅ Library scan finished: { $count } folders ready — lyrics and loudness done.
    }
scan-failed = ⚠️ { $count } of them failed — see /history.
inbox-title = 📥 Import finished
inbox-nothing-new = 📥 Import finished: nothing new
inbox-tracks = New tracks: { $count }
inbox-present = In the library already: { $count }
inbox-left = ⚠️ Left out: { $count }. The Mini App tells why.
inbox-stopped-cancelled = ⏹ The import was stopped.
inbox-stopped-disk-full = ⚠️ The import stopped: the disk is almost full.
inbox-stopped-failed = ⚠️ The import stopped because of an error.

## Requests: /status and /history. The end of a status id is the backend's
## status; its -emoji stands before it and before the titles in /history.

status-queued = Queued
status-queued-emoji = ⏳
status-importing = Importing
status-importing-emoji = 📚
status-imported = Imported, processing lyrics
status-imported-emoji = 📥
status-processing_lyrics = Processing lyrics
status-processing_lyrics-emoji = 📝
status-completed = Completed
status-completed-emoji = ✅
status-completed_partial = Completed (partial)
status-completed_partial-emoji = ✅
status-failed = Failed
status-failed-emoji = ❌
status-cancelled = Cancelled
status-cancelled-emoji = 🚫
# A status this version does not know
request-status = ℹ️ Status: { $status }
request-status-usage = Usage: <code>/status</code> — your latest request, or <code>/status &lt;request id&gt;</code> — the 32-character id from a request card.
no-requests = 📭 You have no requests yet.
history-search = 🔎 <code>{ $query }</code>
history-nothing-found = Nothing found.
history-page = Page { $page } of { $pages }
# The answer to /queue: the requests of everybody who uses the server
queue-title = ⏳ <b>Under way for everyone</b>
queue-empty = ✅ Nothing is under way right now.
# Progress of a request; $percent is a number
queue-percent = { $percent }%
# In place of a name: this request is your own
queue-own = 👤 you
queue-more = … and { $count } more

## Shared links

# A card somebody shared: its files were deleted
shared-gone = It is not in the library now.
# Asks for a release that somebody shared and whose files are gone
shared-request-button = ➕ Request
shared-requested = ⏳ Request accepted.
retry-button = 🔁 Retry
retry-started = 🔁 Trying again…
status-delete-button = 🗑 Delete from the library
deletion-ask-again = This question is old: please check it once more
# A failure of an older version; $stage and $error are English
request-failed = ❌ Request failed at <i>{ $stage }</i>: { $error }
# $format is a file format like "MP3 320"
lossy-format = ⚠️ Lossy format: { $format }
lossy-format-unknown = ⚠️ Lossy format

## Lyrics of one track: what became of them

lyrics-status-pending = pending
lyrics-status-not_found = no lyrics found
lyrics-status-translated = translated
lyrics-status-translated_low_quality = translated (partial)
lyrics-status-failed = failed
lyrics-status-instrumental = instrumental
lyrics-status-untranslated = not translated

## A run of lyrics

lyrics-started =
    { $count ->
        [one] 🔎 Searching and translating lyrics: <b>{ $artist } — { $title }</b> <i>({ $count } track)</i>
       *[other] 🔎 Searching and translating lyrics: <b>{ $artist } — { $title }</b> <i>({ $count } tracks)</i>
    }
retranslation-complete = 🔄 Re-translation complete.
# $details is a list of the lyrics-kind-… and lyrics-count-… texts below, for
# example "synced lyrics, 2 instrumental, 9 translated"
lyrics-saved =
    { $count ->
        [one] ✅ <b>{ $artist } — { $title }</b>: { $count } track saved ({ $details })
       *[other] ✅ <b>{ $artist } — { $title }</b>: { $count } tracks saved ({ $details })
    }
lyrics-kind-synced = synced lyrics
lyrics-kind-plain = unsynced lyrics
# Numbers of tracks
lyrics-kind-mixed = { $synced } synced, { $plain } unsynced
lyrics-count-instrumental = { $count } instrumental
lyrics-count-translated = { $count } translated
# All tracks were translated
lyrics-all-translated = translated
# Numbers of tracks; either can be 0
lyrics-problems = ⚠️ { $not_found } without lyrics, { $failed } failed
lyrics-problems-partial = ⚠️ { $not_found } without lyrics, { $failed } failed, { $partial } partially translated
lyrics-missing-tracks =
    { $count ->
        [one] ⚠️ { $count } album track missing
       *[other] ⚠️ { $count } album tracks missing
    }
# Number of tracks
lyrics-untranslated = 🌐 { $count } untranslated — original lyrics saved
translate-tracks-button =
    { $count ->
        [one] 🌐 Translate ({ $count } track)
       *[other] 🌐 Translate ({ $count } tracks)
    }
# $status is an emoji and one of the lyrics-status-… texts
lyrics-track-retried =
    🔄 Track { $number } re-translated: { $status }
    <b>{ $artist } — { $album }</b> · { $title }

## /lyrics, /retrylyrics, /retranslate. $usage and $example are commands.

command-usage =
    Usage: { $usage }

    Example: { $example }
command-usage-examples =
    Usage: { $usage }

    Examples:
    { $examples }
# $status is one of the lyrics-status-… texts, $language a language code
lyrics-preview =
    🎤 { $title } ({ $number })
    Status: { $status } · Language: { $language }
# Instead of a language or a status
lyrics-unknown = unknown
# The end of long lyrics was cut
lyrics-truncated = ⋯ truncated
lyrics-retry-started = 🔄 Re-translating track { $number } of <code>{ $id }</code>. I'll notify you when it's done.
retranslate-started =
    { $count ->
        [one] 🔄 Re-translation started for <code>{ $id }</code>: { $count } track queued ({ $skipped } already up to date). I'll notify you when it's done.
       *[other] 🔄 Re-translation started for <code>{ $id }</code>: { $count } tracks queued ({ $skipped } already up to date). I'll notify you when it's done.
    }
choose-language = 🌐 Choose translation language:
retranslate-all-button = ⚡ Force re-translate all

## /settings

settings-title = ⚙️ <b>Settings</b>
# After a setting the user never changed
settings-default-mark = <i>default</i>
settings-translation =
    { $value ->
        [manual] 🌐 Translation: manual (🌐 Translate button)
        [off] 🌐 Translation: off
       *[auto] 🌐 Translation: automatic
    }
# $reason: why the server does not allow it
settings-translation-locked = 🌐 Translation: off — { $reason }
settings-language = 🗣 Language: { $language }
settings-mode =
    { $value ->
        [bilingual] 📝 Lyrics: original + translation
       *[translated] 📝 Lyrics: translation only
    }
settings-romanize =
    { $value ->
        [on] 🈁 Romanize CJK: on
       *[off] 🈁 Romanize CJK: off
    }
# $hours: "23:00–08:00" or settings-quiet-off
settings-quiet = 🌙 Quiet hours: { $hours }
settings-quiet-off = off
settings-interface = 🌍 Interface: { $language }
# After the interface language while the user has not chosen one
settings-interface-follows = <i>as in Telegram</i>
settings-theme =
    { $value ->
        [light] 🎨 Mini App theme: light
        [dark] 🎨 Mini App theme: dark
       *[system] 🎨 Mini App theme: as on the device
    }
# $target is what the button switches to
settings-translation-button =
    { $target ->
        [manual] 🌐 Switch to manual translation
       *[auto] 🌐 Switch to auto translation
    }
settings-language-button = 🗣 Language
settings-mode-button = 📝 Lyrics
settings-messages-button = 🔔 Messages
# $target is what the button switches to
settings-romanize-button =
    { $target ->
        [on] 🈁 Romanize: on
       *[off] 🈁 Romanize: off
    }
settings-interface-button = 🌍 Interface
settings-interface-telegram-button = As in Telegram
settings-default-button = ↩️ Default
settings-back-button = ‹ Back
settings-saved-alert = ✅ Saved
settings-language-menu =
    🗣 <b>Translation language</b>
    Pick one below, or send <code>/settings language xx</code> with any two-letter code.
settings-language-usage = Usage: <code>/settings language xx</code> — a two-letter language code, e.g. <code>/settings language fr</code>
settings-mode-menu =
    📝 <b>Lyrics</b>
    Translation only, or the original line with its translation?
settings-mode-translated-button = Translation only
settings-mode-bilingual-button = Original + translation
settings-messages-menu =
    🔔 <b>Messages</b>
    Tap a kind to switch it on or off. Questions and failures always come.

    🌙 In quiet hours only questions come, without a sound. The rest waits for one message in the morning. The time is the server’s.
settings-interface-menu =
    🌍 <b>Interface</b>
    The language of the bot and the Mini App, and the theme of the Mini App.
settings-interface-machine = * translated by a machine: some phrases may sound odd
settings-theme-system-button = 📱 As on the device
settings-theme-light-button = ☀️ Light
settings-theme-dark-button = 🌙 Dark
server-button = 🛠 Server
server-title =
    🛠 <b>Server</b>
    These settings apply to everyone.
# Whether anybody’s lyrics are translated at all
server-translation =
    { $value ->
        [on] 🌐 Translation: on
       *[off] 🌐 Translation: off
    }
# $target is what the button switches to
server-translation-button =
    { $target ->
        [on] 🌐 Turn translation on
       *[off] 🌐 Turn translation off
    }
# Above the values new people start with
server-defaults-title = Until a person chooses their own:
# The lyrics language of somebody who chose none
server-language-as-interface = as the interface
server-language-menu =
    🗣 <b>Translation language</b>
    For people who have not chosen one.
server-interface-menu =
    🌍 <b>Interface</b>
    For people whose Telegram speaks a language Ownify does not have.
server-limits-button = 🚦 Limits
server-limits-menu =
    🚦 <b>Limits</b>
    For everyone but administrators.
# $name: limit-requests, limit-active or limit-tokens; $value: a number or limit-none
server-limit-line = { $name }: { $value }
# Above the budget: it holds for everybody together
server-budget-note = For the whole server:

## /coverage: tracks of the library by their lyrics

coverage-title = 📝 <b>Lyrics of the library</b>
coverage-synced = Synced
# Lyrics without a time for the lines
coverage-plain = Unsynced
coverage-instrumental = Instrumental
coverage-missing = No lyrics
coverage-translated = Translated
# Above the names of the lyrics services
coverage-providers = Where they came from
coverage-empty = There are no tracks to count yet.

## Messages for administrators; $name is a service: "Navidrome", "Database"

budget-warning = 💸 <b>{ $percent }% of the language model's budget for today is spent</b>: { $spent } of { $budget }
budget-spent = 💸 <b>The language model's budget for today is spent</b>: { $spent } of { $budget }. New lyrics stay in the original until tomorrow.
service-degraded = 🔴 <b>{ $name }</b> does not work
service-recovered = 🟢 <b>{ $name }</b> works again
service-was-down = Was down: { $minutes } min

## Long silence was found

silence-title = Long silence
silence-question = Trim it? The music does not change, but what is cut off is gone for good.
# Shown for a moment after the tap on "Trim"
silence-working = Trimming…
silence-trimmed = Trimmed: { $length } of silence less
silence-failed = Could not be trimmed: { $titles }
silence-left = The silence stays. It will not be offered again.

## Devices: /devices, the code for a new one, and what is told about a sign-in

# Menu of commands
devices-command = Where you are signed in outside Telegram
# Answer in a group
devices-private = 🔐 Devices are shown only in a private chat with me.
# Above the code
device-code-title = Code for a new device
# Of the server, or of the new device: "192.0.2.1"
device-address = Address: { $address }
# Replaces the message with the code
device-code-gone = 🔑 The code that was here no longer works. A new one: /devices
device-signed-in = Signed in on a new device
# Signs the new device out
device-not-me-button = That was not me
# To an administrator. $count is at least 100
device-codes-guessed = Somebody tries sign-in codes: { $count } wrong ones within a few minutes. Guessing one is hopeless, but if this goes on, look at who asks your server.
