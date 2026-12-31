### Screens of the Mini App. Plain text; a tag like <link>…</link> marks a
### part the screen turns into an element and stays in every translation.

## Errors

error-unreachable = Ownify is not answering. Please try again.
error-session-expired = Session expired. Reopen the app from Telegram.
error-unexpected = Something went wrong. Please try again.

## Tags on covers (at most two short words)

cover-hi-res = Hi-Res
cover-lossy = Lossy

## Page that does not exist

not-found-title = Page not found
not-found-hint = This part of the app is switched off on the server, or the link is old.
not-found-home-button = Go home

## Navigation

# The names of the app's pages, one short word each
nav-home = Home
nav-library = Library
nav-search = Search
nav-queue = Queue
nav-settings = Settings

# Opens the pages that do not fit into the bar
nav-more = More

# For screen readers: the navigation as a whole
nav-label = Pages of the app
nav-back = Back

# For screen readers: the number on the Queue icon
nav-queue-waiting =
    { $count ->
        [one] { $count } request waits for your answer
       *[other] { $count } requests wait for your answer
    }

## Used in several places

open = Open
close = Close

# The button that opens the list of further actions
more-actions = More actions
# What the containers of the modules can do; $action is the name of what was done
remote-actions-button = More
remote-done = Done: { $action }
load-more-button = Load more
clear-filters-button = Clear filters
# Starts choosing several albums or tracks
select-button = Select
selection-count = Selected: { $count }
# After the first names of a list
names-more = and { $count } more
picker-search = Search
picker-nothing = Nothing matches
search-clear = Clear the search

# Under a setting: the server's value applies, or the user's own can be dropped
setting-default = default
setting-reset-button = Reset to default

# Where a request is: "4 of 7 · Importing"
step-of = { $step } of { $count } · { $name }

## Status of a request, on a small label

request-status-queued = Queued
request-status-importing = Importing
request-status-imported = Imported
request-status-processing_lyrics = Lyrics
request-status-completed = Completed

# Not everything that was asked for arrived
request-status-completed_partial = Partial
request-status-failed = Failed
request-status-cancelled = Cancelled

## Lyrics of a track, on a small label

lyrics-chip-translated = Translated
lyrics-chip-translated_low_quality = Partly translated

# There are lyrics, but no translation
lyrics-chip-untranslated = Original only
lyrics-chip-instrumental = Instrumental
lyrics-chip-not_found = No lyrics found
lyrics-chip-pending = Waiting
lyrics-chip-failed = Failed

# After one of the labels above: "Translated · synced", every line has its time
lyrics-synced = synced

# The track came with the album, the user did not ask for it
track-not-requested = not requested

## Lyrics: what can be done

lyrics-translate-button =
    { $count ->
        [one] Translate { $count } track
       *[other] Translate { $count } tracks
    }
lyrics-language-title = Translate into
lyrics-retry-button = Retry lyrics
lyrics-retry-hint = Looks again for lyrics that were not found and translates what has no good translation yet.
lyrics-replace-title = Replace the corrected lyrics?
# Chip: somebody corrected a line of these lyrics
lyrics-edited-chip = Edited
lyrics-edit-hint = Tap a line to correct it
lyrics-line-original = Original
lyrics-line-translation = Translation
# A line of lyrics that have only one language
lyrics-line-text = Text
lyrics-line-saved = Line saved
# The line as it is now follows
lyrics-line-conflict = The lyrics have changed meanwhile. The line is now:
save-button = Save
discard-button = Discard
discard-title = Leave without saving?
discard-hint = What you typed is lost.
lyrics-retranslate-button = Re-translate…
lyrics-retranslate-hint = Translates every track again, into any language.
lyrics-run-started =
    { $count ->
        [one] Working on the lyrics of { $count } track
       *[other] Working on the lyrics of { $count } tracks
    }

## Files of an album

album-gapless = Gapless album

# The album is not meant to play without pauses
album-not-continuous = Not continuous

## Home

home-greeting = Hi, { $name }!

