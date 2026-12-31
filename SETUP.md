# Ownify — Setup Guide

> **English** · [Русский](SETUP.ru.md)

> Step-by-step guide from a fresh clone to a working Ownify: a companion for your own music library on Navidrome. Overview: [`README.md`](README.md).

---

## 0. Prerequisites

- Docker Engine 24+ and Docker Compose 2.24.0 or newer (`docker compose version`).
- Python 3.10 or newer for the wizard (`python3 --version`); nothing else is installed.
- A host on a trusted home network. Only Navidrome publishes a port on the home network; the single public entry point is the gateway on `127.0.0.1:${GATEWAY_PORT:-8088}` (see [Public Access](#3-public-access)).
- Outbound Internet access: Telegram, the lyrics providers, your LLM API and, if you use it, ngrok.
- ~2 GB free disk for the stack itself, plus your music library.
- Your music as album folders of audio files (FLAC, MP3, M4A/MP4, Ogg, Opus, WAV, AIFF, WavPack, APE).

### 0.1 The Wizard

```bash
./ownify init
```

It asks, in English or Russian: the bot and your Telegram id, the public address, the language model, the account of Navidrome, the time zone and the optional parts. Then it shows which variables change, writes the `.env` files after a yes, starts Ownify, creates the first administrator of Navidrome and offers to import music. Sections 1–6 tell the same steps by hand.

- Enter takes the answer in brackets. A secret is never shown, only that it is set.
- Run it again whenever something changes; what you do not answer stays, comments of the files too.
- `./ownify modules` lists the optional parts, `./ownify modules on karaoke files` switches some on, `off` switches them off.
- `./ownify import /path/to/music` copies a collection from anywhere on this computer into the library. It first shows what it found and asks. `--dry-run` only shows, `--yes` asks nothing. The originals stay as they are; the disk of Ownify needs room for the copy.
- When a check fails because a service cannot be reached, the wizard says so and keeps your answer; `/doctor` in the bot looks again later.

> **More than one Ownify on a computer:** give each folder its own `COMPOSE_PROJECT_NAME` and its own ports in `.env` before the first start, otherwise the second takes over the containers of the first.

## 1. Telegram Bot

1. In Telegram, talk to [@BotFather](https://t.me/BotFather) → `/newbot` → follow the prompts.
2. Copy the token (`123456:ABC-...`) → `TELEGRAM_BOT_TOKEN` in the root `.env`.
3. Send `/start` to your bot once (it cannot message you first).
4. Get your numeric user id from [@userinfobot](https://t.me/userinfobot) → `TELEGRAM_ALLOWED_USER_IDS` (comma-separated): these people always have access. `TELEGRAM_ADMIN_USER_IDS` names those who run the server: they invite people, change its settings and clean up. Empty means the first id of `TELEGRAM_ALLOWED_USER_IDS`; with both empty the bot ignores everyone. The first administrator also owns the scheduled library scans ([Adding Music](#7-adding-music)).
5. Other people need no line in `.env`: an administrator sends them a one-time link from `/invite` or Settings → People in the Mini App. Everybody with access sees the titles, the progress and the names of what is under way for the others, but not their finished requests. Removing somebody closes the bot and the Mini App for them at once; an account you gave them in Navidrome is separate, delete it there too.

> **Telegram blocked on the server?** The bot talks to `api.telegram.org` over HTTPS; the backend never calls Telegram. Set `TELEGRAM_PROXY` in `tg_bot/.env` to a SOCKS5, SOCKS4 or HTTP proxy (`socks5://user:password@host:1080`) and every Bot API call goes through it; empty means a direct connection. `TELEGRAM_API_URL` names another Bot API server, for example one you run yourself. MTProto proxies (`tg://proxy`, `t.me/proxy`) serve the Telegram apps only and cannot be used by a bot.

### 1.1 Enable the Mini App (Optional but Recommended)

The Mini App is Ownify's visual interface inside Telegram: the library, library search, the queue of imports and lyrics runs, and your settings. It is served from your own server through the gateway — no third-party hosting. It is not a player: you listen through Navidrome and any Subsonic client.

**Prerequisites:** the stack running and a **stable public HTTPS URL** — a reserved static ngrok URL or your own domain (see [Public Access](#3-public-access)). BotFather stores the app URL, and a URL that changes on every restart would break it.

1. Find your public URL: `docker compose logs ngrok` → the `https://...` URL (your reserved `NGROK_URL` if you set one), or your own domain. Open it in a browser — the app shell should render (in a plain browser it shows its "reopen from Telegram" state; that is correct).
2. Set `MINI_APP_URL=<that URL>` in `tg_bot/.env` and recreate the bot: `docker compose up -d tg_bot`. The bot now shows the `📚 Library` menu button (in the language of each user) and answers `/library` with the launch button.
3. Register the app with BotFather (for the direct `t.me/<bot>/<name>` link):
   - Talk to [@BotFather](https://t.me/BotFather) → `/newapp` → select your bot.
   - Title: e.g. `Ownify Library`. Description: e.g. `Your music library`.
   - Photo: a 640×360 image (any placeholder works). GIF: send `/empty` to skip.
   - Web App URL: the SAME URL as `MINI_APP_URL`.
   - Short name: e.g. `library` (lowercase, no spaces) → the direct link `https://t.me/<yourbot>/library`.
4. Optional but recommended: `/setdomain` → select the bot → send the bare domain of your URL (e.g. `cuddly-ox-42.ngrok-free.app`).
5. Verify: the `📚 Library` menu button (bottom-left of the bot chat) opens the app; `/library` shows the launch button; `https://t.me/<yourbot>?start=library` and `https://t.me/<yourbot>/library` open it too.

> **Security note:** the app URL is public by design — every API call it makes is authenticated by the Telegram initData signature plus the list of people with access. A stranger opening the URL gets the app shell and `403` on every data call.

## 2. LLM API Key

Lyrics are translated by any OpenAI-compatible provider:

- OpenAI: `LLM_BASE_URL=https://api.openai.com/v1`, model e.g. `gpt-4o-mini`.
- DeepSeek: `LLM_BASE_URL=https://api.deepseek.com/v1`, model e.g. `deepseek-chat`.
- Local (Ollama with its OpenAI-compatible API): `LLM_BASE_URL=http://host.docker.internal:11434/v1`, model e.g. `qwen2.5:14b`.

Set `LLM_API_KEY` and `LLM_MODEL` in `backend/.env`. Lyrics are translated into each user's interface language; `LYRICS_TARGET_LANGUAGE` sets one language for everybody instead, and `LYRICS_MODE` is `translated` or `bilingual`. Both are defaults for users who have not chosen their own values in `/settings` or the Mini App. Without a key (or with `LYRICS_TRANSLATION_ENABLED=false`) lyrics are still fetched and written in the original.

To see what the translations cost, set the prices of your model in `backend/.env`, in dollars per million tokens as the provider's price list has them: `LLM_PRICE_INPUT` and `LLM_PRICE_OUTPUT`. With both, `LLM_DAILY_BUDGET_USD` limits a day for everybody together: the administrators hear at 80 % and at 100 %, and new lyrics then stay in the original until the next day (in `TZ`). Administrators can change the budget in Settings → Server settings.

## 3. Public Access

The gateway listens on `127.0.0.1:${GATEWAY_PORT:-8088}`. The Mini App needs it on a public HTTPS address; the bot itself does not (it only needs outbound access to Telegram). Pick one way with `COMPOSE_PROFILES` in the root `.env`.

### 3.1 ngrok

1. Sign up at [ngrok.com](https://ngrok.com) → *Your Authtoken* → `NGROK_AUTHTOKEN` in the root `.env`.
2. Reserve a free static URL → `NGROK_URL`. Without it compose starts ngrok without `--url` and a random URL is assigned on every restart — **a reserved URL is practically required**, because the Mini App URL is registered with BotFather.
3. Keep `COMPOSE_PROFILES=ngrok` (the root `.env.example` default).

> **ngrok network mode:** the ngrok container runs with `network_mode: "host"` and tunnels to `127.0.0.1:${GATEWAY_PORT:-8088}`. This avoids regional DNS and blocking issues: ngrok resolves the target on the host network directly.

### 3.2 Bundled Caddy With Your Own Domain

The optional `caddy` service is an HTTPS reverse proxy that obtains and renews a Let's Encrypt certificate by itself. It needs a public IP address on the router (compare the WAN address on the router with the address a "what is my IP" site shows — they must match).

1. **Domain.** A domain name whose DNS record points to the router's public address: your own domain or a free dynamic DNS name (for example DuckDNS). When the address changes, the record must follow it — most routers can update it themselves (on OpenWrt: the `luci-app-ddns` package).
2. **Root `.env`:**
   ```
   COMPOSE_PROFILES=caddy
   PUBLIC_DOMAIN=music.example.org
   ```
   ngrok is not started and `NGROK_*` are unused. Caddy publishes ports 80 and 443 on the host (`CADDY_HTTP_PORT` / `CADDY_HTTPS_PORT` change them when the router forwards to other ports). Plain HTTP is redirected to HTTPS; when the provider blocks 443 and the router forwards another public port, set `PUBLIC_HTTPS_PORT` to it so the redirect lands there, and put the port into `MINI_APP_URL`.
3. **Router.** Forward TCP 80, TCP 443 and UDP 443 (HTTP/3) to the server and give the server a fixed address in the home network (a static DHCP lease). Port 80 is needed for the certificate check and redirects to HTTPS. On OpenWrt: *Network → Firewall → Port Forwards*; NAT loopback is on by default there, so the domain also works from inside the home network. Never forward Navidrome's port: the gateway already serves Navidrome at `/navidrome/` and blocks every other `/api/` path.
4. **Start** the stack ([Install and Start](#6-install-and-start)). On the first start Caddy obtains the certificate — `docker compose logs caddy` shows `certificate obtained successfully`. Without `PUBLIC_DOMAIN` the container exits with `PUBLIC_DOMAIN is not set in the root .env`.
5. Use `https://<your domain>` as `MINI_APP_URL` and in BotFather ([Enable the Mini App](#11-enable-the-mini-app-optional-but-recommended)), and `https://<your domain>/navidrome` in Subsonic clients.

Caddy sits on its own Docker network with the gateway only: it cannot reach the backend or the bot. It replaces any client-sent `X-Forwarded-For` with the real client address, which the gateway uses for its rate limit.

> **What is exposed:** the Mini App, Navidrome behind its own login, and the initData-authenticated Mini App API, which is rate-limited per client address ([Verify the Public Address](#61-verify-the-public-address)). Give Navidrome a strong password; a ban tool such as fail2ban or CrowdSec reading the proxy's log adds brute-force protection. Keep the router's firmware updated and UPnP off.

### 3.3 Your Own Reverse Proxy or Home Network Only

Any other reverse proxy or tunnel works the same way: leave `COMPOSE_PROFILES` empty and point it at `127.0.0.1:${GATEWAY_PORT:-8088}`; it must replace `X-Forwarded-For` with the real client address.

> **Home network only:** with no public entry point at all (`COMPOSE_PROFILES` empty and no proxy), the bot works fully, Navidrome is reachable at `http://<host-ip>:4533/navidrome/` inside the home network, and the Mini App is unavailable.

## 4. Environment Files

Configuration is split by consumer, so every container sees only what it needs:

| File (template) | Read by | Holds |
|---|---|---|
| `.env` ([`.env.example`](.env.example)) | docker compose only — `${VAR}` substitution; never handed to a container as a whole | compose settings (`COMPOSE_PROJECT_NAME`, `COMPOSE_PROFILES`, `OWNIFY_REGISTRY`, `OWNIFY_TAG`, `ENABLED_EXTENSIONS`, `PUID`, `PGID`, `TZ`, `GATEWAY_PORT`, `ND_LOGLEVEL`, `ND_SCANNER_SCHEDULE`), ngrok and Caddy, and the values shared by the backend and the bot: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_IDS`, `TELEGRAM_ADMIN_USER_IDS`, `BACKEND_INTERNAL_TOKEN`, `TG_BOT_INTERNAL_PORT`; `DATABASE_URL`, `POSTGRES_PASSWORD` |
| `backend/.env` ([`backend/.env.example`](backend/.env.example)) | the `backend` container | interface language, Navidrome, LLM, lyrics, audio, rate limits, storage, recovery, library registration, backups, Mini App API |
| `tg_bot/.env` ([`tg_bot/.env.example`](tg_bot/.env.example)) | the `tg_bot` container | bot-only settings: `BACKEND_HOST`, `BACKEND_PORT`, card-edit debounce, `TELEGRAM_PROXY`, `TELEGRAM_API_URL`, `MINI_APP_URL`, `LOG_LEVEL` |

Compose passes each shared value by name only to the services that use it (the bot token and the internal token reach `backend` and `tg_bot` only; `NGROK_AUTHTOKEN` reaches `ngrok` only). Third-party images have no env file at all. The Mini App has no runtime configuration.

```bash
cp .env.example .env
cp backend/.env.example backend/.env
cp tg_bot/.env.example tg_bot/.env
# Root .env: TELEGRAM_BOT_TOKEN, TELEGRAM_ALLOWED_USER_IDS (step 1),
#            BACKEND_INTERNAL_TOKEN — a random string (openssl rand -hex 32),
#            NGROK_AUTHTOKEN / NGROK_URL (step 3.1) or COMPOSE_PROFILES=caddy + PUBLIC_DOMAIN (step 3.2).
# backend/.env: LLM_* (step 2); NAVIDROME_USER / NAVIDROME_PASSWORD after step 5.
```

Also set `PUID`/`PGID` (run `id -u` / `id -g` on the host) and `TZ` in the root `.env`. The backend and the bot run as `PUID:PGID`. Compose refuses to start `backend` and `tg_bot` while `TELEGRAM_BOT_TOKEN` or `BACKEND_INTERNAL_TOKEN` is empty, and it stops with "env file ... not found" when `backend/.env` or `tg_bot/.env` is missing. Each service reads its file at startup: after changing one, recreate the service (`docker compose up -d backend tg_bot`).

The defaults of everything below are fine to start with.

### 4.1 Lyrics and Translation

| Variable | Default | Effect |
|---|---|---|
| `LYRICS_TRANSLATION_ENABLED` | `true` | Master switch for everyone. `false` = no LLM calls: lyrics are written in the original (status `untranslated`) and users see translation as unavailable. |
| `LYRICS_TARGET_LANGUAGE` | *(empty)* | Language of the translation (an ISO 639-1 code such as `de`) for users who have not chosen one in `/settings` or the Mini App. Empty = each user's interface language. |
| `LYRICS_MODE` / `LYRICS_CJK_ROMANIZE` | `translated` / `false` | Defaults for users who have not chosen their own value. Romanization adds the reading, `Original (Romaji)`, to Chinese, Japanese and Korean lines of bilingual and untranslated lyrics, inside the same `.ttml` / `.txt` file. |
| `LYRICS_PROVIDERS` | *(empty)* | Comma-separated allowlist of lyrics providers passed to `syncedlyrics` (e.g. `lrclib,musixmatch,netease,genius`); empty = the library's defaults. |
| `LYRICS_PROVIDER_TIMEOUT` | `20` | Wall-clock budget of one lyrics search, seconds. |
| `LYRICS_CACHE_TTL_DAYS` | `30` | How many days found lyrics are remembered; `0` = off. |
| `LYRICS_MAX_LLM_CALLS` | `50` | LLM requests per album, retries included (excess tracks finish as `failed`); `0` = unlimited. |
| `LLM_DAILY_CALL_LIMIT` / `LLM_MAX_CONCURRENCY` | `1000` / `4` | LLM requests per UTC day across everything (`0` = off) / requests in flight. |
| `EXTENSION_LLM_DAILY_LIMIT` | `100` | LLM requests per module container and UTC day, inside `LLM_DAILY_CALL_LIMIT`; `0` = no limit of its own. |
| `LLM_CACHE_ENABLED` | `true` | Remember finished translations: the same text is not translated twice for the same language, mode and model. |
| `LYRICS_DETECT_LANGUAGE` | `true` | Detect the language of the lyrics; when it equals the target language, the LLM call is skipped and the original is written as `translated`. |
| `LYRICS_LOW_QUALITY_RATIO` | `0.3` | Share of backfilled lines above which a translated synced track is flagged `translated_low_quality` (the file is written regardless). |
| `LYRICS_PREVIEW_MAX_LINES` | `5` | Non-empty lines shown by `/lyrics`. |

`LYRICS_TRANSLATION_ENABLED`, `LYRICS_TARGET_LANGUAGE`, `LYRICS_MODE`, `LYRICS_CJK_ROMANIZE`, `INTERFACE_DEFAULT_LANGUAGE` and the `USER_MAX_*` limits can also be changed by an administrator without a restart: Settings → Server settings in the Mini App, `/settings` → Server in the bot. A value changed there wins over `.env` until it is reset there.

### 4.2 Audio Polish and Rate Limiting

Every album is measured with ffmpeg (EBU R128) and gets ReplayGain 2.0 tags written by mutagen — **no re-encoding; lossless files stay bit-identical**. Gapless playback metadata is checked as well.

| Variable | Default | Effect |
|---|---|---|
| `AUDIO_POLISH_ENABLED` | `true` | Master switch for the audio analysis. |
| `REPLAYGAIN_REFERENCE_LUFS` | `-18.0` | ReplayGain 2.0 reference loudness. `-14` (streaming-loud) and `-23` (EBU broadcast) are common alternatives. |
| `REPLAYGAIN_WRITE_TAGS` | `true` | `false` = results are stored in the database, no ReplayGain tags are written. |
| `COVER_EMBED` | `imported` | Which tracks without a picture of their own get the folder's cover (`cover.*`, `folder.*`, `front.*`; JPEG or PNG up to 2 MB). `imported` = files Ownify imported, but not the albums a scan of your folder registered; `all` = those too; `none` = never. |
| `EBUR128_TIMEOUT_SECONDS` | `300` | Budget of one ffmpeg run (a track or a whole-album pass). |
| `AUDIO_CONCURRENCY` | `2` | Parallel track analyses within one album. |
| `GAPLESS_NOISE_FLOOR_DB` / `GAPLESS_MIN_SILENCE_S` / `GAPLESS_EDGE_SECONDS` | `-50` / `0.3` / `5.0` | Silence detection at the track edges. |
| `GAPLESS_CONTINUOUS_RATIO` | `0.8` | Share of seamless boundaries that marks an album as continuous (live and concept albums). |
| `SILENCE_SUGGEST_SECONDS` | `5` | Silence at the beginning or the end of a track longer than this is offered for [trimming](#73-trimming-silence); `0` = never. |
| `RATE_LIMIT_ENABLED` | `true` | Master switch for the per-user rate limits (`RATE_LIMIT_*`, `"N/period"`, period: second/minute/hour/day). |
| `RATE_LIMIT_SEARCH` | `30/minute` | Searches per user. |
| `RATE_LIMIT_ACTIONS` | `20/minute` | Buttons of module containers per user. |
| `USER_MAX_REQUESTS_PER_DAY` / `USER_MAX_ACTIVE_REQUESTS` / `USER_MAX_LLM_TOKENS_PER_DAY` | `0` | Requests a day, requests at once and tokens of the language model a day for each person; `0` = no limit. Administrators have none. A day begins at midnight in `TZ`. One person can get limits of their own in Settings → People. |

> **Hearing it work:** enable ReplayGain in your player — the Navidrome web player (Personal settings → ReplayGain mode) or your Subsonic client. Albums mastered at different levels then play at a consistent perceived loudness.
>
> **Analyzing the whole library again:** to analyze and tag every registered album, run once:
> `docker compose exec backend sh -c 'curl -s -X POST -H "X-Internal-Token: $BACKEND_INTERNAL_TOKEN" http://localhost:8000/api/v1/audio/backfill'`
> — it works in the background, skips finished work and can be re-run. curl runs inside the backend container so that `BACKEND_INTERNAL_TOKEN` resolves from the container environment.

### 4.3 Operations, Backups and Library Registration

| Variable | Default | Effect |
|---|---|---|
| `LIBRARY_SCAN_INTERVAL_HOURS` | `24` | How often the library is scanned for new folders ([Adding Music](#7-adding-music)); `0` = only on start and on demand. |
| `LIBRARY_SCAN_SETTLE_SECONDS` | `120` | A folder is registered only after nothing in it changed for this long. |
| `IMPORT_DIR` | `/data/import` | The folder whose files are [imported](#71-importing-an-archive) into the library. |
| `IMPORT_STRATEGY` | `hardlink` | `hardlink` or `copy` keep the originals, `move` takes them away. |
| `IMPORT_WATCH_MINUTES` | `10` | How often that folder is looked at; `0` = only when asked. |
| `IMPORT_TRANSLATE` | `false` | Translate the lyrics of imported tracks at once. |
| `ACOUSTID_API_KEY` / `ACOUSTID_USER_KEY` | — | Keys of acoustid.org for recognising songs by their sound; empty = off. |
| `DISK_FREE_WARN_GB` | `10` | The first administrator gets one message when less is free on the disk of the library; the next one only after the space has recovered. `0` = never. |
| `MUSIC_DIR` | `/data/music` | The library as the backend sees it (`./data/music` on the host). |
| `RECOVERY_ENABLED` | `true` | Resume interrupted lyrics and audio runs on startup. `false` skips it — handy during development. |
| `BACKUP_ENABLED` | `true` | Master switch for the daily backup ([Backups and Restore](#11-backups-and-restore)). |
| `DATA_DIR` / `BACKUP_DIR` | `/data` / `/data/backups` | The data tree to archive and where archives go (`./data/backups/` on the host). |
| `BACKUP_TIME_UTC` | `00:00` | Daily backup time, `HH:MM` UTC. An invalid value logs an ERROR and falls back to `00:00`. |
| `BACKUP_RETENTION_COUNT` | `14` | Keep the newest N archives; `0` = keep all. |
| `BACKUP_TEST_DAYS` | `7` | How often the newest archive is read and checked; `0` = never. |
| `OFFSITE_REMOTE` / `OFFSITE_RETENTION_COUNT` | — / `30` | Where [copies outside the house](#114-copies-outside-the-house-optional) go and how many stay there; `0` keeps all. |
| `HEALTH_CHECK_INTERVAL_MINUTES` | `5` | How often the services are looked at; the administrators hear when one stops working. `0` = never. |
| `LOG_FORMAT` | `text` | `json` also writes everything that happens to `./data/audit.jsonl`. |
| `NAVIDROME_SCAN_TRIGGER` | `true` | Ask Navidrome to rescan after every lyrics and audio run. |
| `NAVIDROME_SCAN_WINDOW_SECONDS` | `60` | At most one rescan in so many seconds, however many albums finish; `0` = one each time. |

### 4.4 Mini App, Bot and Gateway

| Variable | File | Default | Effect |
|---|---|---|---|
| `INTERFACE_DEFAULT_LANGUAGE` | `backend/.env` | `en` | Interface language of a user whose Telegram reports no language, or one Ownify does not have. The choices are in `locales/languages.json`; the backend does not start with any other value. |
| `MINI_APP_URL` | `tg_bot/.env` | *(empty)* | The public HTTPS URL of the Mini App. Empty = `/library` replies "not configured" and the menu button stays the default. |
| `PROGRESS_EDIT_MIN_INTERVAL` / `PROGRESS_EDIT_MIN_DELTA` | `tg_bot/.env` | `5` / `5` | Min seconds and percent change between edits of a status card — keeps the bot under Telegram's limits. |
| `ARTIST_INFO_ENABLED` | `backend/.env` | `true` | Biographies (Wikipedia), genres (MusicBrainz) and similar artists (ListenBrainz) on artist pages and in `/artist`, similar tracks (ListenBrainz) on track pages. `false` = the names of your artists and tracks are never sent there. |
| `MUSICBRAINZ_CONTACT` | `backend/.env` | *(empty)* | An e-mail or URL sent with every request to these databases, so they can reach you; empty = the address of the project's repository. |
| `SIMILAR_ARTISTS_ALGORITHM` | `backend/.env` | see the template | The ListenBrainz data set of similar artists; change it only when similar artists stop appearing. |
| `SIMILAR_TRACKS_ALGORITHM` | `backend/.env` | see the template | The same for similar tracks. |
| `WEEKLY_ALBUM_DAY` / `WEEKLY_ALBUM_HOUR` | `backend/.env` | `fri` / `18` | Day (`mon`…`sun`; `none` = off for everybody) and hour of the album of the week, in the time zone `TZ` of the root `.env` (`UTC` when unset). |
| `TMA_DEV_MODE` | `backend/.env` | `false` | Accepts the mock initData of the browser development loop ([Development Mode](#101-development-mode)). **Never enable in production** — a WARNING is logged while it is on. |
| `DEVICE_IDLE_DAYS` | `backend/.env` | `90` | A browser or a program unused for so many days is signed out ([`/devices`](#96-devices)); `0` = never. |
| `TMA_INITDATA_MAX_AGE_SECONDS` | `backend/.env` | `86400` | Max age of the initData before the backend rejects it. |
| `GATEWAY_PORT` | root `.env` | `8088` | The localhost-only host port of the gateway. |
| `COMPOSE_PROFILES` | root `.env` | `ngrok` | `ngrok`, `caddy` or empty ([Public Access](#3-public-access)); also `postgres` ([PostgreSQL](#13-postgresql-optional)), `files` ([Files in the Browser](#72-files-in-the-browser-optional)) and `offsite` ([Copies Outside the House](#114-copies-outside-the-house-optional)), separated by commas. |
| `TZ` | root `.env` | `UTC` | The time zone of quiet hours, limits per day and everything that comes at an hour of the day, the same for everybody. |
| `PUBLIC_DOMAIN` | root `.env` | *(empty)* | The domain for the `caddy` profile; required with it. |
| `CADDY_HTTP_PORT` / `CADDY_HTTPS_PORT` | root `.env` | `80` / `443` | Host ports Caddy publishes. |
| `PUBLIC_HTTPS_PORT` | root `.env` | `443` | The HTTPS port as seen from the Internet; plain HTTP is redirected there. |

The bot and the Mini App speak to each user in the language chosen in `/settings` or the Mini App, else in the language of their Telegram, else in `INTERFACE_DEFAULT_LANGUAGE`. The command menu and the bot's description are registered with Telegram in every language when the bot starts. Only what differs is written, but Telegram limits these calls, so the first start can take a few minutes to finish them; the bot answers meanwhile. A command list or description set by hand in BotFather is replaced.

> **`TELEGRAM_BOT_TOKEN` note:** the backend also reads the bot token — only to validate the Mini App's initData signatures. Neither service ever logs it.

## 5. Navidrome First Start

Docker creates `./data` on the first start; the backend creates `./data/backend`, `./data/backups`, `./data/music`, `./data/navidrome` and `./data/caddy` itself (its container starts as root only for that, hands the folders to `PUID:PGID` and then runs as `PUID:PGID`). Navidrome and Caddy start after it and run as `PUID:PGID` too, so everything in `./data` stays yours; files they created as root in earlier versions are handed over on the next start.

```bash
docker compose up -d navidrome
```

1. Open `http://<host-ip>:4533/navidrome/` → create the admin user (first visit).
2. Put the credentials into `backend/.env` (`NAVIDROME_USER`, `NAVIDROME_PASSWORD`) — the backend uses them for the Subsonic rescan call and the Mini App's library pages.
3. Lyrics display works out of the box: synced `.ttml` files with matching names scroll in time, plain `.txt` files show as unsynced lyrics. Players that read OpenSubsonic lyrics of version 2 (Symfonium, for one) also get the translation, the romanization and the times of the words; older ones show the original only. Navidrome's own web player shows no lyrics from files.
4. **ReplayGain:** Personal settings → *ReplayGain Mode* → `Track`, `Album` or `Auto`, optionally a *PreAmp*. The setting persists per user.
5. Sign in to your players as the user from step 2. Navidrome counts plays for each user separately, and Ownify reads the counts of this one: *Recently played* and *Frequent* in the Mini App, the album of the week. The player has to report plays to the server (scrobbling); some need this switched on.

Navidrome reads `./data/music` read-only. Its own periodic full rescan (`ND_SCANNER_SCHEDULE`, default every hour) is only a backstop: the backend asks for a rescan after every lyrics and audio run.

## 6. Install and Start

The backend, bot and Mini App run released images `${OWNIFY_REGISTRY:-ghcr.io/ownify-music}/ownify-<service>:${OWNIFY_TAG:-latest}` (`OWNIFY_TAG` pins a version such as `1.0.0` or `1.0`). Every release publishes the tags `X.Y.Z`, `X.Y`, `X` and `latest` for `linux/amd64` and `linux/arm64`:

```bash
docker compose pull
docker compose up -d --wait
# or build the same tags from this source instead of pulling:
#   docker compose build && docker compose up -d --wait
```

The same images are on [Docker Hub](https://hub.docker.com/u/jerael). To take them from there, for example when `ghcr.io` cannot be reached, set `OWNIFY_REGISTRY=docker.io/jerael` in the root `.env` and run the two commands again.

`--wait` returns once the backend and the bot report healthy. On the first start the backend creates the database schema by itself (the log names the action `fresh`); no manual migration commands, ever ([Automatic Schema Migrations](#102-automatic-schema-migrations)). The start also brings up `mini_app`, `gateway` and, by profile, `ngrok` or `caddy`. Then complete [Enable the Mini App](#11-enable-the-mini-app-optional-but-recommended).

### 6.1 Verify the Public Address

```bash
docker compose logs ngrok
```

Open the printed `https://...` URL (or your own domain) — you should see the **Mini App shell**. Routes of the gateway:

| Path | Serves |
|---|---|
| `/` | The Mini App (static SPA) |
| `/navidrome/` | The Navidrome web UI (login and play) |
| `/api/v1/tma/*` | The Mini App API (initData-authenticated, rate-limited) |
| `/files/` | The file manager, for administrators only (with the profile `files`) |
| `/api/*` (anything else) | **404** — internal endpoints stay on the Docker network |

> Navidrome is served under the `/navidrome/` prefix — Subsonic clients use `https://<your address>/navidrome` as the server URL.

## 7. Adding Music

Ownify looks after music you already have. Put album folders into `./data/music` — one folder per album, any depth (`Artist/Album/01 Title.flac` is the usual layout):

```bash
mkdir -p "./data/music/Artist/Album"
cp /path/to/album/*.flac "./data/music/Artist/Album/"
sudo chown -R 1000:1000 ./data/music   # your PUID:PGID
```

To use a library that already lives elsewhere, mount it at `./data/music` instead of copying it (a symbolic link does not work: the containers would not see its target):

```bash
sudo mount --bind /srv/music ./data/music
# permanent: add to /etc/fstab
#   /srv/music  /path/to/ownify/data/music  none  bind  0  0
```

- **Permissions.** The files must be writable by the backend's user (`PUID:PGID`, 1000 by default): ReplayGain tags (and covers, with `COVER_EMBED=all`) are written into the files and the lyrics files (`.ttml` / `.txt`) next to them. Files in `./data/music` are **never moved or renamed**.
- **Tags.** Title, artist, album artist, album, track and disc numbers, ISRC and length are read from the tags. Missing ones are taken from the names: the folder as the album, its parent as the artist, the file name as the title. A single file without an album tag is registered as a track. Hidden files and folders are skipped. Optional: files tagged with a MusicBrainz tagger (such as Picard) tell Ownify for certain who the artist is, so the artist's page is never about a namesake.
- **When.** The library is scanned on every start, every `LIBRARY_SCAN_INTERVAL_HOURS` (default 24; `0` = only on start and on demand), by `/scan` in the bot and by the **Scan library** button on the Mini App's Library page. One scan runs at a time; asking for another one while it runs starts nothing.
- **Settling.** A folder is registered once nothing in it changed for `LIBRARY_SCAN_SETTLE_SECONDS` (default 120), so a folder that is still being copied waits for the next scan. Folders and files Ownify already knows are skipped; a scan never registers anything twice.
- **Report.** The result appears where you started the scan: after `/scan` in the bot chat, after **Scan library** in the Mini App itself. A scheduled scan reports to the bot chat only when it found something (to the first administrator). With up to five new folders each album gets its own status card; with more, one summary covers them, and another message follows once all of them are done.
- **Then** each new album goes the usual way: formats are read, lyrics are fetched and translated by your settings, loudness is measured and ReplayGain written, gapless playback is checked, and Navidrome rescans. Every album shows up in `/history` and in the Mini App's queue.

**Deleting music.** Delete an album or a track in the Mini App or with `🗑 Delete from the library` on the `/status` card of its request. Administrators may delete anything, another user only what nobody else has requested. Deleting is final: there is no trash, and the daily backup holds no music. The album stays in the history as deleted and can be added again. A folder that the library scan has not registered yet cannot be deleted from Telegram.

### 7.1 Importing an Archive

Files that are not sorted yet — without tags, with odd names, several albums in one folder — go into `./data/import`. Ownify looks there every `IMPORT_WATCH_MINUTES` minutes (default 10) and takes what has not changed for `LIBRARY_SCAN_SETTLE_SECONDS`. An administrator can also start it at once: Mini App → Settings → Administration → Import, where **Check first** only tells what would happen.

- **Names.** What a tag does not say comes from the name of the file (`01 - Artist - Title`), then from its folder (`Artist - Album (1999)`). Files land in `./data/music/Artist/Album/01 - Title.flac`, a song without an album in `Artist/Singles`. The originals are not changed.
- **Your own things.** Lyrics beside a file (`.ttml`, `.lrc`, `.elrc`, `.txt`) or inside it keep their text and are never translated on their own; synced ones become a `.ttml`; a cover of the folder or inside the files comes along.
- **Space.** The loudness is written into every file of the library, so originals that stay take their space a second time. For a large archive choose **Move** (`IMPORT_STRATEGY=move`): a file leaves the folder only after its copy has been compared.
- **A song you already have** in another file is left out until you choose: skip, replace (play counts, stars and playlists stay) or keep both.
- **Translation** is off for imports (`IMPORT_TRANSLATE=true` switches it on); an album can be translated later.
- **By sound.** With a free key of [acoustid.org](https://acoustid.org/) in `ACOUSTID_API_KEY`, songs that nothing names are recognised by their sound; from 2027 on `ACOUSTID_USER_KEY` is needed too.

From a terminal, with progress and questions:

```bash
docker compose exec backend python -m app.cli import --dry-run
docker compose exec backend python -m app.cli import --move
```

`--yes` asks nothing, `--format=json` is for scripts; a folder is named as the container sees it. The exit code is `0` when everything is in the library, `3` when files were left out, `1` when the import stopped, `2` when it could not start.

### 7.2 Files in the Browser (Optional)

Quickest: `./ownify modules on files`. By hand: add `files` to `COMPOSE_PROFILES` in the root `.env` and run `docker compose up -d --wait`. The Import page of the Mini App then has **Open files**: a file manager (FileBrowser Quantum) for `./data/import`, without a password of its own. Only administrators can open it; the library is shown there but cannot be changed. It needs about 512 MB of memory and publishes no port.

### 7.3 Trimming Silence

The bot asks about tracks with more than `SILENCE_SUGGEST_SECONDS` of silence at an end; Settings → Storage → **Long silence** in the Mini App lists all of them. Any other part can be chosen on the waveform of a track's page, in the card **Trim**.

What is cut off is gone: there is no undo, and the daily archive has no music. Administrators can trim everything, others what nobody else requested. The file keeps its place, so play counts, stars and playlists stay.

### 7.4 Lyrics Files You Already Have

A library that comes with `.lrc` files keeps them: they are shown, corrected and trimmed as they are. In a file with two languages, though, a player cannot tell what is sung from its translation, and may light up the wrong line. This turns every `.lrc` (and `.elrc`) below `./data/music` into a `.ttml`; plain `.txt` files stay:

```bash
docker compose exec backend python -m app.lyrics.convert_lrc_to_ttml --dry-run
docker compose exec backend python -m app.lyrics.convert_lrc_to_ttml --rescan
```

The first command only lists what would happen. The second one replaces the files, tells the database and has Navidrome look at the library: until then a player gets no lyrics for these tracks. `--keep` leaves the old files, a folder relative to `./data/music` limits the work to it. Files without any time are named and stay.

## 8. Smoke Test

The bot's texts are quoted in English here and below; yours come in your interface language.

0. Send `/doctor` to the bot as an administrator: every row is green or says which setting is missing.
1. Put a small album into `./data/music/Artist/Album/` ([Adding Music](#7-adding-music)) and wait two minutes, or longer if copying takes time.
2. Send `/scan` to the bot → "🔎 Scanning the library…" → "📚 Library scan: 1 new folder added." and a status card for the album: "🔎 Searching and translating lyrics: …" → "✅ …: 9 tracks saved (…)".
3. Lyrics files appear next to the audio — `.ttml` (synced) or `.txt` (plain). `docker compose logs backend` shows the audio analysis (per-track LUFS, true peak, tag writes):
   ```bash
   docker compose logs backend | grep -i replaygain
   metaflac --export-tags-to=- "./data/music/Artist/Album/01 Title.flac" | grep REPLAYGAIN
   ```
4. Open Navidrome (`http://<host-ip>:4533/navidrome/` or `https://<your address>/navidrome/`) → the album is there → play a track → open the lyrics panel → the translated lyrics display (synced ones scroll in time).
5. `/scan` again → "📚 Library scan: nothing new."
6. **Mini App:** open it from the `📚 Library` menu button → the home screen shows your library → open the album → the Queue page lists the album, under **Active** or **History**. Tap **Scan library** on the Library page → the button says "Scanning…", then a message in the app shows the result.
7. **Recovery:** add another album, `/scan`, and run `docker compose restart backend` while the card shows "Searching and translating lyrics" → the pipeline resumes by itself and the card reaches the final summary.
8. **Backup:** after the first day (or with `BACKUP_TIME_UTC` set a few minutes ahead), `./data/backups/ownify-backup-YYYY-MM-DD.tar.gz` exists and `tar -tzf` lists `backend/` and `navidrome/` but no `music/` or `backups/`.

## 9. Bot Commands

| Command | Purpose |
|---|---|
| `/start` | The welcome message |
| `/help` | Show all commands |
| `/library` | Open the Mini App (also the `📚 Library` menu button and the `/start library` link) |
| `/status [request_id]` | The current state of a request — your latest one by default, with per-track lyrics status; a finished request can be deleted from the library there |
| `/history [query]` | Your requests, newest first, ten on a page. With a query: those whose artist, album or track matches, in Cyrillic or Latin spelling |
| `/retranslate <request_id> [force] [lang:<code>]` | Re-run lyrics translation for an album (without `force` / `lang:` it shows a language picker) |
| `/lyrics <request_id> <track_number>` | Preview the current lyrics of one track |
| `/retrylyrics <request_id> <track_number>` | Re-run the lyrics pipeline for one track only |
| `/scan` | Scan the library for new folders now |
| `/coverage` | How much of the library has lyrics, and where they came from |
| `/cost` | Tokens and cost of the language model; administrators see everybody |
| `/doctor` | What works and what is not set up; only for administrators |
| `/devices` | Browsers and programs you are signed in with; a code for a new one |
| `/clearcache [lyrics\|translations]` | Empty what the server remembers; only for administrators, not in the menu |
| `/queue` | What is under way for everybody on the server |
| `/invite` | A one-time link for another person, valid for 7 days; only for administrators, not in the menu |
| `/settings` | Your settings: automatic or manual translation, lyrics language, lyrics mode, CJK romanization, interface language and Mini App theme. `/settings language <code>` sets the lyrics language to any two-letter code. |

Every album that Ownify registers is a *request* with a 32-character id, which the backend writes to its log when the scan registers the album (`docker compose logs backend`, "registered as request …"). Most things need no id: tracks that were not translated give the final card a **🌐 Translate** button, and a failed request has a **🔁 Retry** button on its card, in `/status` and in the Mini App's history. Retry repeats what failed: with the files in the library, only the lyrics run again. Commands that take a `<request_id>` act only on your own requests; another user's id is refused with "⚠️ This belongs to another user".

### 9.1 `/retranslate`

Re-runs the lyrics pipeline for an album. By default only the tracks that are **pending**, **failed**, had **no lyrics found**, or were flagged **partially translated** (`translated_low_quality`) are retried; translated tracks are kept. With `force`, all tracks are processed from scratch (existing lyrics files are deleted and rewritten) — except `instrumental` tracks, which are never reset. The request must be finished (no run in progress).

```
/retranslate <request_id> [force] [lang:<code>]
```

- `<request_id>` — required, the 32-character id.
- `force` — optional (case-insensitive): re-translate **all** non-instrumental tracks.
- `lang:<code>` — optional language for this run only, 2–5 characters (e.g. `lang:en`, `lang:de`); without it your language setting is used.

Tokens may appear in any order; unknown tokens are ignored.

**Language picker:** without `force` and `lang:` the bot replies "🌐 Choose translation language:" with buttons for 17 languages (`🇬🇧 English`, `🇩🇪 German`, `🇯🇵 Japanese`…), eight on a page (`‹` `›` turn it): your lyrics language first, then the ones you used lately and your interface language, then the rest by name. A `⚡ Force re-translate all` button stands below. Any other language goes with `lang:<code>`.

```
/retranslate 8f14e45fceea167a5a36dedd4bea2543
```
Show the language picker.

```
/retranslate 8f14e45fceea167a5a36dedd4bea2543 lang:en
```
Retry only the pending, failed, not-found and partially translated tracks, into English.

```
/retranslate 8f14e45fceea167a5a36dedd4bea2543 force
```
Re-translate every non-instrumental track from scratch.

```
/retranslate 8f14e45fceea167a5a36dedd4bea2543 force lang:en
```
Re-translate the whole album into English.

The bot replies with the number of re-processed and skipped tracks and sends "🔄 Re-translation complete." when the run finishes (the status card is updated too).

Tracks corrected by hand are left alone, also with `force`; the summary names how many.

### 9.2 `/library`

Opens the Mini App with a `📚 Open Library` button; the app signs you in through your Telegram identity. The same app opens from the `📚 Library` menu button, the link `https://t.me/<yourbot>?start=library` and, after the BotFather `/newapp` step, `https://t.me/<yourbot>/library`. "🛠 The Mini App is not configured" means `MINI_APP_URL` is empty ([Enable the Mini App](#11-enable-the-mini-app-optional-but-recommended)).

### 9.3 `/lyrics`

```
/lyrics <request_id> <track_number>
```

Shows the track's title, its lyrics status, the detected language and the first `LYRICS_PREVIEW_MAX_LINES` lines of its lyrics file (`⋯ truncated` follows a cut preview). A track without a lyrics file (e.g. `instrumental` or `not_found`) replies "⚠️ There are no saved lyrics for this track".

### 9.4 `/retrylyrics`

```
/retrylyrics <request_id> <track_number>
```

Re-runs the lyrics pipeline for ONE track and leaves the others untouched. The request must be finished and the track retryable (`pending`, `not_found`, `failed` or `translated_low_quality`). The bot confirms with "🔄 Re-translating track {n} of …" and reports the result with "🔄 Track {n} re-translated: …". A translated track replies "⚠️ The lyrics are already up to date", a running request "⚠️ The lyrics are already being processed: wait until it finishes".

Lyrics somebody corrected are replaced only after a question.

### 9.5 `/scan`

Starts a library scan at once ([Adding Music](#7-adding-music)); the report follows in the chat. While a scan runs, the bot replies "⚠️ A library scan is already running: its report is on the way".

### 9.6 `/devices`

The Mini App also opens in an ordinary browser, at the public address of your server. Send `/devices` to the bot in a private chat, tap **Add a device** and type the code on the page within ten minutes. A code works once. The bot tells you about every sign-in, with a button that ends it, and the list signs any device out.

A browser needs the HTTPS address of the server (or `localhost`): over plain HTTP it does not sign in. When the server cannot reach Telegram, make a code there:

```bash
docker compose exec backend python -m app.cli device-code <Telegram id>
```

## 10. Updating

```bash
git pull
docker compose pull
docker compose up -d --wait
```

`git pull` brings the compose files that belong to the new images. Where a version needs more, [`CHANGELOG.md`](CHANGELOG.md) says so under **Upgrading**.

From source instead: `git pull && docker compose build --pull && docker compose up -d --wait`. Data under `./data/` is never touched by updates; the database schema follows by itself. The containers run the code baked into their images — no source directory is mounted. Third-party images (Navidrome, nginx, ngrok, Caddy) are pinned in `docker-compose.yml` and change with an Ownify update.

Values you set in the `.env` files stay as they are. In particular, `LYRICS_TARGET_LANGUAGE=ru` in `backend/.env` keeps Russian lyrics for everybody who has not chosen a language; empty the value to follow each user's interface language.

### 10.1 Development Mode

For working on the code, `docker-compose.dev.yml` mounts `./backend/app`, `./tg_bot/app`, `./extensions` and the interface texts `./locales` **read-only** and restarts the processes when a Python file changes (uvicorn `--reload` for the backend, `watchfiles` for the bot; polling is forced so edits on a Windows or macOS host are noticed):

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d
```

The overlay also publishes the backend on `127.0.0.1:8000` with `TMA_DEV_MODE=true` (mock user `0` allowed) for the Mini App browser loop: `cd mini_app && npm ci && npm run dev`, then open `http://localhost:5173`. `http://localhost:5173/dev/components` shows every component of the Mini App. A changed text of the bot needs `docker compose restart tg_bot`, one of the Mini App a restart of `npm run dev`; a dependency, Dockerfile or migration change still requires `docker compose build`. Never use the overlay on a production server; it is deliberately not named `docker-compose.override.yml`, which compose would load automatically.

### 10.2 Automatic Schema Migrations

The database schema (of `./data/backend/ownify.db`, or of PostgreSQL) is managed by Alembic and applied automatically every time the backend starts. There are no manual migration commands:

- **Fresh deployment** (empty `./data`): the full schema is created — the log shows `fresh`.
- **Later updates:** pending migrations apply — the log shows `upgraded`. Migrations only add tables and columns.
- A database the backend does not recognise is **refused** at startup with a clear error; the backend never marks a schema state that does not match reality.

Verify at any time (with SQLite):

```bash
docker compose exec backend python -c "
import sqlite3
con = sqlite3.connect('/data/backend/ownify.db')
print(con.execute('select * from alembic_version').fetchall())
"
```

### 10.3 Extensions

Ownify is the core; new features come as extensions — module folders under `extensions/`. `ENABLED_EXTENSIONS` in the root `.env` lists the modules that run, comma-separated; it is empty by default, and a module not named there is skipped (its tables stay untouched). A module with containers of its own also names its `compose.yml` in `COMPOSE_FILE`. How to write one: [`EXTENSIONS.md`](EXTENSIONS.md). Three modules come with Ownify: [Radar](#12-radar), [Metrics](#14-metrics) and [Karaoke](#15-karaoke).

## 11. Backups and Restore

The backend runs a daily backup itself (no extra container, no cron on the host), configured by the [Operations, Backups and Library Registration](#43-operations-backups-and-library-registration) variables. It is silent by design — check `docker compose logs backend`.

### 11.1 What Is Backed Up

Every top-level folder under `./data/` **except** `music/`, `import/`, `filebrowser/`, `rclone/` and `backups/`:

| Included | Contents |
|---|---|
| `backend/` | The Ownify database — a **consistent snapshot** taken with SQLite's online backup API, never the live WAL files; with [PostgreSQL](#13-postgresql-optional) a copy of it as an SQLite file |
| `navidrome/` | Navidrome database (snapshotted the same way) and cache |
| `caddy/` | Caddy's certificates and state (with the `caddy` profile) |
| *(any other folder)* | Picked up automatically |

`music/` is your library — backing it up would double the disk footprint; copy it with your own tools. `backups/` is never archived into itself.

### 11.2 Schedule and Catch-Up

- One archive per day at `BACKUP_TIME_UTC` (default `00:00` UTC): `./data/backups/ownify-backup-YYYY-MM-DD.tar.gz`.
- **Catch-up:** if the server was down at the scheduled time, the next start creates today's archive at once, exactly once.
- **Restarts never duplicate:** the UTC date in the file name is the key.
- **Retention:** only the newest `BACKUP_RETENTION_COUNT` archives are kept (default 14); `0` keeps all.
- Archives are written under a `.part` name and renamed when complete — an interrupted backup never looks finished.
- **Trying it out:** once in `BACKUP_TEST_DAYS` days the newest archive is read from start to end and the databases in it are checked; the administrators hear when it is damaged.

### 11.3 Restore

1. Stop the stack:
   ```bash
   docker compose down
   ```
2. Extract the archive over `./data/`:
   ```bash
   tar -xzf ./data/backups/ownify-backup-YYYY-MM-DD.tar.gz -C ./data/
   ```
   This overwrites the archived folders with their saved state; `music/` is untouched.
3. Start the stack:
   ```bash
   docker compose up -d --wait
   ```
   The restored database is a consistent snapshot and carries its own schema version; the migrations pick it up normally.

> **Verify a backup without restoring it:**
> ```bash
> mkdir -p /tmp/ownify-verify && tar -xzf ./data/backups/ownify-backup-YYYY-MM-DD.tar.gz -C /tmp/ownify-verify
> sqlite3 /tmp/ownify-verify/backend/ownify.db "select count(*) from requests;"
> rm -rf /tmp/ownify-verify
> ```
> A real row count (not an error) proves the snapshot is valid.

### 11.4 Copies Outside the House (Optional)

An archive beside the server is lost together with it. The optional `rclone` service copies the archives to almost any storage: another computer over SFTP, an S3 bucket, a cloud drive.

> The archives hold every key and token of this server. Use an encrypted remote (`crypt`), as below, and keep its two passwords somewhere other than this server: without them the copies cannot be read.

1. Create the remotes. The first command asks for your storage; name it `storage`. In the second run choose the type `crypt`, the name `secret` and the remote `storage:ownify`, and let rclone generate both passwords.

   ```bash
   docker compose run --rm -it --no-deps rclone config
   docker compose run --rm -it --no-deps rclone config
   ```

   The configuration is in `./data/rclone/rclone.conf`; no backup holds it, so copy it to a safe place yourself.
2. In the root `.env` add `offsite` to `COMPOSE_PROFILES` (after a comma) and set `OFFSITE_PASSWORD` to a random string (`openssl rand -hex 24`).
3. In `backend/.env` set `OFFSITE_REMOTE=secret:archives`.
4. `docker compose up -d --wait`. Within a few minutes the backend copies the archives that are there; `/doctor` shows how it went.

The newest `OFFSITE_RETENTION_COUNT` archives stay there (default 30). Nothing but files with the name of an archive is ever deleted. To get one back:

```bash
docker compose run --rm --no-deps -v "$PWD:/restore" rclone copy secret:archives/ownify-backup-YYYY-MM-DD.tar.gz /restore
```

## 12. Radar

Radar suggests tracks your library does not have. It uses the LLM key of the backend ([LLM API Key](#2-llm-api-key)) and needs no account.

Quickest: `./ownify modules on discovery`. By hand:

1. Append the lines of `extensions/discovery/compose.env.example` to the root `.env` and set `EXTENSION_DISCOVERY_TOKEN` to a random string (`openssl rand -hex 32`). If `COMPOSE_FILE` or `ENABLED_EXTENSIONS` is already there, add to its value instead: files are separated by `:`, modules by `,`.
2. Start its container:
   ```bash
   docker compose up -d --wait
   ```
3. Open **Radar** in the Mini App and tap **New selection**. **Similar tracks** appears on albums and tracks in the Mini App and on finished cards of the bot; how far to look and how many tracks to suggest is in the settings.

`/health` of the backend shows `discovery_reachable`; `docker compose logs discovery` shows why a selection failed. The module's button calls are limited per user by `RATE_LIMIT_ACTIONS` (default `20/minute`), its LLM requests by `EXTENSION_LLM_DAILY_LIMIT` (default `100` a day), both in `backend/.env`.

> **What leaves your server.** The names of tracks you played, or of the album or tracks you start from, go to your LLM provider. The names of the suggested tracks go to the public catalogs that Radar checks them with (Deezer and iTunes), and your phone loads covers and previews straight from them. Nothing is sent until somebody asks for a selection.

To switch it off, take `discovery` out of `ENABLED_EXTENSIONS` and its file out of `COMPOSE_FILE`, then run `docker compose up -d --remove-orphans`.

## 13. PostgreSQL (Optional)

A home server needs nothing beyond the default SQLite file. PostgreSQL is there for those who already run one or have many people at once.

1. In the root `.env`: add `postgres` to `COMPOSE_PROFILES` (`COMPOSE_PROFILES=ngrok,postgres`), set `POSTGRES_PASSWORD` (letters and digits, `openssl rand -hex 24`) and `DATABASE_URL=postgresql://ownify:${POSTGRES_PASSWORD}@postgres:5432/ownify`. For a server of your own leave the profile out and give its address; encode special characters of the password (`@` is `%40`).
2. Move the data (skip this on a new installation):
   ```bash
   docker compose stop backend
   docker compose up -d --wait postgres
   docker compose run --rm backend python -m app.db.copy_database /data/backend/ownify.db
   ```
   The last line says how many rows were copied. The file stays as it was.
3. Start everything: `docker compose up -d --wait`.

To go back, stop the backend, move the old `./data/backend/ownify.db` away, run the same command with `--to-file /data/backend/ownify.db`, empty `DATABASE_URL` and start again.

The daily backup holds the database as `backend/ownify.db`, whichever is in use. To restore it into PostgreSQL, empty the server first (`docker compose down`, `docker volume rm ownify_postgres-data`) and copy the file as in step 2.

A newer major version of PostgreSQL does not read the volume of an older one: copy to a file, change the version, copy back.

## 14. Metrics

Charts of what the server does. Prometheus and Grafana take about 400 MB of memory.

Quickest: `./ownify modules on metrics`. By hand:

1. Append the lines of `extensions/metrics/compose.env.example` to the root `.env` and fill in `METRICS_TOKEN` (`openssl rand -hex 32`) and `GRAFANA_ADMIN_PASSWORD`. If `COMPOSE_FILE` or `ENABLED_EXTENSIONS` is already there, add to its value instead: files are separated by `:`, modules by `,`.
2. `docker compose up -d --wait`.
3. Open `http://localhost:3000` on the server and sign in as `admin`. From another computer use an SSH tunnel: `ssh -L 3000:localhost:3000 you@server`, then the same address.

The numbers are kept for 90 days (`METRICS_RETENTION`) in Docker volumes that the daily backup does not hold. A Prometheus of your own can ask `http://backend:8000/api/v1/metrics` with the token as `Authorization: Bearer …`.

## 15. Karaoke

Karaoke needs a 64-bit processor, up to 2 GB of free memory while it works and about 700 MB on the disk for its models. A song of four minutes takes a few minutes.

Quickest: `./ownify modules on karaoke`. By hand:

1. Append the lines of `extensions/karaoke/compose.env.example` to the root `.env` and set `EXTENSION_KARAOKE_TOKEN` to a random string (`openssl rand -hex 32`). If `COMPOSE_FILE` or `ENABLED_EXTENSIONS` is already there, add to its value instead: files are separated by `:`, modules by `,`.
2. Start its container:
   ```bash
   docker compose up -d --wait
   ```
3. **Word-by-word lyrics** and **Instrumental track** appear on tracks, albums and requests in the Mini App and on finished cards of the bot. The first use fetches the models from huggingface.co into the volume `karaoke-models`.

`/health` of the backend shows `karaoke_reachable`; `docker compose logs karaoke` shows why nothing was made for a track. `KARAOKE_THREADS` limits how many processor threads it uses (default: half of them). Where huggingface.co cannot be reached, put the three files that the log names into a folder of a web server and give its address as `KARAOKE_MODELS_URL`.

The times of the words go into the lyrics file of the track, `Song.ttml`; the version without the voice stands beside it as `Song [Instrumental].flac`, on disc 99 of the album. Both follow the track when it is trimmed or deleted, and stay when the module is switched off. When the track is replaced by a better file, the word times stay and the instrumental goes: make it anew.

> **What leaves your server.** Nothing: the sound and the lyrics are processed in the container. It only fetches its models.

To switch it off, take `karaoke` out of `ENABLED_EXTENSIONS` and its file out of `COMPOSE_FILE`, then run `docker compose up -d --remove-orphans`.
