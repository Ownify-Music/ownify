### Words both the bot and the Mini App show. Plain text: no markup.

retry = Retry
# Instead of the name of an artist, an album or a track
unknown = Unknown
artist-albums =
    { $count ->
        [one] { $count } album in library
       *[other] { $count } albums in library
    }
artist-similar = Similar artists
album-count =
    { $count ->
        [one] { $count } album
       *[other] { $count } albums
    }
track-count =
    { $count ->
        [one] { $count } track
       *[other] { $count } tracks
    }
artist-count =
    { $count ->
        [one] { $count } artist
       *[other] { $count } artists
    }
stats-lyrics = Lyrics: { $translated } translated, { $synced } synced
# "47 GB on disk"
stats-size = { $size } on disk
weekly-title = Album of the week
# Kinds of messages a person can switch off
notify-lyrics = Requests from the Mini App
notify-scans = Library scans

## Problems: why something was refused or failed. The end of the id is the
## backend's code.

problem-auth_invalid = Access was not confirmed. Open the Mini App from Telegram again; if that does not help, check the server's settings.
problem-user_not_allowed = You don't have access to Ownify
problem-not_owner = This belongs to another user
problem-admin_only = Only an administrator can do this
problem-invitation_invalid = This invitation is no longer valid. Ask for a new one.
problem-nothing_shared = This link leads nowhere: the music may have been deleted.
problem-user_not_found = This person has no access any more
problem-not_removable = This person is named in the settings file of the server
problem-request_not_found = There is no such request
problem-track_not_found = There is no such track in this request
problem-lyrics_not_found = There are no saved lyrics for this track
problem-lyrics_changed = The lyrics have changed meanwhile
problem-lyrics_busy = The lyrics of this track are being worked on
problem-invalid_line = This text cannot stand on a line of the lyrics
problem-lyrics_edited = These lyrics were corrected by hand
problem-lyrics_not_written = The lyrics file cannot be written
problem-invalid_range = At least 5 seconds of the track have to stay, and something has to go
problem-track_changed = The track has changed meanwhile. Take another look at it.
problem-trim_failed = The track could not be trimmed. Its file is as it was.
problem-invalid_term = This cannot be a term of the glossary
problem-glossary_full = This artist has as many terms as possible
problem-term_not_found = There is no such term any more
problem-library_item_not_found = This is not in the library
problem-artist_not_found = There is no such artist
problem-invalid_request = Something in the request is wrong: check it and try again
problem-invalid_setting = This value is not allowed
# $what is what runs already: lyrics, audio or scan
problem-already_running =
    { $what ->
        [lyrics] The lyrics are already being processed: wait until it finishes
        [audio] The loudness analysis is already running
        [request] The same request is already under way
        [scan] A library scan is already running: its report is on the way
       *[other] This is already running
    }
problem-wrong_state = The request is still in progress: wait until it finishes
problem-not_retryable = Only a failed request can be repeated
problem-album_busy = A request is still working on these files: wait until it finishes
problem-cleanup_running = The clean-up is already running
problem-not_registered = Ownify does not know these files yet. Scan the library, then try again
problem-no_tracks = This request has no tracks in the library
problem-up_to_date = The lyrics are already up to date
problem-translation_disabled = Translation is disabled on this server
problem-weekly_album_disabled = The album of the week is switched off on this server
problem-rate_limited =
    { $seconds ->
        [one] Too many requests: try again in { $seconds } second
       *[other] Too many requests: try again in { $seconds } seconds
    }
problem-daily_limit = Your limit of { $limit } requests a day is used up. Try again tomorrow.
problem-active_limit = You can have { $limit } requests under way at once. Wait until one is done.
problem-translation_limit = Your translation limit for today is used up. Try again tomorrow.
problem-navidrome_unavailable = The music library (Navidrome) does not respond. Try again later.
problem-not_ready = Ownify is not ready yet. Try again in a minute.
# A module is an extra part of Ownify in a container of its own
problem-extension_unavailable = This module does not respond. Try again later.
problem-extension_refused = The module cannot do this now
problem-extension_timeout = The module took too long, so waiting was stopped. Try again.
problem-extension_failed = The module could not finish. The details are in its log.
problem-extension_not_permitted = The module is not allowed to do this
problem-llm_unavailable = No language model is set up on this server
problem-llm_limit_reached = The language model's daily limit is used up. Try again tomorrow.
problem-translation_paused = The model's budget for today is spent: nothing is translated until tomorrow
problem-no_answer = It does not respond
problem-database_not_writable = The database cannot be written: check the disk and its permissions
problem-navidrome_no_login = No login is set: NAVIDROME_USER and NAVIDROME_PASSWORD
problem-navidrome_login_rejected = Navidrome does not accept the login of the settings
problem-llm_no_key = No key is set, so nothing is translated: LLM_API_KEY
problem-llm_key_rejected = The language model does not accept the key: check LLM_API_KEY
problem-llm_no_answer = The language model does not respond
problem-budget_without_prices = The budget does nothing without prices: set LLM_PRICE_INPUT and LLM_PRICE_OUTPUT
problem-lyrics_no_answer = None of the lyrics services responds
problem-disk_low = The disk is running full
problem-backup_missing = There is no backup of the last two days
problem-backup_unreadable = The latest backup could not be read. Make a new one and check the disk.
problem-offsite_no_answer = The service that sends the copies away does not respond
problem-offsite_failed = The last copy could not be sent away. The details are in the server log.
problem-unexpected = Something went wrong. The details are in the server log.
# A problem this version has no text for; $detail is English
problem-unknown = That did not work: { $detail }

