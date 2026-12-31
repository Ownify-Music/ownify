"""The contracts of the backend's API as generated files.

``python -m app.contracts`` writes ``contracts/internal-api.json``: the
OpenAPI document of exactly the core's internal routes the bot calls
(:data:`BOT_OPERATIONS`), with only the component schemas they reference,
keys sorted so a diff shows real changes. Every extension that declares bot
operations (``add_bot_operations``) gets its fragment
``extensions/<name>/contracts/internal-api.json``: its operations and the
schemas they reference that the core document lacks or declares otherwise.
The checks of both services merge the core file with every fragment found.
``client-api.json`` is the same for programs outside: the routes below
``/api/v1/tma`` they may use (:data:`CLIENT_OPERATIONS`,
``add_client_operations``) and, as ``x-events``, what ``GET /tma/events``
tells. ``scripts/check_client_api.py`` compares it with the last release.
``problems.json`` lists the problem codes with their params, the core's and
each extension's in its own file; ``scripts/check_catalogs.py`` compares the
texts with it. ``remote-extension.json`` is the protocol between the core and
a module's container (:mod:`app.remote.protocol`).
The backend's test suite regenerates the documents and fails when they
differ from the committed files; the bot's suite checks its fakes against
them. ``notifications.json`` (the ``/internal/notify`` payloads) and its
fragments are written by hand next to them.

The service images do not contain ``contracts/``; the test runs mount it at
``/app/contracts`` and the module folders at ``/app/extensions``.
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from app.api.v1.request_detail import declare_view_fields
from app.api.v1.router import router as v1_router
from app.core.event_stream import EVENTS
from app.core.problems import core_problem_codes
from app.extensions import ExtensionRegistry, load_extensions
from app.extensions.folders import extensions_root, module_names
from app.extensions.registry import ContractOperation
from app.remote.protocol import contract_document

CONTRACTS_DIR = Path(__file__).resolve().parents[1] / "contracts"
INTERNAL_API_FILE = "internal-api.json"
CLIENT_API_FILE = "client-api.json"
PROBLEMS_FILE = "problems.json"
REMOTE_FILE = "remote-extension.json"

# Every core (method, path) the bot's BackendClient calls.
BOT_OPERATIONS: tuple[tuple[str, str], ...] = (
    ("get", "/api/v1/requests"),
    ("get", "/api/v1/queue"),
    ("get", "/api/v1/requests/{request_id}"),
    ("put", "/api/v1/requests/{request_id}/telegram-message"),
    ("post", "/api/v1/requests/{request_id}/retranslate"),
    ("post", "/api/v1/requests/{request_id}/retry"),
    ("post", "/api/v1/requests/{request_id}/tracks/{track_number}/retry-lyrics"),
    ("get", "/api/v1/requests/{request_id}/tracks/{track_number}/lyrics"),
    ("get", "/api/v1/requests/{request_id}/deletion"),
    ("delete", "/api/v1/requests/{request_id}/files"),
    ("post", "/api/v1/requests/{request_id}/silence"),
    ("delete", "/api/v1/requests/{request_id}/silence"),
    ("get", "/api/v1/settings"),
    ("get", "/api/v1/usage"),
    ("post", "/api/v1/checks"),
    ("get", "/api/v1/reports/lyrics-coverage"),
    ("patch", "/api/v1/settings"),
    ("put", "/api/v1/users/{telegram_user_id}/locale"),
    ("get", "/api/v1/access"),
    ("get", "/api/v1/server-settings"),
    ("patch", "/api/v1/server-settings"),
    ("put", "/api/v1/bot"),
    ("get", "/api/v1/shared/{payload}"),
    ("post", "/api/v1/shared/{payload}/request"),
    ("post", "/api/v1/invitations"),
    ("delete", "/api/v1/invitations/{invitation_id}"),
    ("post", "/api/v1/invitations/accept"),
    ("post", "/api/v1/devices/codes"),
    ("get", "/api/v1/devices"),
    ("delete", "/api/v1/devices/{device_id}"),
    ("post", "/api/v1/library/scan"),
    ("get", "/api/v1/artists"),
    ("get", "/api/v1/stats"),
    ("delete", "/api/v1/caches/{name}"),
    ("get", "/api/v1/remote-extensions"),
    ("patch", "/api/v1/remote-extensions/{name}/settings"),
    ("post", "/api/v1/remote-extensions/{name}/actions/{action}"),
)

# Every core (method, path) a program outside may rely on.
CLIENT_OPERATIONS: tuple[tuple[str, str], ...] = (
    ("post", "/api/v1/tma/sign-in"),
    ("post", "/api/v1/tma/sign-out"),
    ("get", "/api/v1/tma/me"),
    ("get", "/api/v1/tma/extensions"),
    ("get", "/api/v1/tma/devices"),
    ("delete", "/api/v1/tma/devices/{device_id}"),
    ("get", "/api/v1/tma/events"),
    ("get", "/api/v1/tma/search-library"),
    ("get", "/api/v1/tma/albums/{album_id}"),
    ("get", "/api/v1/tma/cover-art"),
    ("get", "/api/v1/tma/queue"),
    ("get", "/api/v1/tma/history"),
    ("get", "/api/v1/tma/requests/{request_id}"),
    ("post", "/api/v1/tma/requests/{request_id}/retry"),
    ("post", "/api/v1/tma/requests/{request_id}/retranslate"),
    ("post", "/api/v1/tma/library/scan"),
    ("get", "/api/v1/tma/library/scan"),
    ("get", "/api/v1/tma/stats"),
)

_REF = re.compile(r'"\$ref": "#/components/schemas/([^"]+)"')


@dataclass(frozen=True)
class _Contract:
    """One file: whose routes it holds."""

    file: str
    title: str
    # the core's own
    operations: tuple[tuple[str, str], ...]
    # the list of the registry with the extensions'
    contributed: str
    extra: Mapping[str, Any]

    def of(self, registry: ExtensionRegistry) -> list[ContractOperation]:
        return getattr(registry, self.contributed)


BOT = _Contract(
    INTERNAL_API_FILE,
    "Ownify internal API (bot contract)",
    BOT_OPERATIONS,
    "bot_operations",
    {},
)
CLIENTS = _Contract(
    CLIENT_API_FILE,
    "Ownify API for clients",
    CLIENT_OPERATIONS,
    "client_operations",
    {"x-events": EVENTS},
)


def _openapi(
    registry: ExtensionRegistry, title: str, owner: str | None = None
) -> dict[str, Any]:
    """The API document with the extensions' routes and request view fields.

    With ``owner`` only that extension's request views declare their fields.
    """
    app = FastAPI(title=title, version="1")
    app.include_router(v1_router)
    for item in registry.routers:
        app.include_router(item.router, prefix=item.prefix)
    views = [
        view
        for view in (
            *registry.request_views,
            *(item.schema_view() for item in registry.user_settings),
        )
        if owner in (None, view.owner)
    ]
    return declare_view_fields(app.openapi(), views)


def _referenced(document: Any, schemas: dict[str, Any]) -> set[str]:
    """Names of the component schemas ``document`` references, transitively."""
    seen: set[str] = set()
    pending = set(_REF.findall(json.dumps(document)))
    while pending:
        name = pending.pop()
        if name in seen or name not in schemas:
            continue
        seen.add(name)
        pending |= set(_REF.findall(json.dumps(schemas[name])))
    return seen


def _document(
    full: dict[str, Any], operations: Iterable[tuple[str, str]]
) -> dict[str, Any]:
    """The operations of ``full`` with the component schemas they reference."""
    paths: dict[str, Any] = {}
    for method, path in operations:
        operation = full["paths"].get(path, {}).get(method)
        if operation is None:
            raise LookupError(f"{method.upper()} {path} of a contract is gone")
        paths.setdefault(path, {})[method] = operation
    schemas = full.get("components", {}).get("schemas", {})
    used = _referenced(paths, schemas)
    return {
        "openapi": full["openapi"],
        "info": full["info"],
        "paths": paths,
        "components": {"schemas": {name: schemas[name] for name in sorted(used)}},
    }


def core_document(contract: _Contract) -> dict[str, Any]:
    """The OpenAPI document of the core's operations, without extensions."""
    full = _openapi(ExtensionRegistry(), contract.title)
    return {**_document(full, contract.operations), **contract.extra}