# Names of the big numbers: the number stands above
stat-artists =
    { $count ->
        [one] artist
       *[other] artists
    }
stat-albums =
    { $count ->
        [one] album
       *[other] albums
    }
stat-tracks =
    { $count ->
        [one] track
       *[other] tracks
    }
home-library-unavailable = Library stats are unavailable
home-library-unavailable-hint = Navidrome did not answer. Requests and settings still work.
home-in-progress = In progress
home-open-queue = Open the queue
home-weekly-open = Revisit it
home-newest = Newest albums
home-all-albums = All albums

## Library

library-title = Library

# For screen readers: the switch between the two lists below
library-views = What to show
library-albums = Albums
library-artists = Artists
library-empty-title = Your library is empty
library-empty-hint = Put albums into the music folder on the server, then scan.
scan-button = Scan library
scan-running-button = Scanning…
library-scan-added =
    { $count ->
        [one] { $count } new folder added: lyrics and loudness follow.
       *[other] { $count } new folders added: lyrics and loudness follow.
    }
library-scan-nothing-new = Nothing new in the library folder.
library-scan-settling =
    { $count ->
        [one] { $count } folder is still being copied: scan again later.
       *[other] { $count } folders are still being copied: scan again later.
    }

# For screen readers: the list of album orders below
album-order = Order of the albums
album-order-newest = Newest
album-order-recent = Recently played

# Albums that are played often
album-order-frequent = Frequent
album-order-random = Random
album-order-by-name = A–Z

# For screen readers: the filter by genre
genre-filter = Genre
genre-any = Any genre

# For screen readers: the filter by format
quality-filter = Format
quality-any = Any format
quality-hires = Hi-Res
quality-lossless = Lossless
quality-lossy = Lossy
albums-none-match = No albums match
albums-none-played = Nothing played yet
albums-none-played-hint = Albums show up here when your player reports plays to Navidrome, under the same account that Ownify uses.

# For screen readers: the letters that jump through the list of artists
artists-index = Artists by letter

## Artist

artist-in-library = In your library
artist-empty = Nothing from this artist yet
artist-about = About this artist
artist-genres-source = Genres: { $source }
artist-library-chip = In library
show-more-button = Show more
show-less-button = Show less

## Album

# The kind of thing on the page, above its title
album-label = Album
album-disc = Disc { $number }
album-lyrics-title = Lyrics
album-lyrics-untranslated =
    { $count ->
        [one] { $count } track has original lyrics only
       *[other] { $count } tracks have original lyrics only
    }
album-lyrics-missing =
    { $count ->
        [one] { $count } track without lyrics
       *[other] { $count } tracks without lyrics
    }
album-lyrics-complete = Nothing is missing here.
album-from-request = From your request
album-from-scan = Found by a library scan
album-open-request = Open request
delete-album-button = Delete album…
delete-track-button = Delete track…

## Search

search-field = Search your library

# In an edition that can also open links to music
search-field-links = Artist, album, song or a link
search-button = Search
search-send-link-button = Send link
search-too-short = Type at least { $min } characters.
search-too-long = A search is at most { $max } characters.
search-in-library = In your library
search-none-in-library = Nothing in your library.

# The kind of a found item, before its details
search-kind-artist = Artist
search-kind-song = Song
search-empty-title = Search your library
search-empty-hint = Find artists, albums and songs you already have.
search-link-hint = Links are not searched: type an artist, an album or a song.

## Queue and history

# For screen readers: the switch between the two lists below
queue-views = Requests to show
queue-active = Active
# The requests of everybody who uses the server
queue-everyone = Everyone
queue-history = History
queue-empty-title = Nothing in flight
queue-empty-hint = Imports and lyrics runs show up here.
queue-everyone-empty = Requests of everyone who uses this server show up here.
# In place of a name that is not known
queue-somebody = Somebody
queue-recent = Recently finished
queue-all-history = All history
queue-select = Select a request
history-field = Artist or title, any script

# For screen readers: the filter by status
history-filter = Status
history-any-status = Any status
history-none-match = No requests match
history-empty-title = No requests yet

