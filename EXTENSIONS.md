# Writing an Ownify Extension

<p align="center">
  <strong>English</strong> · <a href="EXTENSIONS.ru.md">Русский</a>
</p>

Ownify is a small core with extension points. A feature that not every installation needs — a new kind of page, a new background job, a service in another language — is written as a **module**: one folder in `extensions/` that adds a part to each service it extends. The core never imports or names a module; it only reads what modules register. This document shows how a module is built, on the example of a module called `hello`.

## 1. The Module Folder

Everything a module adds lives in `extensions/<name>/`:

```
extensions/hello/
  backend/              the backend's part: a Python package, imported as app.extensions.hello
    __init__.py         register(registry) — the entry point
    settings.py         its settings (optional)
    requirements.txt    its Python packages, installed when the image is built (optional)
    migrations/         its Alembic revisions (optional)
  tg_bot/               the bot's part: a Python package, imported as app.extensions.hello
    __init__.py         register(registry)
  mini_app/             the Mini App's part
    index.tsx           default export: an OwnifyExtension
  locales/<language>/   its texts: common.ftl (bot and Mini App), bot.ftl, mini_app.ftl
  tests/backend/        tests of the backend part (run by the backend's suite)
  tests/tg_bot/         tests of the bot part (run by the bot's suite)
  tests/mini_app/       screens.ts: its screens for the screenshot pass (optional)
  contracts/            its fragments of the bot ↔ backend contract (optional)
  services/             its own containers (optional), e.g. services/worker/
  compose.yml           those containers and anything it changes in the core's services
  compose.env.example   the lines it adds to the root .env
  installer.py          how the wizard offers it (optional)
  .env.example          its settings (copied to extensions/<name>/.env)
```

Every part is optional: a module may extend only the bot, or only the Mini App. The module's name is the folder name — lower case, a valid Python identifier.

**How the parts reach the services.** Each service builds from its own folder plus the build context `extensions` (`additional_contexts` in `docker-compose.yml`, `--build-context extensions=./extensions` for `docker build`). The backend's Dockerfile keeps only the `backend/` parts (and `tests/backend/` in its test image), the bot's only the `tg_bot/` parts with their texts; a service never receives another service's part. The bot and the Mini App also take the core's texts from the build context `locales` (`./locales`). The Mini App's `prebuild` / `predev` script copies every `mini_app/` part into `src/extensions/<name>/` and the texts into `src/locales/` (git ignores the copies), so Vite builds it with the core.

**The switch.** A module runs only when the root `.env` names it:

```bash
ENABLED_EXTENSIONS=hello,other
```

The backend and the bot load only the named modules (an unknown name is logged once and ignored). The Mini App is built once with every module it has and asks the backend (`GET /api/v1/tma/extensions`) which are enabled; the rest stay hidden. Backend and bot need a restart after the switch changes; a rebuild is needed only when a module folder is added or removed.

### 1.1 Texts

