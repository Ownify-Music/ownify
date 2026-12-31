# Как написать расширение Ownify

<p align="center">
  <a href="EXTENSIONS.md">English</a> · <strong>Русский</strong>
</p>

Ownify — небольшое ядро с точками расширения. Всё, что нужно не каждому, — новая страница, фоновая задача, сервис на другом языке — оформляется как **модуль**. Это одна папка в `extensions/`, в которой лежит по части для каждого расширяемого сервиса. Ядро не импортирует модули и не знает их имён, оно только читает то, что они зарегистрировали. Ниже показано, как устроен модуль, на примере `hello`.

## 1. Папка модуля

Весь модуль умещается в `extensions/<name>/`:

```
extensions/hello/
  backend/              часть для backend: Python-пакет, импортируется как app.extensions.hello
    __init__.py         register(registry) — точка входа
    settings.py         его настройки (необязательно)
    requirements.txt    его пакеты Python, ставятся при сборке образа (необязательно)
    migrations/         его ревизии Alembic (необязательно)
  tg_bot/               часть для бота: Python-пакет, импортируется как app.extensions.hello
    __init__.py         register(registry)
  mini_app/             часть для Mini App
    index.tsx           экспорт по умолчанию: OwnifyExtension
  locales/<язык>/       его тексты: common.ftl (бот и Mini App), bot.ftl, mini_app.ftl
  tests/backend/        тесты части backend (запускаются в наборе тестов backend)
  tests/tg_bot/         тесты части бота (запускаются в наборе тестов бота)
  tests/mini_app/       screens.ts: его экраны для проверки скриншотами (необязательно)
  contracts/            его фрагменты контракта бот ↔ backend (необязательно)
  services/             его собственные контейнеры (необязательно), например services/worker/
  compose.yml           эти контейнеры и всё, что он меняет в сервисах ядра
  compose.env.example   строки, которые он добавляет в корневой .env
  installer.py          как его предлагает мастер установки (необязательно)
  .env.example          его настройки (копируются в extensions/<name>/.env)
```

Обязательных частей нет: модуль может расширять только бота или только Mini App. Имя модуля совпадает с именем папки. Оно пишется строчными буквами и должно быть допустимым идентификатором Python.

**Как части попадают в сервисы.** Каждый сервис собирается из своей папки и дополнительного контекста сборки `extensions` (`additional_contexts` в `docker-compose.yml`, `--build-context extensions=./extensions` для `docker build`). Dockerfile бэкенда берёт оттуда только `backend/` (а в тестовый образ — ещё и `tests/backend/`), Dockerfile бота — только `tg_bot/` и тексты к нему. Чужие части в образ не попадают. Тексты ядра бот и Mini App получают из контекста сборки `locales` (`./locales`). В Mini App скрипт `prebuild` / `predev` копирует части `mini_app/` в `src/extensions/<name>/`, а тексты — в `src/locales/`. Git эти копии игнорирует, а Vite собирает их вместе с ядром.

**Как включить модуль.** Укажите его имя в корневом `.env`:

```bash
ENABLED_EXTENSIONS=hello,other
```

Бэкенд и бот подключают только перечисленные модули. Неизвестное имя они пропускают, один раз написав об этом в журнал. Mini App собирается сразу со всеми имеющимися модулями и узнаёт у бэкенда (`GET /api/v1/tma/extensions`), какие из них включены; остальные скрыты. После изменения списка перезапустите бэкенд и бота. Пересобирать образы нужно, только если папка модуля появилась или исчезла.

### 1.1 Тексты