## Deleting from the library

delete-button = Delete
cancel-button = Cancel
# Written by an administrator to the invited person, next to the link. No markup.
invitation-share = Here is your access to my music library. Open the link and press Start.
share-button = Share
# Makes the link of an invitation worthless
revoke-button = Revoke
deletion-title = Delete from the library?
deletion-tracks = Tracks: { $count }
# $size: "1.2 GB" of the disk
deletion-frees = Frees { $size }
# Files with a second name on the disk
deletion-shared = { $size } stay taken: the same files are in use in another folder
deletion-unknown = Tracks that stay because Ownify does not know their files: { $count }
deletion-others = Another user requested this too: it goes for both of you
deletion-final = Files are removed from the disk with their lyrics. This cannot be undone.
deletion-done = Deleted tracks: { $count } · freed { $size }
deletion-failed = Could not be removed: { $titles }
# On a request whose files are gone
deletion-mark = Deleted from the library
lyrics-replace-question = These lyrics were corrected by hand. A new search replaces them, and the corrections are lost.
lyrics-replace-button = Replace
# Tracks a new lyrics run did not touch
lyrics-edited-left = Corrected by hand, left as they are: { $count }
storage-title = Storage
storage-free = { $free } free of { $total }
disk-low-title = The disk is running full

## Limits of a person

limit-requests = Requests a day
limit-active = Requests at once
# What a language model counts: a song takes about two thousand
limit-tokens = Translation tokens a day
limit-budget = Model budget a day
# In place of a number
limit-none = no limit

## What works and what is not set up; a check is named by the last word of its id

checks-title = Configuration check
checks-all-good = Everything is configured
checks-problems = Problems: { $count }
# A service nobody switched on
checks-off = off
check-bot = Telegram bot
check-database = Database
check-translation = Translation
check-lyrics = Lyrics search
check-disk = Disk space
check-backups = Backups
# Copies of the backups in the cloud or on another computer
check-offsite = Copies outside this computer

## What the language model is used for and what it costs. $spent, $budget: "$1.25"

usage-title = Language model
usage-today = Today
usage-week = This week
usage-month = This month
# How often the language model was asked
usage-calls = Calls: { $count }
usage-tokens = Tokens: { $count }
usage-everyone = Everyone
usage-budget = Budget for today: { $spent } of { $budget }
usage-no-prices = The cost is known once LLM_PRICE_INPUT and LLM_PRICE_OUTPUT are set on the server.
usage-by-person = By person this month
usage-by-module = By module this month
usage-by-model = By model this month
# Before a translation; $tokens is a rounded number like "12,000"
usage-estimate = About { $tokens } tokens

## Long silence at the ends of tracks

# Long silence at the ends of a track; $length is "0:12"
silence-at-start = Silence at the beginning: { $length }
silence-at-end = Silence at the end: { $length }
silence-trim-button = Trim
# Leave the silence where it is
silence-leave-button = Leave

## Devices: browsers and programs signed in outside Telegram with a code

devices-title = Devices
# Under the title
devices-hint = Where you are signed in outside Telegram
# Instead of the list
devices-none = You are not signed in anywhere outside Telegram.
# $date: "Jan 10, 2026"
device-last-used = Last used: { $date }
# Shows a code that is typed on the new device
device-add-button = Add a device
# Ends the session on a device; also on the page of the browser itself
device-end-button = Sign out
# $name: "Firefox on Linux"
device-end-question = Sign out on this device: { $name }?
# Under the code
device-code-hint = Open Ownify on the new device and type this code there. It works once, within 10 minutes. Do not give it to anybody: it opens your account.
# Signing in on a device
problem-code_invalid = This code is wrong, used or too old. Ask for a new one.
problem-too_many_devices = There are as many devices as possible. Sign out on one of them first.
# HTTPS is the encrypted way to open a site
problem-insecure_address = A browser is signed in only over HTTPS. Open Ownify by its address that starts with https://
problem-telegram_only = This works only in Telegram
problem-device_not_found = This device is signed out already
# The browser sent something that a page of Ownify did not ask for
problem-foreign_page = This did not come from a page of Ownify. Reload the page and try again.
# $name: "Firefox on Linux"
device-ended = Signed out: { $name }