Every text a user reads is a message of a [Fluent](https://projectfluent.org) catalog, never a string in the code. A module brings its own catalogs beside those of the core (`locales/`):

- English (`locales/en/`) is required and is the source; a language or a message a module lacks shows in English. The languages are those of `locales/languages.json`.
- Every id starts with the module's name (`hello-title`). The end of an id sets a length limit: `-button` 30 characters, `-command` 64, `-alert` 200.
- `bot.ftl` may use `<b>`, `<i>` and `<code>`; values put into a text are escaped by the bot. The Mini App's texts have no markup.
- A comment above a message tells translators where it stands and what its values are.

```ftl
# extensions/hello/locales/en/mini_app.ftl
# in the navigation: one short word
hello-nav = Hello
hello-title = Greetings
# $name — first name in Telegram
hello-text = Hello, { $name }!
```

`python scripts/check_catalogs.py` checks the catalogs of the core and of every module (it needs `fluent.syntax`, pinned in `tg_bot/requirements.txt`).

## 2. Rules

1. **The core never names a module.** When a module needs something the core does not offer, the core gets a new extension point with a neutral name — never an `if` for one module.
2. **No code shared between services.** The backend, the bot and the Mini App are separate programs; the parts of one module never import each other. They talk the way the core's services do: the bot calls the backend's internal API, the backend sends the bot notifications, the Mini App calls the backend's Mini App API.
3. **A part imports the core by its usual names:** `from app.… import …` in Python, `../../api/client` in the Mini App (relative to `src/extensions/<name>/`). A Mini App part imports `ui`, `api/`, `hooks/`, `i18n/` and `extensions/types` of the app and nothing else of it, and never another module.
4. **Same quality rules as the core:** small files grouped by meaning, tests next to the code they test (in `tests/backend/` and `tests/tg_bot/`), additive migrations only, which run on SQLite and PostgreSQL: `sa.false()` instead of `text("0")`, `TELEGRAM_ID` of `app.db.models` for Telegram ids, `insert_for` for upserts.
5. **Fail loudly.** A module that fails to import or to register stops the start with its name in the error, instead of starting with part of the application missing.

## 3. Backend

The backend imports `extensions/<name>/backend/` as the package `app.extensions.<name>` and calls its `register(registry)` once, before the application is built. The registry only records; the core reads it while it builds the application.

```python
# extensions/hello/backend/__init__.py
from fastapi import APIRouter, Depends

from app.api.deps import verify_tma_user
from app.core.tma_auth import TmaUser

router = APIRouter()


@router.get("/tma/hello")
async def hello(user: TmaUser = Depends(verify_tma_user)) -> dict[str, str | None]:
    return {"name": user.first_name or None}


def register(registry) -> None:
    registry.add_router(router, prefix="/api/v1")
```

Routes under `/api/v1/tma/` are reachable from the Mini App through the gateway and authenticated by Telegram's signed `initData` or the session of a device (`verify_tma_user` — the route sees no difference); every other `/api/` route stays inside the Docker network and is meant for the bot (with the internal token, `verify_internal_token`).

### 3.1 Extension Points

| Method | What it adds |
|---|---|
| `add_router(router, prefix="")` | API routes (a FastAPI `APIRouter`) |
| `add_settings(Model)` / `settings(Model)` | a settings model read from the backend's environment (`backend/.env`, the module's `.env`); `settings()` returns its one instance |
| `add_statuses(statuses, before="importing", waiting=())` | request statuses inserted into the request lifecycle before a core status; `waiting` names those in which a request waits for the user: the queue lists such a request even while the playlist it belongs to is under way |
| `add_problem_codes({code: params})` | codes for what can go wrong, with the names of their params: raise `ProblemError(status, code, detail, params=…)` (`app.core.problems`) instead of an `HTTPException`, or fail a request with the code; the bot and the Mini App show the text `<module>-problem-<code>` of `common.ftl`, `detail` is English for logs and API clients |
| `add_retry_handler(source_types, handler)` | the **Retry** button for failed requests the module created that brought no files: `await handler(state, request, card)` starts a new request from the same input, shown on `card`, and returns its id. `card.telegram_user_id`, when set, is the person the new request belongs to (somebody asked for a shared release whose files are gone); otherwise it is the person of `request` |
| `add_task(name, factory, supervisor=True)` | a background task started with the application: `await factory(state)`; `name` looks like `hello:job` |
| `add_startup(hook)` / `add_shutdown(hook)` | `await hook(state)` once the core services exist / when the application stops |
| `add_recovery(handler)` | resumes the module's unfinished work after a restart, after the core's own recovery |
| `add_migrations(path, branch)` | an Alembic version location with its own branch (§3.3) |
| `add_before_migrations(hook)` | `await hook(engine, database_path)` before the migrations run (one-time data moves) |
| `set_track_lister(lister)` | completes the records of a lyrics run (at most one module may set it) |
| `add_lyrics_source(source)` | a lyrics source asked before the core's providers; `labels` (`{provider: name}`) names its providers in `/coverage` |
| `add_request_view(builder, schemas, load=None)` | extra fields of the request responses (§3.4); `async load(session, requests)` returns `{request id: fields}` for the fields that take a query, once per response |
| `add_client_operations([(method, path), …])` | routes of the Mini App's API other programs may rely on (§3.5) |
| `add_bot_operations([(method, path), …])` | internal API operations the bot's part calls — they make the module's fragment of the contract (§3.5) |
| `add_notifications(schema_path)` | the module's fragment of the notification contract (§3.5) |
| `add_notification_fields(type, fields)` | the module's fields of a core notification: `fields(request)` returns them |
| `add_user_settings(Model, defaults)` | per-user settings: `Model`'s optional fields with their validation, `defaults()` their server defaults; the core stores them and serves them with its own in `/settings` and the Mini App |
| `add_server_settings(Model, target, changed=None)` | settings an administrator changes for everybody: `Model`'s optional fields with their validation, `target()` the settings object with fields of the same names. Read that object each time and a change is live; `await changed(state)` runs after one for whoever keeps a copy |
| `add_notification_preference(setting, types, samples=False)` | notification types a person can switch off with a setting (of `add_user_settings`, or `notify_lyrics` / `notify_scans` of the core); `samples` marks a stream such as progress. A message the person waits for is sent with `notify(…, asked=True)` |
| `add_question_notifications(types)` | types that ask something and therefore come in quiet hours too |
| `add_health(name, check)` | a component of `/health`: `await check(state)` answers reachable or not (reported as `<name>_reachable`) |
| `add_checks(checks)` | rows of the configuration check (`/doctor`): `checks(state)` lists `Check(name, ask, label=None, watched=False)` of `app.checks.board`; `await ask()` answers `OK`, `OFF`, `warning(code)` or `failed(code)`. Without a `label` the name is the text `<module>-check-<name>` of `common.ftl`; `watched` ones are asked every few minutes, and the administrators hear when one fails twice |
| `add_backup_exclusions(names)` | top-level folders of `data/` the daily backup leaves out (caches, work folders) |
| `add_deletion_hook(hook)` | called before files are deleted from the library: `await hook(state, deletion)` with `deletion.request_ids` and `deletion.paths`; a failing hook is logged and does not stop the deletion |
| `add_storage_area(name, folders, keep_seconds=None)` | a row of Settings → Storage: `folders(state)` are its paths, `await keep_seconds(state)` the age after which a clean-up removes a file (`None`: nothing now). Without `keep_seconds` nothing of it is ever removed |