## Request

# What was asked for
request-kind-album = Album
request-kind-track = Track
request-kind-playlist = Playlist
request-kind-scan = Library scan
request-open-album-button = Open in library
share-title = Share
share-hint = Only people with access to this server can open the link.
request-retried = The request was sent again
request-no-tracks = The tracks show up here once they are in the library.

## Sound of a track, as it was measured

sound-loudness = Loudness
sound-track-gain = Track gain
sound-album-gain = Album gain
sound-peak = Peak

# Two numbers of samples: silence an encoder adds before and after the sound
sound-padding = Delay / padding

# Two numbers of milliseconds: at the beginning and at the end
sound-silence = Silence, ms
sound-not-analyzed = The loudness is not measured yet.
# How much quiet and loud parts of a track differ (LRA)
sound-range = Loudness range
sound-bit-depth = Bit depth
sound-sample-rate = Sample rate
sound-bitrate = Bitrate
sound-bits = { $value } bit
sound-khz = { $value } kHz
sound-kbps = { $value } kbps

## A track of the library

# Its place on the album
track-position = Track { $number }
track-position-disc = Track { $number } · disc { $disc }
track-sound-title = Sound

# A chip: whether the sound of the file has been measured
track-sound-analyzed = Analyzed
track-sound-pending = Analysis pending
track-sound-unknown = Not analyzed
track-sound-pending-hint = The file is measured soon after it arrives.
track-sound-unknown-hint = The library scan has not found this album yet.
track-gain-hint = A player with ReplayGain turns the volume up or down by this much, so that all music sounds equally loud.
track-lyrics-all = Show the whole text
track-similar-title = Similar tracks
track-similar-source = Based on ListenBrainz data

# A chip on a similar track
track-in-library = In library
track-in-queue = In queue

## Settings

settings-group-messages = Notifications
notify-lyrics-hint = When something you requested here is ready. Requests from the chat are always answered there.
notify-scans-hint = What the regular scan found, and long silence in tracks
quiet-title = Quiet hours
quiet-hint = In quiet hours only questions come, without a sound. The rest waits for one message in the morning. The time is the server’s.
# Labels of the two lists of hours, not seen on the page
quiet-from = From
quiet-to = To
settings-weekly-hint = Once a week, a silent message about an album you may have forgotten
settings-group-interface = Interface
settings-interface-language = Interface language
settings-interface-language-hint = The app and the bot

# A choice in the list of languages: the one Telegram is in
settings-as-in-telegram = As in Telegram

# Under a language nobody has proofread yet
settings-machine-translated = machine-translated
settings-look = Theme

# The theme of the device
theme-system = System
theme-light = Light
theme-dark = Dark
settings-group-lyrics = Lyrics
settings-translate = Translation
settings-translate-hint = Manual: lyrics stay in the original until you tap “Translate”.
translate-auto = Automatic
translate-manual = Manual
settings-lyrics-language = Lyrics language
settings-lyrics-language-hint = Lyrics are translated into it

## Glossary

glossary-title = Glossary
glossary-about = Words of an artist that are always translated the same way
glossary-lead = Terms here are always translated the same way for this artist. Everyone on this server shares them.
glossary-artist = Artist
glossary-choose = Choose an artist
# Under an artist in the list to choose from
glossary-terms = Terms: { $count }
glossary-empty = No terms yet.
glossary-empty-hint = Names, places and recurring images are worth adding.
glossary-add-button = Add term
# Button in the editor of a line: opens the glossary of the artist
glossary-add-line = Add to glossary
glossary-note = Note (optional)
# An example of a note, shown in the empty field
glossary-note-example = informal address
glossary-saved = Term saved
# After a term was saved
glossary-affected = Translated songs that contain it: { $count }. Re-translate their albums to apply it.
glossary-hints-title = Translated in different ways
glossary-hints-lead = These lines occur in several songs. Tap one to make it a term.
glossary-delete-title = Delete this term?
glossary-delete-hint = Translations made with it stay as they are.