Все тексты для пользователя хранятся в каталогах [Fluent](https://projectfluent.org), а не в коде. У модуля свои каталоги, отдельные от каталогов ядра (`locales/`):

- Английский (`locales/en/`) обязателен: с него делаются переводы, и он же показывается, если в модуле нет нужного языка или сообщения. Список языков — в `locales/languages.json`.
- Каждый id начинается с имени модуля (`hello-title`). Окончание id ограничивает длину текста: `-button` — 30 символов, `-command` — 64, `-alert` — 200.
- В `bot.ftl` разрешены `<b>`, `<i>` и `<code>`, подставляемые значения бот экранирует сам. В текстах Mini App разметки нет.
- Комментарий над сообщением подсказывает переводчику, где оно показывается и что означают его переменные.

```ftl
# extensions/hello/locales/en/mini_app.ftl
# in the navigation: one short word
hello-nav = Hello
hello-title = Greetings
# $name — first name in Telegram
hello-text = Hello, { $name }!
```

Каталоги ядра и всех модулей проверяет `python scripts/check_catalogs.py`. Ему нужен пакет `fluent.syntax`, версия закреплена в `tg_bot/requirements.txt`.

## 2. Правила

1. **Ядро не знает имён модулей.** Если модулю чего-то не хватает, в ядре появляется новая точка расширения с нейтральным названием, а не `if` ради одного модуля.
2. **У сервисов нет общего кода.** Бэкенд, бот и Mini App — отдельные программы, поэтому части одного модуля не импортируют друг друга. Они общаются так же, как сервисы ядра: бот вызывает внутренний API бэкенда, бэкенд отправляет боту уведомления, Mini App обращается к своему API на бэкенде.
3. **Ядро импортируется под обычными именами:** `from app.… import …` в Python, `../../api/client` в Mini App (относительно `src/extensions/<name>/`). В Mini App модулю доступны только `ui`, `api/`, `hooks/`, `i18n/` и `extensions/types`. Импортировать другие модули нельзя.
4. **Требования к коду те же, что в ядре.** Файлы небольшие и сгруппированы по смыслу. На код есть тесты, они лежат в `tests/backend/` и `tests/tg_bot/`. Миграции только добавляют и работают как на SQLite, так и на PostgreSQL: `sa.false()` вместо `text("0")`, `TELEGRAM_ID` из `app.db.models` для id Telegram, `insert_for` для upsert.
5. **Ошибки не замалчиваются.** Если модуль не удалось импортировать или зарегистрировать, запуск останавливается, и в тексте ошибки указано имя модуля. Приложение, в котором молча не хватает части функций, хуже.

## 3. Бэкенд

Бэкенд импортирует `extensions/<name>/backend/` как пакет `app.extensions.<name>` и до сборки приложения один раз вызывает его `register(registry)`. Реестр лишь запоминает всё, что ему передали, а ядро использует это при сборке.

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

Маршруты `/api/v1/tma/` доступны из Mini App через шлюз. Пользователь определяется по `initData` с подписью Telegram или по входу с устройства (`verify_tma_user`; для маршрута разницы нет). Остальные маршруты `/api/` не выходят за пределы сети Docker и предназначены для бота, который передаёт внутренний токен (`verify_internal_token`).

### 3.1 Точки расширения

| Метод | Что добавляет |
|---|---|
| `add_router(router, prefix="")` | маршруты API (`APIRouter` из FastAPI) |
| `add_settings(Model)` / `settings(Model)` | модель настроек, которая читается из окружения бэкенда (`backend/.env`, `.env` модуля); `settings()` возвращает её единственный экземпляр |
| `add_statuses(statuses, before="importing", waiting=())` | новые статусы запроса перед указанным статусом ядра. В `waiting` перечислите те, в которых запрос ждёт пользователя: очередь показывает такой запрос, даже если плейлист, в который он входит, ещё обрабатывается |
| `add_problem_codes({code: params})` | коды ошибок и имена их параметров. Вместо `HTTPException` бросайте `ProblemError(status, code, detail, params=…)` (`app.core.problems`) или завершайте запрос с этим кодом. Бот и Mini App покажут текст `<module>-problem-<code>` из `common.ftl`; `detail` — английский текст для журнала и клиентов API |
| `add_retry_handler(source_types, handler)` | кнопку **Повторить** для неудавшихся запросов модуля, которые не принесли файлов. `await handler(state, request, card)` создаёт новый запрос с теми же входными данными, показывает его на карточке `card` и возвращает его id. Если задан `card.telegram_user_id`, новый запрос принадлежит этому человеку (он открыл релиз по ссылке, а файлов уже нет), иначе — владельцу `request` |
| `add_task(name, factory, supervisor=True)` | фоновую задачу, которая стартует вместе с приложением: `await factory(state)`; имя вида `hello:job` |
| `add_startup(hook)` / `add_shutdown(hook)` | `await hook(state)` после создания сервисов ядра / при остановке приложения |
| `add_recovery(handler)` | продолжение прерванной работы модуля после перезапуска; вызывается после восстановления самого ядра |
| `add_migrations(path, branch)` | папку миграций Alembic с отдельной веткой (§3.3) |
| `add_before_migrations(hook)` | `await hook(engine, database_path)` перед миграциями, для разового переноса данных |
| `set_track_lister(lister)` | дополнение списка треков перед обработкой текстов (может задать только один модуль) |
| `add_lyrics_source(source)` | источник текстов, который опрашивается раньше провайдеров ядра; `labels` (`{провайдер: название}`) задаёт названия для `/coverage` |
| `add_request_view(builder, schemas, load=None)` | дополнительные поля в ответах о запросах (§3.4). Если для полей нужно обращение к базе, `async load(session, requests)` возвращает `{id запроса: поля}` и вызывается один раз на ответ |
| `add_client_operations([(method, path), …])` | маршруты API Mini App, на которые могут рассчитывать другие программы (§3.5) |
| `add_bot_operations([(method, path), …])` | операции внутреннего API, которые вызывает бот; из них складывается фрагмент контракта модуля (§3.5) |
| `add_notifications(schema_path)` | фрагмент контракта уведомлений (§3.5) |
| `add_notification_fields(type, fields)` | поля модуля в уведомлении ядра; их возвращает `fields(request)` |
| `add_user_settings(Model, defaults)` | личные настройки: необязательные поля `Model` с проверкой значений, `defaults()` возвращает настройки сервера по умолчанию. Ядро хранит их и показывает вместе со своими в `/settings` и Mini App |
| `add_server_settings(Model, target, changed=None)` | настройки, которые администратор меняет для всех: необязательные поля `Model` с проверкой значений. `target()` возвращает объект настроек с полями тех же имён. Обращайтесь к нему при каждом использовании, тогда изменения действуют сразу. Если вы храните копию, обновите её в `await changed(state)` |
| `add_notification_preference(setting, types, samples=False)` | типы уведомлений, которые пользователь может отключить настройкой (из `add_user_settings` либо `notify_lyrics` / `notify_scans` ядра). `samples` помечает поток сообщений, например ход работы. Ответ, которого человек ждёт, отправляйте с `notify(…, asked=True)` |
| `add_question_notifications(types)` | типы уведомлений с вопросом; они приходят и в тихие часы |
| `add_health(name, check)` | компонент `/health`: `await check(state)` сообщает, доступен ли он (поле `<name>_reachable`) |
| `add_checks(checks)` | строки проверки настроек (`/doctor`). `checks(state)` возвращает список `Check(name, ask, label=None, watched=False)` из `app.checks.board`, `await ask()` — `OK`, `OFF`, `warning(code)` или `failed(code)`. Без `label` название берётся из текста `<module>-check-<name>` в `common.ftl`. Проверки с `watched` выполняются каждые несколько минут, о втором сбое подряд узнают администраторы |
| `add_backup_exclusions(names)` | папки верхнего уровня в `data/`, которые не нужно включать в ежедневный бэкап (кэши, рабочие папки) |
| `add_deletion_hook(hook)` | действие перед удалением файлов из библиотеки: `await hook(state, deletion)` с `deletion.request_ids` и `deletion.paths`. Ошибка в нём попадёт в журнал, но удаление не остановит |
| `add_storage_area(name, folders, keep_seconds=None)` | строку в «Настройки» → «Хранилище»: `folders(state)` возвращает пути, `await keep_seconds(state)` — возраст, с которого файлы можно удалять при очистке (`None` — сейчас нельзя). Без `keep_seconds` из этих папок ничего не удаляется |

`state` — состояние приложения (`app.state`). В нём доступны все сервисы ядра: фабрика сессий базы (`state.session_factory`), HTTP-клиент (`state.http_client`), менеджер задач (`state.task_manager`), отправка уведомлений боту (`state.tg_notifier`), обработка запросов (`state.request_pipeline`), сервисы текстов и звука. Настройки ядра возвращает `app.config.get_settings()`. В `add_startup` модуль может добавить в `state` и собственные сервисы, чтобы ими пользовались его маршруты и задачи.

**Запись в аудиофайлы.** Используйте `with writable(path) as target:` (`app.pipeline.file_tags_writer`) и пишите в `target`, а не в `path`. Если на файл есть другие жёсткие ссылки, изменения попадут в копию, которая займёт его место, а данные по остальным ссылкам не изменятся.

**Журнал событий.** `record(event, **fields)` (`app.core.journal`) записывает событие, `add_reader(reader)` передаёт вашей функции все события сервера. Так работает `extensions/metrics/`.

### 3.2 Настройки

```python
# extensions/hello/backend/settings.py
from pydantic import Field

from app.config import Settings


class HelloSettings(Settings):
    """The core settings plus the module's, read from backend/.env."""

    hello_greeting: str = Field(default="Hello", alias="HELLO_GREETING")
```

Зарегистрируйте модель через `registry.add_settings(HelloSettings)` и получайте её через `registry.settings(HelloSettings)`. На процесс создаётся один экземпляр, ошибочное значение останавливает запуск. Все переменные должны быть перечислены в `extensions/hello/.env.example`, это проверяет `scripts/check_docs.py`.

**Где хранятся значения.** Владелец сервера копирует шаблон в `extensions/hello/.env`, а compose-файл модуля передаёт его бэкенду вместе с `backend/.env`. Файл необязательный: те же строки можно дописать и в `backend/.env`.

```yaml
services:
  backend:
    env_file:
      - path: extensions/hello/.env
        required: false
```

**Начинайте имена всех переменных с имени модуля:** `HELLO_GREETING`, а не `GREETING` или `SERVICE_URL`. Окружение бэкенда общее для ядра и всех модулей, и без префикса имена могут совпасть. Переменные самого compose (образы, общие с контейнерами модуля секреты) добавляются в корневой `.env` через `compose.env.example`.

### 3.3 База данных

База (файл SQLite или PostgreSQL) обновляется через Alembic при запуске. Миграции ядра образуют ветку `core`, а модуль заводит в своей папке собственную:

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

Называйте миграции `<module>_0001`, `<module>_0002` и так далее. У первой нет `down_revision`, зато есть `branch_labels` и `depends_on` со ссылкой на миграцию ядра. Модели наследуются от `Base` ядра (`from app.db.base import Base`) и могут ссылаться на `Request` и `Track`. Не добавляйте столбцы в таблицы ядра: данные модуля хранятся в его собственных таблицах и связываются по id ядра. Когда модуль выключен, его таблицы сохраняются, а новые миграции применятся после включения.

### 3.4 Поля запроса

Если модуль знает о запросе больше, чем ядро, он может добавить поля в ответы API (`RequestDetailResponse`, `RequestListItem`, `TmaRequestDetailResponse`, `TmaQueueItem`, `TmaHistoryItem`):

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

Новые поля появятся в документации API и во фрагменте контракта модуля.

### 3.5 Контракты с ботом

Бот и бэкенд проверяются по общему контракту в `contracts/`. Он описывает внутренний API, который вызывает бот, и содержит по JSON Schema на каждый тип уведомления. Фрагменты модуля лежат в `extensions/<name>/contracts/`:

- `internal-api.json` создаётся автоматически. `add_bot_operations` перечисляет маршруты, которые вызывает бот, а `python -m app.contracts` (в образе бэкенда, с подключёнными `contracts/` и `extensions/`) записывает файл ядра и фрагменты всех модулей.
- `problems.json` создаёт та же команда по данным `add_problem_codes`. `scripts/check_catalogs.py` требует текст для каждого кода из этого файла.
- `notifications.json` пишется вручную. В нём описаны уведомления модуля и его поля в уведомлениях ядра, подключается он через `add_notifications(path)`.
- `client-api.json` создаётся по данным `add_client_operations([("get", "/api/v1/tma/…"), …])`. Это маршруты модуля, на которые могут рассчитывать другие программы. В пределах одной мажорной версии Ownify файл только растёт, с последним выпуском его сравнивает `python scripts/check_client_api.py`.

Сторонние программы опираются на `contracts/client-api.json`; события из `GET /api/v1/tma/events` перечислены там же, в `x-events`. Клиент должен спокойно относиться к незнакомым событиям, полям и значениям. Сервер для проверки запускает `python -m e2e --serve`.

Тесты обоих сервисов объединяют контракт ядра с фрагментами установленных модулей и сверяют с ним каждый вызов и каждое уведомление.

## 4. Telegram-бот

Бот импортирует `extensions/<name>/tg_bot/` как `app.extensions.<name>` и вызывает `register(registry)`:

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

`t(id, **values)` возвращает HTML на языке пользователя, которому отвечает бот. Для подписей кнопок и всплывающих уведомлений используйте `plain(…)`: он возвращает обычный текст. Целые числа склоняются по правилам языка и разбиваются на разряды, поэтому год или id передавайте строкой.

| Метод | Что добавляет |
|---|---|
| `add_router(router)` | роутер aiogram. Он срабатывает раньше последнего обработчика ядра, который отвечает на нераспознанные сообщения |
| `add_status_texts({status: id})` | подписи статусов, добавленных модулем; эмодзи перед подписью берётся из сообщения `<id>-emoji` |
| `add_card_lines(builder)` | строки в `/status` и на итоговой карточке: `builder(request)` возвращает строки HTML |
| `add_notification_handler(type, NotificationKind(...))` | обработку нового типа уведомлений: текст, кнопки, ход работы, признак завершения, вопрос и так далее. `shareable=True` помечает итог по альбому или треку и добавляет к нему кнопку `[ Поделиться ]` |
| `add_help_lines(start=[id, …], help=[id, …])` | строки в ответах на `/start` и `/help` |
| `add_commands({command: id})` | пункты меню команд на всех языках, которые есть в каталогах |
| `add_settings_section(section)` | раздел `/settings` с личными настройками модуля (`SettingsSection` из `app.core.settings_kit`; его `button` — id сообщения) |
| `add_message_switch(MessageSwitch(key, setting, label))` | переключатель вида сообщений в `/settings` → «Сообщения» |
| `add_server_section(ServerSection(...))` | экран в настройках сервера; его кнопки создаёт `server_button(text, key, value)` |
| `add_artist_buttons(builder)` | ряды кнопок на карточке исполнителя, над похожими исполнителями. `await builder(profile, telegram_user_id, backend_client)` получает данные об исполнителе от бэкенда (`name`, `mbid`, `library_id`, `genres`…) и id того, кто открыл карточку, а возвращает ряды `InlineKeyboardButton`. Вызывается заново каждый раз, когда карточка дополняется |

Для обращений к бэкенду унаследуйте класс от `BackendClient` (`app.core.backend_client`) и вызывайте его `call(method, path, json=…, params=…)`, а id подставляйте в путь через `path_segment()`. Внутренний токен и обработка ошибок уже встроены. Если бэкенд отказал, ответ пользователю сформирует `render_backend_error(error)` (`app.core.messages`) по коду ошибки. Все вызываемые маршруты должны быть перечислены на стороне бэкенда в `add_bot_operations`.

## 5. Mini App

Часть для Mini App — это файл `extensions/<name>/mini_app/index.tsx` (или `index.ts`) с экспортом по умолчанию:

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

| Поле | Что добавляет |
|---|---|
| `routes` | страницы (маршруты react-router), доступные, пока модуль включён |
| `nav` | пункты навигации после «Очереди»: `{ to, label, icon }`, где `label` — id сообщения, `icon` — компонент из `lucide-react` |
| `homeTiles` | блоки главной страницы: `{ key, span, component }`. `span` задаёт ширину в колонках для широкого окна: `w2`, `w3`, `w4` или `w6`. Компонент может ничего не выводить |
| `statuses` | описание статусов, добавленных модулем: `{ status: { label, tone, step?, waitsForUser? } }`. Это id сообщения, значение цвета (`ok`, `warn`, `bad`, `info`, `idle`), этап и признак того, что запрос ждёт пользователя |
| `steps` | статусы, которые показываются как этапы запроса, по порядку, между `queued` и `importing` |
| `slots` | компоненты внутри страниц ядра (см. ниже) |
| `storageAreas` | `{ <name>: { label, hint? } }`: id сообщений для областей хранилища, добавленных модулем на бэкенде |

| Слот | Где | Пропсы |
|---|---|---|
| `request.detail` | страница запроса, под заголовком | `{ request }` |
| `request.parts` | страница запроса `playlist` без собственных треков, на их месте | `{ request }` |
| `queue.item` | строка очереди, рядом с её возрастом | `{ item }` |
| `search.results` | страница поиска, после результатов из библиотеки | `{ query }` |
| `library.empty` | кнопки в пустой библиотеке, рядом с **Сканировать** | — |
| `suggestion.actions` | предложенный трек, которого нет в библиотеке: рядом с отрывком и в списке похожих на странице трека (там `link` равен `null`) | `{ track: { artist, title, link } }` |
| `album.actions` | страница альбома, меню дополнительных действий (`SheetAction` из `ui`) | `{ album, close }` |
| `album.badges` | страница альбома, метки рядом с форматом | `{ album }` |
| `deletion.note` | подтверждение удаления, фраза о дополнительных последствиях | `{ preview }` |
| `artist.actions` | страница исполнителя, кнопки рядом с именем | `{ artist: { id, name } }` |
| `artist.detail` | страница исполнителя, разделы после альбомов из библиотеки | `{ artist: { id, name } }` |
| `settings.sections` | страница настроек, группы после групп ядра | — |
| `settings.notifications` | страница настроек, строки в группе «Уведомления» | — |
| `settings.server` | настройки сервера, группы после групп ядра; хуки `useServerSettings` и `useSaveServerSettings` | — |
| `settings.about` | страница настроек, строки в группе «О приложении» | — |

К бэкенду модуль обращается через клиент ядра (`tmaGet`, `tmaPost`, `tmaPatch` из `../../api/client`) и, как страницы ядра, использует TanStack Query. Границы импортов проверяет `python scripts/check_feature_imports.py`.

Приложение работает и в Telegram, и в обычном браузере, поэтому модуль не обращается к Telegram напрямую: разницу учитывают `openExternal` и страницы ядра. Если страница регулярно повторяет запрос, передайте интервал через `usePollInterval(ms)` (`../../hooks/useLive`): пока сервер сам сообщает об изменениях, запросы идут редко.

Для модулей-контейнеров есть два хука. `useExtensionJob(extension, action, { target?, jobId?, latest? })` запускает действие и следит за задачей: возвращает `{ job, isRunning, error, start(params) }`, а данные модуля лежат в `job.data`. `useLibraryLookup(tracks)` показывает, какие треки уже есть в библиотеке: id альбома, `null` или, пока ответ не пришёл, `undefined`.

**Внешний вид.** Интерфейс собирается из компонентов `../../ui`: кнопок, карточек, списков, выдвижных панелей, меню выбора, меток. Там же `useT`, `useFormat`, `useErrorText`, `useToast` и `openExternal(url)`, который открывает страницу в браузере, а не в окне приложения. Все компоненты можно посмотреть на `/dev/components` в сборке для разработки. Цвета, размеры и скругления берите из токенов `src/styles.css` через классы Tailwind (`bg-surface`, `text-muted`, `rounded-card`). Токены уже учитывают обе темы, поэтому цвет, заданный в компоненте напрямую, или `dark:` считается ошибкой. Приложение поддерживает и письмо справа налево: вместо левых и правых отступов используйте `ms-` / `me-` / `start-` / `end-`, а имена оборачивайте в `<bdi>`. Классы и цвета проверяет `python scripts/check_logical_css.py`.

## 6. Собственные контейнеры модуля

Если контейнеру нужны только кнопки, настройки и страница, писать части для бэкенда и бота не придётся: см. [раздел 7](#7-модуль-контейнер). Здесь речь о контейнере, к которому обращается бэкенд-часть самого модуля.

Модуль может включать собственные сервисы на любом языке. Бэкенд-часть общается с ними по HTTP. Каждый сервис лежит в `extensions/<name>/services/<service>/` со своим Dockerfile, а подключает его `compose.yml` модуля:

```yaml
# extensions/hello/compose.yml — пути указаны относительно папки проекта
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

Чтобы включить этот файл, владелец сервера добавляет в корневой `.env` строки из `extensions/hello/compose.env.example`:

```bash
COMPOSE_PATH_SEPARATOR=:
COMPOSE_FILE=docker-compose.yml:extensions/hello/compose.yml
ENABLED_EXTENSIONS=hello
HELLO_WORKER_TOKEN=
```

Секреты контейнера храните в его собственном `.env` (шаблон `.env.example` лежит рядом с Dockerfile). Подключайте контейнер только к нужным сетям и защищайте его API общим токеном. Если часть модуля работает внутри бэкенда или бота, их образы нужно собрать из клона с этим модулем (`docker compose build`): в готовых образах есть только модули из этого репозитория.

### 6.1 В мастере установки

Чтобы модуль появился в `./ownify init` и `./ownify modules`, добавьте в его папку `installer.py`:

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

При включении мастер добавит имя модуля в `ENABLED_EXTENSIONS`, а `extensions/hello/compose.yml` — в `COMPOSE_FILE` (если такого файла нет, укажите `compose=False`), и сгенерирует незаполненные `secrets`. В `ask(setup)` можно задать свои вопросы, `after_start(setup)` выполняется после запуска контейнеров. `builds=True` означает, что в готовых образах модуля нет и их нужно собрать. Файл выполняется прямо на хосте под Python 3.10, поэтому импортировать в нём можно только `installer` и стандартную библиотеку.

## 7. Модуль-контейнер

Модулем может быть контейнер на любом языке, без единой строки на Python или TypeScript. Он описывает себя в ответе на `GET /manifest`: название, настройки, кнопки и места, где их показывать. Остальное делает ядро. Оно выводит настройки и кнопки в боте и Mini App на языке пользователя, вызывает контейнер по нажатию, хранит состояние задач и даёт доступ к языковой модели и библиотеке.

Контракт со всеми полями и ограничениями описан в `contracts/remote-extension.json` (JSON Schema). Обе стороны передают заголовок `X-Extension-Token`, данные идут в JSON, незнакомые поля игнорируются.

### 7.1 Полный пример

Модуль `liner` добавляет к каждому альбому кнопку **About this album** и одну настройку. Ему достаточно стандартной библиотеки Python:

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
# extensions/liner/compose.yml — пути указаны относительно папки проекта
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
# корневой .env
COMPOSE_PATH_SEPARATOR=:
COMPOSE_FILE=docker-compose.yml:extensions/liner/compose.yml
ENABLED_EXTENSIONS=liner
EXTENSION_LINER_TOKEN=   # openssl rand -hex 32
```

Переменная `EXTENSION_<NAME>_URL` указывает ядру, что включённый модуль — это контейнер. Без токена он использоваться не будет. Благодаря отдельной сети обратиться к контейнеру может только бэкенд. Выполните `docker compose up -d --build`, и кнопка появится: ядро прочитает манифест в течение полуминуты, а затем будет перечитывать его каждые пять минут.

### 7.2 Манифест

| Поле | Значение |
|---|---|
| `protocol` | `1` |
| `name` | имя, под которым модуль включён |
| `title` и все `label` | тексты по кодам языков. `en` обязателен и показывается, если нужного языка нет. Для кнопок и названий — до 30 символов, для подписей настроек — до 60. Обычный текст без разметки |
| `needs` | сервисы ядра, которые нужны контейнеру: `llm`, `library`, `lyrics`, `files`. К остальным доступа не будет |
| `settings` | до 10 личных настроек: `boolean`, `select` (от 2 до 8 вариантов в `options`), `number` (`min`, `max`, `step`). У каждой должен быть `default`. Показывает, проверяет и хранит их ядро |
| `actions` | до 10 действий: `id`, `label`, `targets`, `icon` (из списка в контракте), `timeout_seconds` (если отчётов нет дольше этого времени, задача считается неудавшейся), `notify` (сообщить в боте о завершении задачи, начатой в Mini App), `files` (передавать пути к файлам треков) |
| `events` | события, на которые подписан контейнер: `track.imported`, `lyrics.written` |

`targets` определяет, где появится кнопка: `album` и `track` — на страницах Mini App, `request` — на карточке завершённого запроса в боте и на его странице. Действие без `targets` может вызвать только собственная страница модуля.

### 7.3 Действия и задачи

В `POST /actions/<id>` приходят `job_id`, `locale`, `settings` (значения этого пользователя), `target` (`kind`, `id`, `artist`, `title`, `album`, `year`, `tracks`…) и `params` со страницы модуля. На ответ есть пятнадцать секунд:

- `200 {"result": …}` — всё уже готово;
- `202` — задача принята, результат контейнер позже отправит ядру на `POST /jobs/<job_id>`;
- `400` или `409` `{"message": "…"}` — отказ с текстом для пользователя на языке из запроса.

Отчёт о задаче выглядит так: `{"progress": 40, "note": "…"}`, `{"result": …}` или `{"error": {"message": "…"}}`. Результат может содержать `message` для пользователя, `data` для страницы модуля и `open: {"path": …}` со страницей модуля в Mini App; все поля необязательны. Размер результата — до 256 КБ. Ответ ядра `404` или `409` означает, что результат больше не нужен и работу пора остановить. Если отчётов нет дольше `timeout_seconds`, задача считается неудавшейся. Перезапуск бэкенда её не прерывает, просто продолжайте отправлять отчёты.

О пользователе контейнер не узнаёт ничего: ни id в Telegram, ни имени.

### 7.4 Что предоставляет ядро

Все вызовы идут на `http://backend:8000/api/v1/extension`:

| Вызов | Ответ |
|---|---|
| `POST /llm` `{system, user, temperature?, max_tokens?}` | `{text}`; `429` — исчерпан дневной лимит, `503` — нет ключа LLM |
| `GET /library/played?days=7&limit=50` | треки, которые слушали в последнее время, начиная с самых частых |
| `GET /library/albums/<id>` | альбом с треками |
| `POST /library/lookup` `{tracks: [{artist, title}]}` | для каждого трека id альбома, в котором он есть, или `null` |
| `GET /jobs/<job_id>/previous?limit=5` | результаты прошлых задач того же действия у того же пользователя, например чтобы не повторяться |
| `GET /lyrics?path=` (`lyrics`) | текст в оригинале: `{language, lines: [{time_ms, text}]}`; `404` — текста нет |
| `PUT /lyrics/words` (`lyrics`) | сохраняет пословные таймкоды: `{path, duration_ms, lines: [{time_ms, words: [{start_ms, end_ms, text}]}]}`; `409` — файл или текст за это время изменился |
| `GET /files?path=` (`files`) | аудиофайл трека |
| `PUT /files/instrumental?path=` (`files`) | сохраняет минусовку: FLAC в теле запроса, той же длительности, что и трек |

В последних четырёх вызовах `path` берётся из `target.tracks` (для этого у действия должно быть `files`). Он указан относительно папки с музыкой, поэтому монтировать её в контейнер не нужно. На этих вызовах построен модуль [Караоке](SETUP.ru.md#15-караоке) (`extensions/karaoke/`).

Запросы к LLM выполняются с ключом владельца сервера и учитываются в `LLM_DAILY_CALL_LIMIT`, а для отдельного контейнера — в `EXTENSION_LLM_DAILY_LIMIT`.

### 7.5 События

В `POST /events` приходят `id`, `type`, `created_at` и `data` (`request_id`, `artist`, `album`, `tracks`). Ответьте любым кодом `2xx`. Иначе ядро повторит отправку ещё дважды и отбросит событие, поэтому считайте события подсказкой и не полагайтесь на то, что получите их все.

### 7.6 Если контейнер не работает

Остановленный, медленный или неправильно отвечающий контейнер не мешает остальной системе. Его кнопки и настройки исчезают, `/health` показывает `<name>_reachable: false`, задачи завершаются с указанием причины. Когда контейнер снова заработает, всё вернётся само. Ошибка в манифесте один раз записывается в журнал бэкенда.

### 7.7 Собственная страница

Передать страницу в Mini App контейнер не может. Если она нужна, добавьте в модуль часть `mini_app/` (раздел 5) и вызывайте из неё действия через `useExtensionJob`. Так устроен Radar (`extensions/discovery/`). Эта часть собирается внутри образа Mini App.

## 8. Тесты

Вместе с тестами каждого сервиса запускаются и тесты из `extensions/*/tests/<service>/`:

```bash
docker build --target test --build-context extensions=./extensions -t ownify-backend-test ./backend
docker run --rm -v "$PWD/backend/app:/app/app" -v "$PWD/backend/tests:/app/tests" \
  -v "$PWD/extensions:/app/extensions" -v "$PWD/contracts:/app/contracts:ro" \
  ownify-backend-test python -m pytest -q
```

Тесты бота запускаются так же, но из `tg_bot/` и с текстами: добавьте `--build-context locales=./locales` при сборке и `-v "$PWD/locales:/app/locales:ro"` при запуске. Код модуля в тестах импортируется по имени пакета (`from app.extensions.hello import …`). Приложение можно собрать только с нужными модулями: `load_extensions(enabled={"hello"})`. Запускайте тесты ядра и с пустой папкой, подключённой в `/app/extensions`: ядро обязано работать без модулей.

**Экраны.** `tests/mini_app/screens.ts` экспортирует `screens` (`{ name, path }`) и `answers(situation, core, make)` — ответы бэкенда для этих экранов. `npm run e2e` в `mini_app/` открывает каждый экран в браузере при трёх значениях ширины, в обеих темах и на нескольких языках. Проверка не пройдёт, если текст обрезан, элементы перекрываются или слишком малы либо в консоли есть ошибки.