`state` is the application state (`app.state`) with every core service: the database session factory (`state.session_factory`), the HTTP client (`state.http_client`), the task manager (`state.task_manager`), the bot notifier (`state.tg_notifier`), the request pipeline (`state.request_pipeline`), the lyrics and audio services; the core settings come from `app.config.get_settings()`. A startup hook may put the module's own services there for its routes and tasks.

**Writing into audio files.** `with writable(path) as target:` (`app.pipeline.file_tags_writer`) — write to `target`, never to `path`. A file with other hard links is written as a copy that replaces it, so the other links keep their bytes.

**What happens.** `record(event, **fields)` (`app.core.journal`) writes an event into the audit log; `add_reader(reader)` hands every event of the server to a function of yours, as `extensions/metrics/` does.

### 3.2 Settings

```python
# extensions/hello/backend/settings.py
from pydantic import Field

from app.config import Settings


class HelloSettings(Settings):
    """The core settings plus the module's, read from backend/.env."""

    hello_greeting: str = Field(default="Hello", alias="HELLO_GREETING")
```

Register it with `registry.add_settings(HelloSettings)` and read it with `registry.settings(HelloSettings)` (one instance per process; a bad value stops the start). List every variable in `extensions/hello/.env.example`; `scripts/check_docs.py` checks that every alias is listed.

**Where the values live.** The owner copies the template to `extensions/hello/.env`, and the module's compose file hands it to the backend next to `backend/.env` (optional, so the module also works with the lines appended to `backend/.env`):

```yaml
services:
  backend:
    env_file:
      - path: extensions/hello/.env
        required: false
```

**Name every variable with the module's prefix** (`HELLO_GREETING`, never `GREETING` or `SERVICE_URL`): all modules and the core share one backend environment, so an unprefixed name can collide with the core's or another module's setting. Variables for compose itself (images, secrets shared with the module's containers) still go to the root `.env` through `compose.env.example`.

### 3.3 Database

The database (one SQLite file, or PostgreSQL) is migrated by Alembic at start. The core's revisions form the branch `core`; a module adds its own branch in its own folder:

```python
# extensions/hello/backend/__init__.py
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


def register(registry) -> None:
    registry.add_migrations(MIGRATIONS, "hello")
```

```python
# extensions/hello/backend/migrations/hello_0001_tables.py
"""The tables of the hello module."""

import sqlalchemy as sa
from alembic import op

revision = "hello_0001"
down_revision = None
branch_labels = ("hello",)
depends_on = "core_0001"


def upgrade() -> None:
    op.create_table(
        "hello_greetings",
        sa.Column("request_id", sa.String(32), sa.ForeignKey("requests.id"),
                  primary_key=True),
        sa.Column("text", sa.String, nullable=False),
    )


def downgrade() -> None:
    op.drop_table("hello_greetings")
```

Name revisions `<module>_0001`, `<module>_0002`, …; the first one has no `down_revision`, its own `branch_labels` and `depends_on` a core revision. Models subclass the core's `Base` (`from app.db.base import Base`) and may relate to the core's `Request` and `Track`; never add columns to core tables — keep the module's data in its own tables, keyed by the core's ids. A switched-off module keeps its tables; its pending revisions wait until it is switched on again.

