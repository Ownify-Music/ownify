<p align="center">
  <img src="assets/logo-mark.webp" alt="Ownify" width="112" height="112">
</p>

<h1 align="center">Ownify — Music. Yours.</h1>

<p align="center">Your own music library with synced lyrics in your language, even loudness<br>and a home in Telegram. Self-hosted, streamed by Navidrome.</p>

<p align="center"><strong>English</strong> · <a href="README.ru.md">Русский</a></p>

<p align="center">
  <a href="https://github.com/Ownify-Music/ownify/actions/workflows/ci.yml"><img src="https://github.com/Ownify-Music/ownify/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0--or--later-ff4d6a" alt="GPL-3.0-or-later"></a>
  <a href="https://github.com/Ownify-Music/ownify/pkgs/container/ownify-backend"><img src="https://img.shields.io/badge/GHCR-amd64%20%7C%20arm64-ff9114?logo=github&logoColor=white" alt="GHCR: amd64, arm64"></a>
  <a href="https://docs.docker.com/compose/"><img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose"></a>
</p>

<p align="center">
  <img src="assets/readme/hero-en.webp" alt="Ownify in a wide window and on a phone: the album library and a song with its lyrics lit up word by word" width="100%">
</p>

Put your albums into one folder. Ownify finds synced lyrics for every track, translates them with a model of your choice, evens out the loudness without touching the sound and tells you about it in Telegram. **Any Subsonic player** then plays the result.

## Lyrics You Understand

<p align="center">
  <img src="assets/readme/player-en.webp" alt="A minimal player: a Japanese line lit up word by word, with its romanization and translation, and the part of the .ttml file behind it" width="100%">
</p>

- **Translated, still in time.** The model never sees a timecode, so a translation cannot break the timing.
- **Readable in any script.** Chinese, Japanese and Korean lines get a romanization, kept apart from the original and the translation.
- **Word by word.** Where word timings are known, the words light up as they are sung. With the Karaoke module, in any language, and without the voice too.
- **No wasted tokens.** Lyrics already in your language skip the model; finished translations are remembered.

## Sound, Measured and Even

<p align="center">
  <img src="assets/readme/track-en.webp" alt="The page of a track: loudness, ReplayGain, a lyrics line being corrected and the waveform with trim handles" width="100%">
</p>

- **ReplayGain 2.0.** Every album is measured by EBU R128 against `-18.0 LUFS`; only tags are written, the audio stays bit for bit the same.
- **Gapless, checked.** Live and concept albums that play without a pause are recognised.
- **Trim by the waveform.** Choose what stays, listen first, cut. Lossless files lose no sample of the rest.
- **Fix a line.** Tap it, change the words or the translation; the timing stays.

## Your Library in Telegram

<p align="center">
  <a href="assets/readme/screens-light-en.webp"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/screens-dark-en.webp">
    <img src="assets/readme/screens-light-en.webp" alt="The Mini App on a phone, a tablet and a desktop: an album, the library, and the queue beside the chosen request" width="100%">
  </picture></a>
</p>

- **One living message.** The bot edits a single card per album instead of flooding the chat.
- **A Mini App for every width.** Tabs on a phone, a rail on a tablet, a sidebar and two panes in a wide window, in light and dark.
- **17 interface languages,** Arabic from right to left included.
- **For the people you invite.** One-time links, limits per person, quiet hours. Strangers get no answer.

## Clients