## Settings: storage

storage-area-library = Library
storage-area-backups = Backups
storage-area-import = Waiting for import
storage-area-cleanable = Can be freed: { $size }
storage-scan = Looking for new music
storage-scan-every = every { $hours } h
storage-scan-manual = at start and by hand
storage-clean-button = Clean up
storage-clean-title = Clean up the disk?
storage-clean-hint = Temporary files and what interrupted work left behind are removed. The music of the library stays.
storage-clean-done = Freed: { $size }

## Settings of the server, for administrators

server-settings-title = Server settings
server-settings-hint = These settings apply to everyone.
server-translate-hint = Off: nobody’s lyrics are translated.
# The values new people start with
server-group-defaults = For those who have not chosen
# The lyrics language of somebody who chose none
server-as-interface = As the interface
server-interface-language-hint = For people whose Telegram speaks a language Ownify does not have.
server-group-limits = Limits per person
limit-requests-hint = A playlist or an import counts as one.
limit-tokens-hint = One song takes about 2,000. After that, lyrics stay untranslated.
# A choice for one person; $value: the limit of the server
limit-as-server = As for everyone: { $value }

settings-group-administration = Administration
people-title = People
people-hint = Who may use the bot and the Mini App
# A small label next to the own name
people-you-chip = you
people-admin = Administrator
# How somebody got access: by the settings file, not by an invitation
people-named = Named in the settings of the server
# $requests, $tokens: "3" or, with a limit, "3 / 20"
people-use-today = Today: requests { $requests }, translation tokens { $tokens }
people-limits-button = Limits
people-limits-title = Limits: { $name }
people-joined = By invitation, { $date }
# Somebody who never wrote to the bot: only the Telegram id is known
people-unnamed = User { $id }
people-remove-button = Remove
people-remove-title = Take the access of { $name }?
people-remove-hint = The bot and the Mini App stop answering within a minute. The music and the history stay.
people-removed = Access taken: { $name }
invitations-open = Open invitations
invitation-until = Until { $date }
invitation-made = Made { $date }
# $name made the invitation on $date
invitation-made-by = Made by { $name }, { $date }
invitation-new-button = New invitation
invitation-title = Invitation
invitation-hint = One person can use this link until { $date }. It is not shown again.
invitation-revoked-toast = The link no longer works
link-copy-button = Copy link
link-copied = Link copied
link-no-bot = The address of the bot is not known yet: start the bot and open this page again.

# Which lines the lyrics have
settings-lines = Lines
lines-translated = Translation only
lines-bilingual = Original + translation
settings-romanized = Romanize CJK
settings-romanized-hint = Adds the reading in Latin letters to Chinese, Japanese and Korean lines
settings-group-about = About
about-version = Version
about-modules = Modules

# Instead of the list of modules
about-no-modules = none
about-changes = What's new
about-changes-button = Changelog

## Configuration check

checks-again-button = Check again
checks-just-now = Checked again just now
server-budget-hint = For the whole server. When it is spent, nothing is translated until the next day.

## Import of own files


# The page that brings own files into the library
import-title = Import
import-hint = Own files from a folder on the server
import-intro = Ownify reads the tags and the names of the files, puts them into the library and adds lyrics and covers. The folder on the server:
import-open-files-button = Open files

# What becomes of the files in the folder; the two choices follow
import-originals = The original files
import-originals-keep = Keep
import-originals-move = Move
import-originals-keep-hint = They stay in the folder. Together with the library they may take twice the space.
import-originals-move-hint = They leave the folder once they are in the library. Best for a large archive.
import-translate = Translate the lyrics
import-translate-hint = Spends requests to the language model. You can also translate an album later.
import-start-button = Import

# Tells what an import would do and changes nothing
import-check-button = Check first
import-stop-button = Stop
import-checking = Looking through the files
import-running = Importing
import-cancelled = The import was stopped. What is in the library already stays there.
import-disk-full = The import stopped: the disk is almost full.
import-failed = The import stopped because of an error.
import-nothing-new = There is nothing new in the folder.
import-result-check = Only a check: nothing has been changed
import-result-done = The last import