### 3.4 Request Fields

A module that knows more about a request than the core adds fields to the request responses (`RequestDetailResponse`, `RequestListItem`, `TmaRequestDetailResponse`, `TmaQueueItem`, `TmaHistoryItem`):

```python
from pydantic import BaseModel


class HelloFields(BaseModel):
    greeting: str | None = None


def hello_fields(request) -> dict:
    return {"greeting": "Hello"}


def register(registry) -> None:
    registry.add_request_view(
        hello_fields,
        {"TmaRequestDetailResponse": HelloFields, "TmaQueueItem": HelloFields},
    )
```

The fields appear in the API documentation and in the module's contract fragment.

### 3.5 Contracts With the Bot

The bot and the backend are checked against a contract in `contracts/`: the internal API the bot calls and one JSON Schema per notification type. A module keeps its fragments in `extensions/<name>/contracts/`:

- `internal-api.json` — generated: `add_bot_operations` lists the module's routes the bot calls, and `python -m app.contracts` (in the backend's image, with `contracts/` and `extensions/` mounted) writes the core's file and every module's fragment;
- `problems.json` — generated by the same command from `add_problem_codes`; `scripts/check_catalogs.py` requires a text for every code in it;
- `notifications.json` — written by hand: the module's notification types and its fields of core notifications; registered with `add_notifications(path)`.
- `client-api.json` — generated from `add_client_operations([("get", "/api/v1/tma/…"), …])`: the module's routes other programs may rely on. Within one major version of Ownify it only grows; `python scripts/check_client_api.py` compares it with the last release.

Programs of others start from `contracts/client-api.json`; its `x-events` lists what `GET /api/v1/tma/events` tells. A client has to bear an event, a field or a value it does not know. `python -m e2e --serve` starts a server to try it on.

The test suites of both services merge the core's contract with the fragments of the installed modules and check every call and every notification the tests make.

## 4. Telegram Bot

The bot imports `extensions/<name>/tg_bot/` as `app.extensions.<name>` and calls its `register(registry)`:

```python
# extensions/hello/tg_bot/__init__.py
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.core.texts import t

router = Router(name="hello")


@router.message(Command("hello"))
async def on_hello(message: Message) -> None:
    await message.answer(t("hello-greeting", name=message.from_user.first_name))


def register(registry) -> None:
    registry.add_router(router)
    registry.add_help_lines(help=["hello-help"])
    registry.add_commands({"hello": "hello-command"})
```

```ftl
# extensions/hello/locales/en/bot.ftl
# $name — first name in Telegram
hello-greeting = Hello, { $name }!
hello-help = /hello — say hello
# description of /hello in the command menu
hello-command = Say hello
```

`t(id, **values)` returns the message in the language of the user being answered, as HTML; `plain(…)` returns text for button captions and alerts. Integers follow the plural rules and get digit grouping, so a year or an id is passed as a string.

| Method | What it adds |
|---|---|
| `add_router(router)` | an aiogram router; it runs before the core's fallback, which answers messages nobody handled |
| `add_status_texts({status: id})` | captions of the request statuses the module added; the message `<id>-emoji` is the emoji before the caption |
| `add_card_lines(builder)` | lines of `/status` and of a final card: `builder(request)` returns HTML lines |
| `add_notification_handler(type, NotificationKind(...))` | delivers a notification type the core does not know (render, buttons, progress, terminal, question…); `shareable=True` marks a final summary of an album or a track that offers `[ Share ]` |
| `add_help_lines(start=[id, …], help=[id, …])` | lines of the `/start` and `/help` answers |
| `add_commands({command: id})` | entries of the command menu, in every language the catalogs have |
| `add_settings_section(section)` | a sub-menu of `/settings` for the module's user settings (`SettingsSection` from `app.core.settings_kit`; its `button` is a message id) |
| `add_message_switch(MessageSwitch(key, setting, label))` | a kind of messages in `/settings` → Messages |
| `add_server_section(ServerSection(...))` | a screen of the settings of the server, with buttons made by `server_button(text, key, value)` |
| `add_artist_buttons(builder)` | rows of buttons under the artist card, above the similar artists: `await builder(profile, telegram_user_id, backend_client)` gets the backend's answer about the artist (`name`, `mbid`, `library_id`, `genres`…) and who looks at the card, and returns rows of `InlineKeyboardButton`; it runs again each time the card is completed |

