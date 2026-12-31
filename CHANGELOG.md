# Changelog

<p align="center">
  <strong>English</strong> · <a href="CHANGELOG.ru.md">Русский</a>
</p>

All notable changes to Ownify are recorded in this file. The format follows [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.0] - 2026-12-31

### Added

- Signing in outside Telegram: `/devices` in the bot shows a code, typed in a browser or a program. The list of devices, there and in the settings of the Mini App, signs any of them out; every sign-in is told in the chat. Without Telegram: `python -m app.cli device-code <Telegram id>`.
- The Mini App opens in an ordinary browser, with the same pages as in Telegram. It needs the HTTPS address of the server, or `localhost`.
- An open Mini App shows at once what happened elsewhere: in the bot, on another device, on the server.
- A swipe down closes a sheet of the Mini App; the side buttons of a mouse go back and forward.
- `contracts/client-api.json`: the routes other programs may rely on. Within one major version it only grows. Modules add theirs with `add_client_operations`.
- Programs learn from `GET /api/v1/tma/extensions` what a server can do: `operations` lists the routes its modules add for them.
- A program that shows the Mini App in its own window signs in under its own name.
- [ownify-ctl](https://github.com/Ownify-Music/ownify-ctl), a client for Linux with a repository and versions of its own, works with this version.

### Changed

- The Mini App uses `@tma.js/sdk`, the maintained successor of its Telegram SDK.

### Fixed

- Long names in the side navigation were cut off in Spanish, French, Italian, Polish and Portuguese.

### Upgrading

- `gateway/nginx.conf` has changed: after the update recreate the gateway with `docker compose up -d --force-recreate gateway`.
- `DEVICE_IDLE_DAYS` (default `90`) is new in `backend/.env`: a browser or a program unused for so many days is signed out, `0` = never. Nothing has to be set.
- The database gets two tables on the first start. An older version does not start with it: to go back, restore the backup made before the update.

## [1.0.0] - 2026-12-31

Ownify is a self-hosted companion for your own music library: a Telegram bot and a Mini App on top of Navidrome. This is its first public release.

### Added

#### Library

- Library registration: album folders in `data/music` are found on start, every `LIBRARY_SCAN_INTERVAL_HOURS`, with `/scan` in the bot and the **Scan library** button in the Mini App. Tracks are read from the tags, files are never moved or renamed, and a folder that is still being copied waits until it settles (`LIBRARY_SCAN_SETTLE_SECONDS`).
- Importing an own archive: files in `data/import` are named by their tags, names and folders, sorted into the library and get lyrics, covers and loudness. A page of the Mini App for administrators, `python -m app.cli import` in the terminal, and a look into the folder every `IMPORT_WATCH_MINUTES`. Songs can be recognised by their sound (`ACOUSTID_API_KEY`), and an optional file manager opens the folder in the browser (profile `files`).
- Deleting albums and tracks, in the Mini App and on the `/status` card of the bot. Administrators may delete anything, others only what nobody else has requested.
- Artist pages in the Mini App and `/artist` in the bot: genres, a biography in your language or English, similar artists — from MusicBrainz, Wikipedia and ListenBrainz, without any key (`ARTIST_INFO_ENABLED`, `MUSICBRAINZ_CONTACT`).
- A page for every track in the Mini App: loudness, range, ReplayGain, gapless and format, the whole lyrics with the translation, and similar tracks from ListenBrainz (`SIMILAR_TRACKS_ALGORITHM`).
- Library statistics: `/stats` and the home page of the Mini App.
- Album of the week: a silent message and a tile of the home page (`WEEKLY_ALBUM_DAY`, `WEEKLY_ALBUM_HOUR`); everybody can switch it off.
- Navidrome as the streaming server, for any Subsonic app. Albums that finish together cause one rescan (`NAVIDROME_SCAN_WINDOW_SECONDS`).

#### Lyrics and translation

- Synced lyrics from several providers through `syncedlyrics`, with plain text as the fallback, and the time of every word, where it is published. They are written as Apple-style `.ttml` files, where the original, the translation and the romanization stand apart; `python -m app.lyrics.convert_lrc_to_ttml` turns the `.lrc` files a library already has into such files.
- LLM translation with any OpenAI-compatible endpoint, `translated` or `bilingual`, that never breaks the timing. Lyrics already in your language skip the model, instrumentals are recognised, partial translations are marked, and a repeated line gets the same translation everywhere.
- 17 languages to translate into; without a choice, lyrics follow the interface language of each user (`LYRICS_TARGET_LANGUAGE`).
- Romanization of Chinese, Japanese and Korean lines.
- Manual translation mode with a `🌐 Translate` button in the bot and the Mini App; `/lyrics`, `/retranslate` and `/retrylyrics`.
- Correcting a line of the lyrics on the page of a track. `/retranslate` leaves corrected tracks alone, `/retrylyrics` asks before it replaces them.
- A glossary for every artist: words that are always translated the same way.
- Found lyrics and finished translations are remembered (`LYRICS_CACHE_TTL_DAYS`, `LLM_CACHE_ENABLED`); `/clearcache` empties them.
- `/coverage`: how much of the library has lyrics, and where they came from.

#### Audio

- ReplayGain 2.0 tags from EBU R128 measurements with bit-identical audio, a read-only gapless check and a one-time backfill for an existing library.
- Trimming tracks: long silence is found and offered in the bot and the Mini App (`SILENCE_SUGGEST_SECONDS`), any other part can be chosen on the waveform and listened to first. Lossless files stay lossless; tags, cover and the times of the lyrics stay right.
- Covers inside the files: tracks without a picture get the cover of their folder. By default the albums a scan of your folder registered are left alone (`COVER_EMBED`).

#### Bot and Mini App

- A Telegram bot with one living message per album, and a Telegram Mini App with a design of its own, light and dark, from phones to wide windows.
- 17 interface languages: English, Russian, Ukrainian, Spanish, German, French, Portuguese (Brazil), Italian, Turkish, Polish, Japanese, Chinese (Simplified), Korean, Arabic (right to left), Hindi, Indonesian and Vietnamese. The interface follows the language of Telegram until you choose one; `INTERFACE_DEFAULT_LANGUAGE` is for everybody else. All but English and Russian are machine-translated and marked so.
- The bot's command menu, description and Mini App button in the language of the reader; the bot registers them itself.
- Search of the library, a list of artists, filters of the albums by genre and format, and choosing several albums or tracks at once.
- Request history with a search: `/history` and a page of the Mini App. A **Retry** button for failed requests.
- Personal settings: translation mode, language, lyrics mode, romanization, theme. Kinds of messages can be switched off, and quiet hours hold messages until the morning.
- `TELEGRAM_PROXY` and `TELEGRAM_API_URL`: a proxy or another Bot API server, where Telegram's own is not reachable.

#### Several people on one server

- Administrators (`TELEGRAM_ADMIN_USER_IDS`) and one-time invitations: `/invite` in the bot, Settings → People in the Mini App; people can be let in and removed without a restart.
- Settings of the server for administrators: translation for everyone, defaults for new people and the default language of the interface, changed without a restart.
- Limits per person (`USER_MAX_REQUESTS_PER_DAY`, `USER_MAX_ACTIVE_REQUESTS`, `USER_MAX_LLM_TOKENS_PER_DAY`), set for everybody or for one person. Off by default.
- The queue of everyone: `/queue` in the bot, Queue → Everyone in the Mini App.
- Links to share an album or a finished request with the other people of the server.

#### Running the server

- Docker Compose deployment with released images for amd64 and arm64 (`OWNIFY_REGISTRY`, `OWNIFY_TAG`), automatic schema migrations and recovery of interrupted runs. Every file under `data/` belongs to `PUID:PGID`.
- A wizard: `./ownify init` asks for everything Ownify needs, writes the settings, starts it and creates the administrator of Navidrome. `./ownify modules` switches the optional parts, `./ownify import` copies a music collection from anywhere on the computer into the library. It needs Python 3.10.
- One public entry point behind ngrok, the bundled Caddy or your own proxy, on any port.
- Daily backups, tried out once a week (`BACKUP_TEST_DAYS`), and an optional rclone service that copies them outside the house (`OFFSITE_REMOTE`, profile `offsite`).
- PostgreSQL instead of SQLite, by `DATABASE_URL`, with a compose service and a command that copies the data either way.
- Configuration check: `/doctor` and a page of the Mini App. A message to the administrators when a service stops working and when it is back (`HEALTH_CHECK_INTERVAL_MINUTES`).
- Settings → Storage: free space, what takes it, and a clean-up. `DISK_FREE_WARN_GB` sets when the bot warns.
- What the language model costs: `/cost` and Settings → Language model show tokens, calls and — with `LLM_PRICE_INPUT` and `LLM_PRICE_OUTPUT` — dollars. An estimate before a translation, a daily call limit, and a daily budget with messages at 80 % and at 100 % (`LLM_DAILY_BUDGET_USD`).
- `LOG_FORMAT=json`: everything that happens in `data/audit.jsonl`.

#### Security

- Only the people you let in can use the bot and the Mini App; a removed person loses both at once.
- Containers cannot gain rights, and Ownify's own keep only those their start needs.
- The Mini App runs its own scripts only and opens inside Telegram only (a content security policy).
- Password guesses at Navidrome are limited by the address the gateway saw.
- Backup archives are readable by their owner only.

#### Modules

Optional parts, off until their name is in `ENABLED_EXTENSIONS`; see `SETUP.md`.

- Radar (`discovery`): tracks close to what you play that your library does not have, proposed by your language model, confirmed by a public catalog, with a reason, a cover and a 30-second preview. It can start from a single track.
- Karaoke (`karaoke`): times of the words of a track and versions without the voice, made on your own server; a page of the Mini App to sing along.
- Metrics (`metrics`): Prometheus and Grafana with a ready dashboard.
- Modules of your own: one folder in `extensions/` adds features, settings and pages to the backend, the bot, the Mini App and the wizard, or runs a container in any language that describes its settings and buttons and may use the language model, the lyrics and the files through the backend. `EXTENSIONS.md` tells how to write one.

[Unreleased]: https://github.com/Ownify-Music/ownify/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/Ownify-Music/ownify/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/Ownify-Music/ownify/releases/tag/v1.0.0