# Under three big numbers of files
import-stat-new = New
import-stat-present = In the library
import-stat-left = Left out
import-settling = Files still being copied: { $count }. Import again a little later.
import-recognition-failed = The service that recognizes songs by their sound did not answer. Some files may have stayed without a name.
import-left-title = Left out
import-albums-title = Albums and tracks

# Why a file was left out
import-reason-conflict = The library has another file of this track. Choose what to do and import again.
import-reason-unknown = Neither the tags nor the name tell what song this is.
import-reason-unreadable = The file is damaged or is not music.
import-reason-not-replaced = The file in the library could not be replaced.
import-reason-failed = The file could not be imported.

# What to do with a file the library has another file of
import-decide-skip = Skip
import-decide-replace = Replace
import-decide-both = Keep both

## Trimming a track, and the page of long silence

# The card of a track; a verb or a noun, whatever suits a title
trim-title = Trim
trim-hint = Keep only a part of the track, for example without a long ending.
trim-silence-button = Trim the silence
trim-choose-button = Choose a part
# Names of the two handles on the waveform
trim-start = Beginning
trim-end = End
# "Stays: 0:00 – 5:39 · 5:39"
trim-keep = Stays: { $start } – { $end } · { $length }
trim-listen-button = Listen
trim-listen-end-button = Listen to the end
trim-stop-button = Stop
trim-question = Trim the track?
trim-question-hint = { $length } will be cut off for good. The lyrics move along.
trim-done = Trimmed. The track is { $length } long now
# The page with all tracks that have long silence
silence-page-title = Long silence
silence-page-hint = Tracks that begin or end with long silence. What is cut off cannot be brought back.
silence-none = No long silence
silence-trim-all-button = Trim all
silence-all-question = Trim all of these tracks?
silence-all-hint = Their long silence will be cut off for good.
silence-all-done = Tracks trimmed: { $count }
silence-all-failed = Could not be trimmed: { $count }

## Singing along: the card of a track and its page

# The card of a track, and what its button opens: the lyrics light up word by word
sing-title = Sing along
# What there is: times of every word; a copy without the voice
sing-chip-words = Word by word
sing-chip-instrumental = Without the voice
sing-open-button = Open karaoke
sing-remove-words-button = Delete the word times…
sing-remove-instrumental-button = Delete the instrumental…
sing-remove-words-question = Delete the times of the words?
sing-remove-instrumental-question = Delete the version without the voice?
sing-remove-hint = The track and its lyrics stay. It can be made again.
sing-removed = Deleted
# Instead of the text on the page of singing
sing-no-times = Nobody knows yet when which line is sung.
# Labels for screen readers
sing-play = Play
sing-pause = Pause
sing-position = Position in the track
# With or without the voice of the singer
sing-version = Voice of the singer
sing-without-voice = Without the voice
sing-with-voice = With the voice

## Devices signed in outside Telegram, and signing in there

# The device one is looking at; also the name of a row of the settings
device-this-chip = This device
# What a device is; also its name when nothing else is known
device-kind-browser = Browser
device-kind-program = Program
device-kind-android = Android app
# In a browser: a new device is added only from Telegram
device-add-in-telegram = To add a device, send /devices to the Ownify bot in Telegram.
# $name: "Firefox on Linux"
device-added = Signed in: { $name }
# $time: "9:41"
device-code-left = Valid for another { $time }
device-code-expired = This code is too old.
device-code-new-button = New code
device-code-copy-button = Copy code
device-code-copied = Code copied
sign-in-title = Sign in to Ownify
# Where the code comes from
sign-in-hint = Send /devices to the Ownify bot in Telegram and choose “Add a device”: it shows a code.
# Above the field for the code
sign-in-code = Code
# Above the field for the name
sign-in-device = Name of this device
# "Firefox on Linux"
sign-in-device-name = { $browser } on { $system }
sign-in-button = Sign in