To call the backend, a part subclasses the core's `BackendClient` (`app.core.backend_client`) and uses its `call(method, path, json=…, params=…)` with `path_segment()` for ids; the internal token and the error handling come with it. `render_backend_error(error)` (`app.core.messages`) is the answer to a refusal: the text of its problem code. Every route it calls must be listed with `add_bot_operations` on the backend side.

## 5. Mini App

The Mini App part is `extensions/<name>/mini_app/index.tsx` (or `index.ts`) with a default export:

```tsx
// extensions/hello/mini_app/index.tsx
import { Hand } from 'lucide-react';
import type { OwnifyExtension } from '../types';
import HelloPage from './HelloPage';
import HelloTile from './HelloTile';

const hello: OwnifyExtension = {
  name: 'hello',
  routes: [{ path: '/hello', element: <HelloPage /> }],
  nav: [{ to: '/hello', label: 'hello-nav', icon: Hand }],
  homeTiles: [{ key: 'hello', span: 'w2', component: HelloTile }],
};

export default hello;
```

```tsx
// extensions/hello/mini_app/HelloPage.tsx
import { useQuery } from '@tanstack/react-query';
import { tmaGet } from '../../api/client';
import { Card, ErrorState, Page, RowsSkeleton, useErrorText, useT } from '../../ui';

export default function HelloPage() {
  const t = useT();
  const errorText = useErrorText();
  const hello = useQuery({
    queryKey: ['hello'],
    queryFn: () => tmaGet<{ name: string | null }>('/hello'),
  });
  return (
    <Page title={t('hello-title')}>
      {hello.isPending && <RowsSkeleton />}
      {hello.isError && (
        <ErrorState
          message={errorText(hello.error)}
          onRetry={() => void hello.refetch()}
        />
      )}
      {hello.data && <Card>{t('hello-text', { name: hello.data.name ?? '?' })}</Card>}
    </Page>
  );
}
```

```tsx
// extensions/hello/mini_app/HelloTile.tsx
import { Tile, useT } from '../../ui';

export default function HelloTile() {
  const t = useT();
  return (
    <Tile to="/hello">
      <h2 className="text-card-title text-ink">{t('hello-title')}</h2>
    </Tile>
  );
}
```

| Field | What it adds |
|---|---|
| `routes` | pages (react-router routes); they show only while the module is enabled |
| `nav` | entries of the navigation, after Queue: `{ to, label, icon }`, `label` a message id, `icon` a component of `lucide-react` |
| `homeTiles` | blocks of the home page: `{ key, span, component }`; `span` is `w2`, `w3`, `w4` or `w6`, the columns of a wide window; a component may render nothing |
| `statuses` | `{ status: { label, tone, step?, waitsForUser? } }` for the request statuses the module added: a message id, the meaning of the colour (`ok`, `warn`, `bad`, `info`, `idle`), the stage it belongs to, and whether the request waits for the user |
| `steps` | the statuses that are stages of a request, in order, between `queued` and `importing` |
| `slots` | components placed into the core's pages (below) |
| `storageAreas` | `{ <name>: { label, hint? } }`: message ids for the storage areas its backend part adds |

| Slot | Where | Props |
|---|---|---|
| `request.detail` | the request page, below its title | `{ request }` |
| `request.parts` | the request page of a `playlist` request without tracks, in their place | `{ request }` |
| `queue.item` | a queue row, next to its age | `{ item }` |
| `search.results` | the search page, after the library's results | `{ query }` |
| `library.empty` | buttons while the library is empty, next to **Scan library** | — |
| `suggestion.actions` | a suggested track the library does not have: beside its preview, and among the similar tracks of a track's page (there `link` is `null`) | `{ track: { artist, title, link } }` |
| `album.actions` | the album page, entries of its further actions (`SheetAction` of `ui`) | `{ album, close }` |
| `album.badges` | the album page, chips beside the format | `{ album }` |
| `deletion.note` | the question before a deletion, a sentence about what else it does | `{ preview }` |
| `artist.actions` | the artist page, buttons beside the name | `{ artist: { id, name } }` |
| `artist.detail` | the artist page, sections after the albums of the library | `{ artist: { id, name } }` |
| `settings.sections` | groups of the settings page, below the core's | — |
| `settings.notifications` | rows of the Notifications group of the settings page | — |
| `settings.server` | groups of the settings of the server, after the core's; hooks `useServerSettings`, `useSaveServerSettings` | — |
| `settings.about` | rows of the About group of the settings page | — |

The part calls the backend with the core's client (`tmaGet`, `tmaPost`, `tmaPatch` from `../../api/client`) and uses TanStack Query like the core's pages. `python scripts/check_feature_imports.py` checks the import boundaries.