- **[ownify-ctl](https://github.com/Ownify-Music/ownify-ctl)** — Linux: commands, a terminal interface and a window of its own.

## And Also

| | |
|---|---|
| 🎙️ **Karaoke** | Word timings and an instrumental version, made on your own processor |
| 📡 **Radar** | Tracks close to what you play that your library does not have, with a reason and a preview |
| 📊 **Metrics** | Prometheus and Grafana with a ready dashboard |
| 📥 **Import** | An unsorted archive becomes `Artist/Album`; the originals stay |
| 🩺 **Reliability** | Daily backups, resumed work after a restart, `/doctor` for the settings |
| 💸 **Costs in view** | Tokens and dollars by day, person and model, with a daily budget |

Karaoke, Radar and Metrics are optional modules, off until you switch them on.

## Quick Start

You need Docker with Compose 2.24.0 or newer, Python 3.10 or newer and a bot token from [@BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/Ownify-Music/ownify.git && cd ownify
./ownify init
```

The wizard asks for what it needs, writes the settings and starts everything. On Windows the command is `ownify init`. Then put albums into `data/music` and send `/scan` to the bot.

**[Setup guide](SETUP.md)** · **[Write a module](EXTENSIONS.md)** · **[Changelog](CHANGELOG.md)**

## How It Works

<p align="center">
  <a href="assets/readme/architecture-light-en.webp"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/readme/architecture-dark-en.webp">
    <img src="assets/readme/architecture-light-en.webp" alt="Telegram bot and Mini App talk to the Ownify core; it asks lyrics providers and an LLM, writes lyrics and tags into your music folder; Navidrome reads the folder and streams to any player; optional modules plug into the core" width="100%">
  </picture></a>
</p>

Ownify is a small core beside your Navidrome server. It writes lyrics files and loudness tags next to your music and asks Navidrome to rescan; modules plug into the core and run only when you switch them on.

Everything runs in Docker on your server. Only one gateway faces outside, and the bot needs no inbound connection at all.

## Reference

Everything in detail. The step-by-step guide is [`SETUP.md`](SETUP.md).

<details>
<summary><b>Your library</b></summary>

- **Your folder, your files** — albums live in `data/music` (or any folder you mount there), in the layout you like. Ownify never moves or renames a file there and deletes only what you delete; it only adds lyrics files next to the tracks and ReplayGain tags inside them (with `COVER_EMBED=all` also the folder's cover, for tracks that have none). Only trimming changes the audio itself, and only when you ask.
- **Bring your archive** — put files or whole folders into `data/import`, by hand or with the optional file manager in the browser: Ownify reads their tags and names, sorts them into `Artist/Album`, keeps your own lyrics and covers and tells you what it could not name. The originals stay unless you choose to move them.
- **Automatic registration** — on start, every `LIBRARY_SCAN_INTERVAL_HOURS` (24 by default), with `/scan` in the bot and the **Scan library** button in the Mini App, every folder no request knows yet is registered: tracks are read from the tags (title, artist, album, numbers, ISRC, duration), then lyrics, translation and loudness follow. A folder that is still being copied waits until nothing in it changed for `LIBRARY_SCAN_SETTLE_SECONDS`. The bot reports what it found in one message.
- **Navidrome** — the library is served over the Subsonic API to any client (Symfonium, Feishin, Substreamer, the web UI…); Ownify triggers a rescan after every lyrics and audio run.
- **About the artists** — the artist page of the Mini App and `/artist` in the bot tell who an artist is: genres, a biography in your language or English, similar artists with those of your library first. The information comes from open databases without any key: MusicBrainz, Wikipedia (texts under CC BY-SA 4.0, always with a link to the article) and ListenBrainz. Only the names of artists and of tracks whose page is opened, album titles for telling namesakes apart, and public ids are sent there; `ARTIST_INFO_ENABLED=false` switches it off. An artist who cannot be told apart from a namesake gets no information rather than someone else's.
- **A page for every track** — in the Mini App: its loudness and range, ReplayGain, gapless playback and format, its whole lyrics with the translation, and tracks people listen to together with it (from ListenBrainz, without any key).
- **The library in numbers** — albums, tracks, artists, size on disk, lyrics and the largest genres: `/stats` in the bot and the home page of the Mini App.
- **Deleting from Telegram** — an album or single tracks go from the album page of the Mini App, several albums from the library page, and what a request brought from its `/status` card in the bot. You see first what is freed. Files that Ownify has not registered are never touched. Administrators may delete anything, everybody else only what nobody else has requested.
- **The disk at a glance** — Settings → Storage shows how much is free, what takes the space, and cleans up what interrupted work left behind. Below `DISK_FREE_WARN_GB` (10 by default) the bot warns once.
- **Album of the week** — once a week a silent message proposes an album of your library, more often than not one you have not played for long; everybody can switch it off in the settings.

</details>

<details>
<summary><b>Lyrics</b></summary>

- **Synced lyrics from several providers** — through the `syncedlyrics` library (LRCLIB, Musixmatch, NetEase, Genius), so no single provider is a point of failure; when no synced lyrics exist anywhere, plain text is written as `.txt` (Navidrome shows it as unsynced lyrics).
- **Translation that cannot break the timing** — the LLM sees only numbered text lines; the timecodes are stripped before the call and attached again afterwards, so every line keeps its time. `translated` or `bilingual` mode, any OpenAI-compatible endpoint (OpenAI, DeepSeek, a local vLLM or Ollama).
- **No wasted tokens** — the language of every text is detected and lyrics already in your language skip the LLM; instrumentals are recognized as such; found lyrics and finished translations are remembered, so a restart or switching back to a previous language costs nothing; a daily LLM call limit and a per-album budget keep costs predictable.
- **Quality checks** — a translation that lost too many lines is marked as partial; `/retranslate` retries only the failed, missing and partial tracks, or everything with `force`, in any language (`lang:xx`).
- **CJK romanization** — Chinese (pinyin), Japanese (Hepburn) and Korean (Revised Romanization) lines gain a reading, stored beside the line and not inside it: さようなら, *Sayounara*, Goodbye. A player can show the three separately.
- **Word by word** — where the time of every word is published with the lyrics, it is kept, too: players that support it light up the words as they are sung, all others show the lines. Lyrics are written as Apple-style `.ttml`, where the original, its translation and its romanization stand apart, so a player never takes one for the other.
- **Translation on demand** — in manual mode the original lyrics are written and a `🌐 Translate` button (in the bot, and on the album and request pages of the Mini App) translates them when you want.
- **17 languages at a tap** — the language pickers of the bot and the Mini App offer every interface language, the ones you use first; `/settings language <code>` takes any other two-letter ISO 639-1 code.
- **Per-track control** — `/lyrics <id> <track>` previews one track's lyrics, `/retrylyrics <id> <track>` re-runs just that track.
- **Correct a line** — tap a line on the page of a track and change the words or the translation; the timing stays. A new translation of the album leaves corrected tracks alone.
- **A glossary for every artist** — names and recurring images are translated the way you decide. The page also lists lines that several songs translate differently. Within a song a repeated line always gets the same translation.

</details>

<details>
<summary><b>Audio</b></summary>

- **ReplayGain 2.0, bit-identical audio** — every album is measured with ffmpeg's EBU R128 analyzer (track and album loudness, true peak) and the results are written only as tags (FLAC Vorbis comments, MP3 ID3v2.4 `TXXX` frames). Measuring never re-encodes the audio: a FLAC file's `STREAMINFO` MD5 stays the same. An existing library is covered by a one-time backfill.
- **Trim silence** — tracks that begin or end with long silence are found and offered for trimming; in the Mini App you can also choose a part on the waveform and listen to it first. Lossless files lose no sample of what stays, the others are not re-encoded; tags and cover stay, synced lyrics move with the cut.
- **Gapless check** — read-only: encoder delay and padding of MP3 files, sample counts of FLAC files, silence at the edges of every track; continuous (live, conceptual) albums are flagged.
- **Formats on record** — codec, bit depth, sample rate and bitrate are read from every file; the Mini App shows each album's format (`FLAC 24/96`, `MP3 320`…).

</details>

<details>
<summary><b>Telegram</b></summary>

- **One living message per album** — the bot edits a single card through the whole run: lyrics search, translation, the final summary with the format line. Delete it and the bot simply sends a new one. A request that failed says why and has a `🔁 Retry` button.
- **Mini App** — Home, Library (albums with covers and filters by format and genre, artists, the Scan library button), Search over your library, Queue (lyrics runs with their tracks, translation on demand, a searchable history) and Settings. It has its own light and dark themes, follows the device's setting or your own choice, and adapts from a phone to a wide Telegram Desktop window.
- **17 interface languages** — English, Russian, Ukrainian, Spanish, German, French, Portuguese (Brazil), Italian, Turkish, Polish, Japanese, Chinese (Simplified), Korean, Arabic (right to left), Hindi, Indonesian and Vietnamese. The bot and the Mini App follow the language of your Telegram until you choose another one in the settings. All but English and Russian are machine-translated and marked as such; corrections are welcome in `locales/<language>/`.
- **Personal settings** — `/settings` in the bot and the Mini App's settings page edit the same values: interface language, theme, automatic or manual translation, lyrics language, lyrics mode, CJK romanization. A value you never set follows the server default.
- **Messages when you want them** — everybody chooses which messages the bot sends, and quiet hours: questions then arrive silently, and the rest in one message in the morning.
- **In any browser too** — send `/devices` to the bot for a code, type it in a browser or a program, and sign any of them out again. An open page shows at once what happens on the server.
- **Closed to strangers** — only the ids in `TELEGRAM_ALLOWED_USER_IDS`, the administrators and the people they invited get an answer; every call of the Mini App carries Telegram's signed `initData` or the session of a device you signed in.

</details>

<details>
<summary><b>Several people, one server</b></summary>

- **Invitations** — administrators invite others with a one-time link, see who has access and take it back: `/invite` in the bot, or Settings → People in the Mini App.
- **Server settings** — administrators switch the translation on and off for everybody and choose the default settings for new users, in the bot or the Mini App, without a restart.
- **Limits per person** — daily requests, concurrent requests and daily LLM tokens; for everybody or for one person, with today's use beside each name.
- **Shared queue** — `/queue` and Queue → Everyone show what is under way for everybody on the server, with names and progress.
- **Sharing** — `Share` under a finished request and on an album makes a link that opens a card in the bot for other users on the server, and nothing for anybody else.

</details>

<details>
<summary><b>Optional modules</b></summary>

- **Radar** (`discovery`) — tracks close to what you play that your library does not have. The language model you already use for translations proposes them, a public catalog confirms that each one exists, and you see the reason, the cover and a 30-second preview. Start from what you played lately, from an album or from tracks you pick: on the Radar page of the Mini App or with **Similar tracks** on an album in the Mini App and the bot. Radar needs an LLM key and is off until you [switch it on](SETUP.md#12-radar).
- **Metrics** (`metrics`) — charts of the requests, the lyrics, the language model and the services: Prometheus and Grafana with a ready dashboard, reachable from the server itself only. Off until you [switch it on](SETUP.md#14-metrics).
- **Karaoke** (`karaoke`) — finds out when every word of a track is sung, whatever the language, and creates an instrumental version appended to the end of the album. Both work on the processor of your server, without accounts or a graphics card. Buttons on tracks, albums and finished requests, in the bot and the Mini App, where you can also sing along right away. Off until you [switch it on](SETUP.md#15-karaoke).

</details>

<details>
<summary><b>Operations</b></summary>

- **Self-healing** — schema migrations apply themselves on start; interrupted lyrics and audio runs resume after a restart without calling the LLM again.
- **Daily backups** — an in-process scheduler archives the configuration and databases under `data/` once a day (`BACKUP_TIME_UTC`), WAL-safe through SQLite's online backup (a PostgreSQL database goes in as an SQLite file); a missed backup runs at the next start; old archives are pruned (`BACKUP_RETENTION_COUNT`). The newest archive is read and checked once a week, and an optional rclone service [copies the archives off-site](SETUP.md#114-copies-outside-the-house-optional), encrypted if you like.
- **Costs in view** — LLM tokens and cost by day, week and month, by person, module and model (`/cost`, Settings → Language model); a daily budget after which lyrics stay in the original until tomorrow; an estimate before a translation.
- **Configuration check** — `/doctor` and a page of the Mini App say what works, what does not and which setting is missing. The backend looks at the services every few minutes and tells the administrators when one stops working and when it is back.
- **A log for machines** — `LOG_FORMAT=json` writes everything that happens to `data/audit.jsonl`, one JSON object per line.
- **One public door** — the bot uses long polling (no inbound connection); the backend and the bot are reachable only inside Docker networks; the nginx gateway is the single entry point and exposes the Mini App, Navidrome under `/navidrome/`, the Mini App's API and, if switched on, the file manager under `/files/` (administrators only) — behind the optional ngrok tunnel, the optional bundled Caddy with Let's Encrypt, or your own proxy.
- **Extensions** — new features come as modules in `extensions/`, switched on by name; a module may be a container in any language that describes its own buttons and settings; see [Extensions](#extensions).

</details>

<details>
<summary><b>Services and data flow</b></summary>

```mermaid
flowchart LR
    subgraph Internet
        TGUser[Telegram user]
        Browser[Mini App and Subsonic clients via HTTPS]
    end

    subgraph Docker[Docker networks]
        EDGE[ngrok or Caddy - optional]
        GW[gateway nginx]
        MA[mini_app - static SPA]
        ND[navidrome :4533]
        TG[tg_bot :8081]
        BE[backend :8000]
        RD[Radar container - optional]
        KA[Karaoke container - optional]
        VOL[(./data/music)]
    end

    TGUser -- long polling, outbound only --> TG
    Browser -- HTTPS --> EDGE
    EDGE -- HTTP --> GW
    GW -- / --> MA
    GW -- /navidrome/ --> ND
    GW -- /api/v1/tma/ --> BE
    GW -- /files/ --> FB[file manager - optional]
    FB -- uploads --> IN[(./data/import)]
    BE -- sorts an archive into the library --> IN

    TG -- REST with internal token --> BE
    BE -- notifications with internal token --> TG
    BE -- Subsonic: rescan, catalog --> ND
    BE -- HTTPS --> LP[lyrics providers]
    BE -- HTTPS --> LLM[LLM endpoint]
    BE -- HTTPS --> AI[MusicBrainz, Wikipedia, ListenBrainz]
    BE -- actions with the module's token --> RD
    RD -- LLM and library through the backend --> BE
    RD -- HTTPS --> CAT[public music catalogs]
    BE -- actions, one track at a time --> KA
    BE -- reads tags, writes lyrics and ReplayGain tags --> VOL
    ND -- reads the library --> VOL
```

**In one paragraph:** the backend scans `data/music`, registers every new album folder from its tags and runs its lyrics: it fetches synced lyrics through `syncedlyrics`, detects their language, strips the timecodes, translates the numbered lines with the LLM and attaches the timecodes again, writing `.ttml` (or plain `.txt`) files next to the tracks. In parallel it measures the album with EBU R128, writes ReplayGain 2.0 tags and checks gapless playback. Then it asks Navidrome to rescan and tells the bot, which edits the album's card. The Mini App reads the same library through the gateway.

| Service | Image | Purpose | Published on the host |
|---|---|---|---|
| `backend` | `ghcr.io/ownify-music/ownify-backend` | FastAPI: library registration, lyrics and translation, audio analysis, Mini App API, recovery, backups | internal only (`:8000`) |
| `tg_bot` | `ghcr.io/ownify-music/ownify-tg_bot` | aiogram 3 bot: commands, the living cards, the Mini App button | internal only (`:8081`) |
| `mini_app` | `ghcr.io/ownify-music/ownify-mini_app` | Telegram Mini App (React, Vite, Tailwind) served by nginx | none (through the gateway) |
| `gateway` | `nginx:1.30-alpine` | Single public entry point: `/` → Mini App, `/navidrome/` → Navidrome, `/api/v1/tma/` → backend; every other `/api/` path is refused | `127.0.0.1:${GATEWAY_PORT:-8088}` |
| `navidrome` | `deluan/navidrome:0.66.0` | Streaming server, Subsonic API and web UI under `/navidrome` | `4533` (`http://<host>:4533/navidrome/`) |
| `ngrok` | `ngrok/ngrok:3.39.17-alpine` | Optional (compose profile `ngrok`): HTTPS tunnel to the gateway | — (outbound only) |
| `caddy` | `caddy:2.11.9-alpine` | Optional (compose profile `caddy`): HTTPS proxy to the gateway with Let's Encrypt certificates for `PUBLIC_DOMAIN` | `80`, `443` |
| `discovery` | `ghcr.io/ownify-music/ownify-discovery` | Optional (module Radar, `extensions/discovery/compose.yml`): suggests tracks the library does not have | internal only (`:8100`) |
| `karaoke` | `ghcr.io/ownify-music/ownify-karaoke` | Optional (module Karaoke, `extensions/karaoke/compose.yml`): word timings, instrumental versions | internal only (`:8100`) |
| `rclone` | `rclone/rclone` | Optional (profile `offsite`): copies the backup archives to your remote storage | internal only (`:5572`) |
| `filebrowser` | `gtstef/filebrowser` | Optional (profile `files`): a file manager for `data/import`, opened from the Mini App by administrators | internal only (through the gateway: `/files/`) |
| `prometheus` | `prom/prometheus` | Optional (module Metrics): stores metrics | internal only (`:9090`) |
| `grafana` | `grafana/grafana` | Optional (module Metrics): the charts | `127.0.0.1:3000` |

> **Navidrome URL:** in a Subsonic client use `https://<your public address>/navidrome` (or `http://<host-ip>:4533/navidrome` at home).

</details>

<details>
<summary><b>Adding music</b></summary>

1. Copy album folders into `data/music` (for example `data/music/Artist/Album/01 Track.flac`), or mount your existing library there. The files must be writable by the backend's user (uid `1000` by default, `PUID`) — ReplayGain tags and lyrics files are written in place.
2. Send `/scan` to the bot or tap **Scan library** in the Mini App (or wait for the next automatic scan).
3. The bot reports the albums it registered; each album then gets its lyrics, translation and loudness tags, and appears in Navidrome and the Mini App.

An archive that is not sorted yet belongs in `data/import` instead: [Importing an Archive](SETUP.md#71-importing-an-archive). A collection elsewhere on the server: `./ownify import /path/to/music` copies it into the library, sorted by tags, and leaves the originals as they are.

Tags matter: the artist, album and title tags name the album and its tracks (folder names are the fallback). For an existing library, the audio backfill brings every album's ReplayGain tags up to date at once:

```bash
docker compose exec backend sh -c 'curl -s -X POST \
  -H "X-Internal-Token: $BACKEND_INTERNAL_TOKEN" \
  http://localhost:8000/api/v1/audio/backfill'
```

</details>

<details>
<summary><b>Configuration</b></summary>

Variables live in three files, each with a commented example: the root [`.env.example`](.env.example) (compose settings and values several services share), [`backend/.env.example`](backend/.env.example) and [`tg_bot/.env.example`](tg_bot/.env.example). Highlights:

| Variable | Meaning |
|---|---|
| `OWNIFY_REGISTRY` / `OWNIFY_TAG` | where the images come from and which version (default `ghcr.io/ownify-music` / `latest`; pin e.g. `1.0.0`) |
| `ENABLED_EXTENSIONS` | comma-separated extensions that run, e.g. `discovery` (default: none) |
| `TELEGRAM_ALLOWED_USER_IDS` | Telegram users who always have access; others are invited |
| `TELEGRAM_ADMIN_USER_IDS` | who runs the server (default: the first id above) |
| `DATABASE_URL` | a PostgreSQL database instead of the SQLite file ([PostgreSQL](SETUP.md#13-postgresql-optional)) |
| `COMPOSE_PROFILES` | public entry point: `ngrok` or `caddy`; empty runs without either; `files` adds the file manager, `postgres` a PostgreSQL server, `offsite` copies of the backups elsewhere |
| `PUBLIC_DOMAIN` | the server's domain for the `caddy` profile |
| `GATEWAY_PORT` | localhost port of the gateway for your own proxy (default `8088`) |
| `TELEGRAM_PROXY` | SOCKS5 / SOCKS4 / HTTP proxy for the bot's Telegram calls |
| `TELEGRAM_API_URL` | another Bot API server than Telegram's own, for example one you run yourself |
| `MINI_APP_URL` | public HTTPS address of the Mini App, registered with BotFather |
| `LIBRARY_SCAN_INTERVAL_HOURS` | how often the library is scanned for new folders (default `24`; `0` = only on start and on demand) |
| `LIBRARY_SCAN_SETTLE_SECONDS` | a folder is registered once nothing in it changed for this long (default `120`) |
| `IMPORT_STRATEGY` | what an import does with the originals: `hardlink` or `copy` keep them, `move` takes them away (default `hardlink`) |
| `IMPORT_WATCH_MINUTES` | how often `data/import` is looked at (default `10`; `0` = only when asked) |
| `IMPORT_TRANSLATE` | translate the lyrics of imported tracks at once (default `false`) |
| `ACOUSTID_API_KEY` / `ACOUSTID_USER_KEY` | identify untagged songs by audio fingerprint ([acoustid.org](https://acoustid.org/)) |
| `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY` | any OpenAI-compatible endpoint |
| `LLM_DAILY_CALL_LIMIT` | LLM requests per UTC day (default `1000`, `0` = no limit) |
| `LLM_PRICE_INPUT` / `LLM_PRICE_OUTPUT` | prices of your model in dollars per million tokens; without them only tokens are counted |
| `LLM_DAILY_BUDGET_USD` | dollars a day for everybody together (default `0` = no budget) |
| `USER_MAX_REQUESTS_PER_DAY` / `USER_MAX_ACTIVE_REQUESTS` / `USER_MAX_LLM_TOKENS_PER_DAY` | limits per person (default `0` = none; administrators have none) |
| `EXTENSION_LLM_DAILY_LIMIT` | LLM requests per module container and UTC day, inside `LLM_DAILY_CALL_LIMIT` (default `100`, `0` = no limit of its own) |
| `LYRICS_TRANSLATION_ENABLED` | `false` = never translate; lyrics are written in the original |
| `INTERFACE_DEFAULT_LANGUAGE` | interface language of a user whose Telegram uses a language Ownify does not have (default `en`) |
| `LYRICS_TARGET_LANGUAGE` | lyrics language of users who have not chosen one (default empty = each user's interface language) |
| `LYRICS_MODE` | `translated` or `bilingual`, for users who have not chosen (default `translated`) |
| `LYRICS_PROVIDERS` | `syncedlyrics` providers to ask (e.g. `lrclib,musixmatch,netease,genius`; empty = the library's defaults) |
| `LYRICS_CJK_ROMANIZE` | add romanization to Chinese, Japanese and Korean lines (default `false`) |
| `AUDIO_POLISH_ENABLED` | loudness analysis and ReplayGain tags on every album (default `true`) |
| `REPLAYGAIN_REFERENCE_LUFS` | ReplayGain reference loudness (default `-18.0`) |
| `REPLAYGAIN_WRITE_TAGS` | `false` = measure and store only, write no ReplayGain tags |
| `SILENCE_SUGGEST_SECONDS` | silence at the beginning or the end of a track longer than this is offered for trimming (default `5`; `0` = never) |
| `COVER_EMBED` | put the folder's cover into tracks that have none: `imported` (default; the albums a scan of your folder registered are left alone), `all`, `none` |
| `ARTIST_INFO_ENABLED` | biographies, genres, similar artists and similar tracks from open databases (default `true`); `false` = names from your library are never sent there |
| `MUSICBRAINZ_CONTACT` | an e-mail or URL these databases can reach you by (default empty = the project's address) |
| `WEEKLY_ALBUM_DAY` / `WEEKLY_ALBUM_HOUR` | when the album of the week comes, in the time zone `TZ` (default `fri`, `18`; day `none` = never) |
| `NAVIDROME_SCAN_TRIGGER` | ask Navidrome to rescan after each run (default `true`) |
| `NAVIDROME_SCAN_WINDOW_SECONDS` | at most one rescan within this window, in seconds (default `60`; `0` = one each time) |
| `BACKUP_ENABLED` / `BACKUP_TIME_UTC` / `BACKUP_RETENTION_COUNT` | daily backups (default on, `00:00`, `14` archives) |
| `RECOVERY_ENABLED` | resume interrupted runs on start (default `true`) |
| `DEVICE_IDLE_DAYS` | days after which an unused browser or program is signed out (default `90`; `0` = never) |
| `TMA_DEV_MODE` | Mini App development in a browser only; never in production |

</details>

<details>
<summary><b>What each part needs</b></summary>

| Part | Account or key | Memory | Disk | Without it |
|---|---|---|---|---|
| Core | a Telegram bot, free | ~1 GB | ~2 GB and your music | — |
| Mini App | a public HTTPS address: ngrok (free account) or a domain and a public IP address | — | — | the bot works, but without the visual interface |
| Translation | a key of an OpenAI-compatible service, or Ollama on your own computer | Ollama: depends on the model | — | lyrics stay in the original |
| Artist pages, similar tracks | none; `MUSICBRAINZ_CONTACT` is polite | — | — | `ARTIST_INFO_ENABLED=false` switches them off |
| Recognition by sound | a free key from acoustid.org | — | — | files without tags go by their names |
| Radar | the LLM key | ~100 MB | ~300 MB | — |
| Karaoke | none; a 64-bit processor | up to 2 GB while it works | ~2 GB with its models | word timings only where they are published |
| Metrics | none | ~400 MB | ~1.5 GB | `/doctor` and `/cost` still work |
| File manager | none | ~512 MB | ~100 MB | copy files into `data/import` yourself |
| PostgreSQL | none | ~200 MB | ~300 MB | SQLite, enough for a home server |
| Off-site copies | storage rclone knows | ~100 MB | ~150 MB | backups stay in `data/backups` |

`./ownify modules` lists the modules and the file manager, `./ownify modules on NAME` switches one on.

</details>

<details>
<summary><b>Bot commands</b></summary>

| Command | Purpose |
|---|---|
| `/start` | Welcome message |
| `/help` | All commands |
| `/library` | The Mini App button (also the `📚 Library` menu button) |
| `/scan` | Register new folders of the library now |
| `/artist <name>` | About an artist: genres, biography, similar artists |
| `/stats` | The library in numbers |
| `/coverage` | How much of the library has lyrics, and where they came from |
| `/cost` | LLM tokens and cost; administrators see everybody |
| `/doctor` | What works and what is not set up; only for administrators |
| `/queue` | What is under way for everybody on the server |
| `/invite` | A one-time link for another person; only for administrators |
| `/devices` | Browsers and programs you are signed in with; a code for a new one |
| `/clearcache` | Empty what the server remembers of lyrics and translations; only for administrators |
| `/status [id]` | State of a request (album run); no argument = the latest |
| `/history [query]` | Your requests, newest first; with a query, those whose artist, album or track matches |
| `/retranslate <id> [force] [lang:<code>]` | Re-run the lyrics of an album; without arguments it shows a language picker |
| `/lyrics <id> <track>` | Preview one track's lyrics: status, detected language, first lines |
| `/retrylyrics <id> <track>` | Re-run the lyrics of one track |
| `/settings` | Translation, lyrics language, lyrics mode, romanization, interface language, theme, album of the week |

Commands that take an id act only on your own requests.

</details>

<details>
<summary><b>Updating</b></summary>

```bash
git pull
docker compose pull
docker compose up -d --wait
```

`git pull` brings the compose files that belong to the new images. Where a version needs more than these commands, [`CHANGELOG.md`](CHANGELOG.md) says so under **Upgrading**.

Data under `./data/` is never touched by an update; schema migrations run on start. Pin a version with `OWNIFY_TAG`. To build the images from source instead: `git pull && docker compose build && docker compose up -d --wait`. The daily archives in `./data/backups/` are your rollback point — restore steps are in [`SETUP.md`](SETUP.md).

</details>

## Extensions

Ownify is a small core with extension points; a feature that not everybody needs comes as a module — one folder `extensions/<name>/` with a part for each service it extends (backend, bot, Mini App), its own settings, database migrations, tests and, if it needs them, its own containers. A module runs only when `ENABLED_EXTENSIONS` in the root `.env` names it.

The released images hold the modules of this repository — today [Radar](SETUP.md#12-radar), [Metrics](SETUP.md#14-metrics) and [Karaoke](SETUP.md#15-karaoke) — switched off. A module of your own that adds a part to the backend, the bot or the Mini App needs images built from source; a module that is only a container works with the released ones. How to write one: [`EXTENSIONS.md`](EXTENSIONS.md).

## Support

If Ownify is useful to you, you can support its development. It stays free either way, and a star or a good bug report helps just as much.

<details>
<summary><b>Wallets: ETH, BNB, USDT, USDC, TON, BTC, XMR</b></summary>
<br>

⚠️ **Check the network.** Choose the same network in your wallet as in the heading above the address, and send only the coins named there. A transfer over another network is lost and cannot be returned.

**Ethereum (ERC-20)** — ETH, USDT, USDC<br>**BNB Smart Chain (BEP-20)** — BNB, USDC

```text
0xdE241B37781B86b6385917573b10108747E37b53
```

**TRON (TRC-20)** — USDT

```text
TL4rQqDFcs9xuW1k42xfaeSWyTdWAYYzLv
```

**TON** — TON, USDT

```text
UQBLRz9W49J20rtwqqVupo1cBuW4iudE_XQxTUkokp21eVnF
```

**Solana** — USDC

```text
2b7ZQHzPy48HM6rnqrA5ZawqHzjRSvRkD1GntRZzAaz2
```

**Bitcoin** — BTC

```text
bc1q44c3ehq0pv0fk6vrhe6xav70tr33y9gr4lzq3f
```

**Monero** — XMR

```text
4AbYDQj6oKtEaJvqgzSbtzPmuUUDiNQaMNJp5EeKbam7Vjjdo21GZ4YGehmPhQqRCG5dmxonjbEhM3NfzHuUi6fv4uU3bp7
```

</details>

## License

Copyright (C) 2026 Jerael

Ownify is free software: you can redistribute it and/or modify it under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See [`LICENSE`](LICENSE) for the full text. Third-party components and their licenses: [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES).