def fragment_documents(
    registry: ExtensionRegistry | None = None, contract: _Contract = BOT
) -> dict[str, dict[str, Any]]:
    """Extension name → its fragment of a contract.

    A fragment holds the extension's operations and every schema of the
    contract it adds or changes: the ones its operations reference and the
    core responses its request views add fields to.
    """
    if registry is None:
        # every installed module writes its fragment, enabled or not
        registry = load_extensions(enabled=module_names(extensions_root(), "backend"))
    core = core_document(contract)["components"]["schemas"]
    operations_of = contract.of(registry)
    owners = [op.owner for op in operations_of]
    owners += [view.owner for view in registry.request_views]
    owners += [item.owner for item in registry.user_settings]
    fragments: dict[str, dict[str, Any]] = {}
    for owner in dict.fromkeys(owners):
        full = _openapi(registry, contract.title, owner)
        operations = [(op.method, op.path) for op in operations_of if op.owner == owner]
        document = _document(full, operations)
        schemas = full.get("components", {}).get("schemas", {})
        changed = {name for name in core if schemas.get(name) != core[name]}
        used = set(document["components"]["schemas"]) | changed
        used |= _referenced({name: schemas[name] for name in changed}, schemas)
        document["components"]["schemas"] = {
            name: schemas[name]
            for name in sorted(used)
            if core.get(name) != schemas[name]
        }
        if document["paths"] or document["components"]["schemas"]:
            fragments[owner] = document
    return fragments


def problems_document(codes: Mapping[str, Iterable[str]]) -> dict[str, Any]:
    """The problem codes with the names of their params."""
    return {"codes": {code: list(params) for code, params in codes.items()}}


def documents(registry: ExtensionRegistry | None = None) -> dict[Path, dict[str, Any]]:
    """Every generated contract file with its content."""
    if registry is None:
        # every installed module writes its files, enabled or not
        registry = load_extensions(enabled=module_names(extensions_root(), "backend"))
    result = {
        CONTRACTS_DIR / BOT.file: core_document(BOT),
        CONTRACTS_DIR / CLIENTS.file: core_document(CLIENTS),
        CONTRACTS_DIR / PROBLEMS_FILE: problems_document(core_problem_codes()),
        CONTRACTS_DIR / REMOTE_FILE: contract_document(),
    }
    for contract in (BOT, CLIENTS):
        for owner, document in fragment_documents(registry, contract).items():
            result[extensions_root() / owner / "contracts" / contract.file] = document
    for owner, codes in registry.problem_codes.items():
        folder = extensions_root() / owner / "contracts"
        result[folder / PROBLEMS_FILE] = problems_document(codes)
    return result


def render(document: dict[str, Any]) -> str:
    """Stable text of a contract document (sorted keys, trailing newline)."""
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    """Write the core's contracts and every extension's fragments."""
    if not CONTRACTS_DIR.is_dir():
        print(f"{CONTRACTS_DIR} does not exist: mount the repository's contracts/")
        return 1
    for target, document in documents().items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(document), encoding="utf-8")
        print(f"written {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