The app runs in Telegram and in an ordinary browser, so a part never calls Telegram itself: `openExternal` and the core's pages know the difference. A page that asks again and again passes its interval through `usePollInterval(ms)` (`../../hooks/useLive`): it asks rarely while the server itself tells what changes.

For a module that is a container, `useExtensionJob(extension, action, { target?, jobId?, latest? })` starts an action and follows its job (`{ job, isRunning, error, start(params) }`, the module's `data` in `job.data`), and `useLibraryLookup(tracks)` tells which tracks the library has by now (the album's id, `null`, or `undefined` while it is asked).

**Look.** A part is built from `../../ui`: buttons, cards, lists, sheets, pickers, chips, `useT`, `useFormat`, `useErrorText`, `useToast`, `openExternal(url)` (opens a page in the browser instead of the app's window). `/dev/components` shows all of them in a development build. Colours, sizes and corners come from the tokens of `src/styles.css` through Tailwind classes (`bg-surface`, `text-muted`, `rounded-card`); a colour value or `dark:` in a component is a mistake, because the tokens carry both themes. Use `ms-` / `me-` / `start-` / `end-` instead of left and right, and put names in `<bdi>`: the app also runs right to left. `python scripts/check_logical_css.py` checks the classes and colours.

## 6. A Module's Own Containers

A container that only needs buttons, settings and a page to open needs no part in the backend or the bot at all: see [section 7](#7-a-module-as-a-container). This section is about a container that the module's own backend part talks to.

A module may bring services of its own — written in any language — that its backend part talks to over HTTP. They live in `extensions/<name>/services/<service>/` with their own Dockerfile, and the module's `compose.yml` adds them:

```yaml
# extensions/hello/compose.yml — paths are relative to the project folder
services:
  hello-worker:
    build:
      context: ./extensions/hello/services/worker
    expose:
      - "8095"
    environment:
      - HELLO_WORKER_TOKEN=${HELLO_WORKER_TOKEN:-}
    networks:
      - ownify-net
    restart: unless-stopped

  backend:
    environment:
      - HELLO_WORKER_TOKEN=${HELLO_WORKER_TOKEN:-}
```

The owner switches the file on with the lines of `extensions/hello/compose.env.example`, appended to the root `.env`:

```bash
COMPOSE_PATH_SEPARATOR=:
COMPOSE_FILE=docker-compose.yml:extensions/hello/compose.yml
ENABLED_EXTENSIONS=hello
HELLO_WORKER_TOKEN=
```

Keep the container's secrets in its own `.env` (with a `.env.example` next to its Dockerfile), give it only the networks it needs, and protect its API with a shared token. A module whose part runs inside the backend or the bot needs those images built from the clone that contains it (`docker compose build`): the released images hold only the modules of this repository.

### 6.1 In the Wizard

With `installer.py` in its folder a module appears in `./ownify init` and `./ownify modules`:

```python
# extensions/hello/installer.py
from installer.modules import Module

MODULE = Module(
    title="Hello",
    about="greets everybody",
    needs="50 MB of memory",
    secrets=("HELLO_WORKER_TOKEN",),
    russian={"greets everybody": "здоровается со всеми"},
)
```

Switching it on adds the name to `ENABLED_EXTENSIONS` and `extensions/hello/compose.yml` to `COMPOSE_FILE` (`compose=False`: it has none) and makes up the `secrets` that are empty. `ask(setup)` asks questions of its own, `after_start(setup)` runs once the containers are up, `builds=True` says that the released images lack it, so they are built. The file runs on the host with Python 3.10 and may import only `installer` and the standard library.

## 7. A Module as a Container

A container in any language can be a module without a line of Python or TypeScript. It answers one question — `GET /manifest`: what it is called, which settings it has, which buttons it wants and where. The core draws the settings and the buttons in the bot and the Mini App in the reader's language, calls the container when a button is tapped, keeps the state of its jobs, and lends it the language model and the library.

The contract, with every field and limit, is `contracts/remote-extension.json` (JSON Schema). Both directions send the header `X-Extension-Token`; bodies are JSON, unknown fields are ignored on both sides.

### 7.1 A Complete Example

A module `liner` with one button on every album, **About this album**, one setting, and nothing but Python's standard library:

```python
# extensions/liner/services/liner/liner.py
"""Writes a few sentences about an album."""
import json
import os
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = os.environ["EXTENSION_LINER_TOKEN"]
CORE = "http://backend:8000/api/v1/extension"

MANIFEST = {
    "protocol": 1,
    "name": "liner",
    "version": "1.0.0",
    "needs": ["llm", "library"],
    "title": {"en": "Liner notes", "de": "Begleittext"},
    "settings": [
        {
            "key": "tone",
            "type": "select",
            "default": "plain",
            "label": {"en": "Tone", "de": "Ton"},
            "options": [
                {"value": "plain", "label": {"en": "Plain", "de": "Schlicht"}},
                {"value": "playful", "label": {"en": "Playful", "de": "Verspielt"}},
            ],
        }
    ],
    "actions": [
        {
            "id": "about",
            "targets": ["album"],
            "label": {"en": "About this album", "de": "Über dieses Album"},
            "icon": "sparkles",
            "timeout_seconds": 120,
        }
    ],
}


def core(path, body=None, timeout=100):
    """One call to the core; its answer, or None when it has no body."""
    request = urllib.request.Request(
        CORE + path,
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-Extension-Token": TOKEN, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as answer:
        raw = answer.read()
    return json.loads(raw) if raw else None


def write(call):
    """The work itself: progress, the library, the model, the result."""
    job = f"/jobs/{call['job_id']}"
    try:
        core(job, {"progress": 20, "note": "Writing…"})
        album = core(f"/library/albums/{call['target']['id']}")
        titles = ", ".join(track["title"] or "?" for track in album["tracks"])
        answer = core(
            "/llm",
            {
                "system": "Write three sentences about the album, "
                f"in a {call['settings']['tone']} tone, "
                f"in the language with the code {call['locale']}. Invent nothing.",
                "user": f"{album['artist']} — {album['name']}: {titles}",
            },
        )
        core(job, {"result": {"message": answer["text"][:1000]}})
    except OSError as error:
        print("failed:", error, flush=True)
        core(job, {"error": {"message": "That did not work. Try again later."}})


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.reply(200, MANIFEST)

    def do_POST(self):
        call = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path != "/actions/about":
            self.reply(400, {"message": ""})
            return
        threading.Thread(target=write, args=(call,), daemon=True).start()
        self.reply(202)

    def reply(self, status, body=None):
        if self.headers.get("X-Extension-Token") != TOKEN:
            status, body = 401, None
        raw = b"" if body is None else json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


ThreadingHTTPServer(("0.0.0.0", 8200), Handler).serve_forever()
```

```dockerfile
# extensions/liner/services/liner/Dockerfile
FROM python:3.12-slim
COPY liner.py /liner.py
USER 1000:1000
CMD ["python", "-u", "/liner.py"]
```

```yaml
# extensions/liner/compose.yml — paths are relative to the project folder
services:
  backend:
    environment:
      - EXTENSION_LINER_URL=http://liner:8200
      - EXTENSION_LINER_TOKEN=${EXTENSION_LINER_TOKEN:-}
    networks:
      - liner-net

  liner:
    build: ./extensions/liner/services/liner
    environment:
      - EXTENSION_LINER_TOKEN=${EXTENSION_LINER_TOKEN:-}
    networks:
      - liner-net
    restart: unless-stopped

networks:
  liner-net:
    driver: bridge
```

```bash
# the root .env
COMPOSE_PATH_SEPARATOR=:
COMPOSE_FILE=docker-compose.yml:extensions/liner/compose.yml
ENABLED_EXTENSIONS=liner
EXTENSION_LINER_TOKEN=   # openssl rand -hex 32
```

`EXTENSION_<NAME>_URL` makes an enabled name a container; without its token it is not used. The network of its own means that only the backend reaches it. `docker compose up -d --build`, and the button is there: the core reads the manifest within half a minute and again every five.

### 7.2 The Manifest

| Field | Meaning |
|---|---|
| `protocol` | `1` |
| `name` | the enabled name |
| `title`, every `label` | texts by language code; `en` is required, a missing language shows English. Buttons and titles have at most 30 characters, labels of settings 60. Plain text, no markup |
| `needs` | the core's services it calls: `llm`, `library`, `lyrics`, `files`; others are refused |
| `settings` | at most 10 per-user settings: `boolean`, `select` (2–8 `options`), `number` (`min`, `max`, `step`), each with a `default`. The core draws, checks and stores them |
| `actions` | at most 10: `id`, `label`, `targets`, `icon` (a name from the list in the contract), `timeout_seconds` (without a report for this long a job has failed), `notify` (a bot message when a job started in the Mini App ends), `files` (the target's tracks come with their paths) |
| `events` | what it wants to hear about: `track.imported`, `lyrics.written` |

`targets` says where the button stands: `album` and `track` on the pages of the Mini App, `request` on the card of a finished request in the bot and on its page. An action without targets is one that only the module's own page calls.

### 7.3 Actions and Jobs

`POST /actions/<id>` brings `job_id`, `locale`, `settings` (this user's values), `target` (`kind`, `id`, `artist`, `title`, `album`, `year`, `tracks`…) and `params` from the module's page. Answer within fifteen seconds:

- `200 {"result": …}` — done already;
- `202` — accepted; the end comes later to `POST /jobs/<job_id>` of the core;
- `400` or `409` `{"message": "…"}` — refused, with a text for the user in the language of the call.

A report is `{"progress": 40, "note": "…"}`, `{"result": …}` or `{"error": {"message": "…"}}`. A result has a `message` for the user, `data` for the module's own page, and `open: {"path": …}`, a page of the module in the Mini App; each may be missing. `404` and `409` mean that nobody waits any more: stop. A job without a report for `timeout_seconds` fails. A restart of the backend does not end it: keep reporting. A result has at most 256 KB.

The container never learns who the user is: no Telegram id, no name.

### 7.4 What the Core Lends

All under `http://backend:8000/api/v1/extension`:

| Call | Answer |
|---|---|
| `POST /llm` `{system, user, temperature?, max_tokens?}` | `{text}`; `429` when the day's limit is reached, `503` without an LLM key |
| `GET /library/played?days=7&limit=50` | tracks played lately, the most played first |
| `GET /library/albums/<id>` | an album with its tracks |
| `POST /library/lookup` `{tracks: [{artist, title}]}` | for each the id of the album that has it, or `null` |
| `GET /jobs/<job_id>/previous?limit=5` | results of the same user's earlier jobs of this action, e.g. not to repeat them |
| `GET /lyrics?path=` (`lyrics`) | the original lyrics: `{language, lines: [{time_ms, text}]}`; 404 without lyrics |
| `PUT /lyrics/words` (`lyrics`) | the times of the words: `{path, duration_ms, lines: [{time_ms, words: [{start_ms, end_ms, text}]}]}`; 409 when the file or its lyrics changed meanwhile |
| `GET /files?path=` (`files`) | the audio file of a track |
| `PUT /files/instrumental?path=` (`files`) | a version without the voice: a FLAC file as the body, as long as the track |

The `path` of the last four is one of `target.tracks` (an action with `files`): relative to the music folder, so a container needs no folder of yours. [Karaoke](SETUP.md#15-karaoke) (`extensions/karaoke/`) is a module that uses them.

LLM calls use the owner's key and count towards `LLM_DAILY_CALL_LIMIT` and, per container, `EXTENSION_LLM_DAILY_LIMIT`.

### 7.5 Events

`POST /events` brings `id`, `type`, `created_at` and `data` (`request_id`, `artist`, `album`, `tracks`). Answer `2xx`; otherwise it is sent twice more and then dropped, so an event is a hint, never a record.

### 7.6 When It Fails

A container that is down, slow or answers nonsense never delays the rest: its buttons and settings disappear, `/health` shows `<name>_reachable: false`, its jobs end with a reason, and it returns by itself. The backend's log says once what was wrong with a manifest.

### 7.7 A Page of Its Own

A container cannot send pages into the Mini App. A module that needs one adds a `mini_app/` part (section 5) that calls the actions with `useExtensionJob`; `extensions/discovery/` (Radar) is such a module. That part is built into the Mini App's image.

## 8. Tests

Each service's test suite also collects `extensions/*/tests/<service>/`:

```bash
docker build --target test --build-context extensions=./extensions -t ownify-backend-test ./backend
docker run --rm -v "$PWD/backend/app:/app/app" -v "$PWD/backend/tests:/app/tests" \
  -v "$PWD/extensions:/app/extensions" -v "$PWD/contracts:/app/contracts:ro" \
  ownify-backend-test python -m pytest -q
```

The bot's suite runs the same way from `tg_bot/`, with the texts as well: `--build-context locales=./locales` for the build and `-v "$PWD/locales:/app/locales:ro"` for the run. A test imports the module's code by its package name (`from app.extensions.hello import …`) and may build an application with only the modules it needs (`load_extensions(enabled={"hello"})`). Run the core's suites with an empty folder mounted at `/app/extensions` as well: the core must pass without any module.

**Screens.** `tests/mini_app/screens.ts` exports `screens` (`{ name, path }`) and `answers(situation, core, make)`, the backend's answers for them. `npm run e2e` in `mini_app/` opens every screen in a browser at three widths, in both themes and several languages, and fails on cut-off text, overlapping or too small controls and console errors.
