"""What a release promised to programs outside still holds.

``client-api.json`` in ``contracts/`` and in ``extensions/*/contracts/`` lists
the routes other programs may use; ``released/`` beside it keeps the file as
the last release had it. A client is updated later than the server, so within
one major version a contract only grows: no route, parameter, field of an
answer or event goes away or changes its type, and nothing new is required of
a question. Exit code 1 for what would break one. Standard library only, run
from the repository root:

    python scripts/check_client_api.py             compare
    python scripts/check_client_api.py --release   keep today's as released
    python scripts/check_client_api.py --released  is today's kept already?
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

NAME = "client-api.json"
KEPT = "released"
_PARTS = ("anyOf", "oneOf", "allOf")
_ANY = frozenset({"any"})


class _Side:
    """One of the two documents, with its references followed."""

    def __init__(self, document: dict[str, Any], shared: dict[str, Any]) -> None:
        self.paths: dict[str, Any] = document.get("paths", {})
        self.events: dict[str, Any] = document.get("x-events", {})
        self._schemas = {**shared, **document.get("components", {}).get("schemas", {})}

    def variants(self, schema: dict[str, Any]) -> list[dict[str, Any]]:
        """The plain schemas a value may have."""
        if "$ref" in schema:
            name = schema["$ref"].rsplit("/", 1)[-1]
            return self.variants(self._schemas.get(name, {}))
        for part in _PARTS:
            if part in schema:
                return [found for one in schema[part] for found in self.variants(one)]
        return [schema]


def _types(variants: list[dict[str, Any]]) -> frozenset[str]:
    found: set[str] = set()
    for schema in variants:
        types = schema.get("type")
        if types is None:
            return _ANY
        found |= {types} if isinstance(types, str) else set(types)
    return frozenset(found)


def _values(variants: list[dict[str, Any]]) -> set[Any] | None:
    """What an enumeration allows; ``None`` for a value of any kind."""
    lists = [schema["enum"] for schema in variants if "enum" in schema]
    return {value for values in lists for value in values} if lists else None


def _properties(variants: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        name: value
        for schema in variants
        for name, value in schema.get("properties", {}).items()
    }


def _required(variants: list[dict[str, Any]]) -> set[str]:
    return {name for schema in variants for name in schema.get("required", ())}


class _Comparison:
    """Walks both documents side by side."""

    def __init__(self, old: _Side, new: _Side) -> None:
        self._old, self._new = old, new
        self._seen: set[tuple[str, str, bool]] = set()

    def schema(
        self, at: str, old: dict[str, Any], new: dict[str, Any], *, answer: bool
    ) -> Iterator[str]:
        """``answer``: the server sends it; otherwise it is sent to the server."""
        key = (json.dumps(old, sort_keys=True), json.dumps(new, sort_keys=True), answer)
        if key in self._seen:
            return
        if "$ref" in old:
            self._seen.add(key)
        before, now = self._old.variants(old), self._new.variants(new)
        yield from self._kind(at, before, now, answer)
        had, has = _properties(before), _properties(now)
        for name, value in had.items():
            if name not in has:
                yield f"{at}.{name}: gone"
            else:
                yield from self.schema(f"{at}.{name}", value, has[name], answer=answer)
        was_required, is_required = _required(before), _required(now)
        if answer:
            for name in sorted((was_required - is_required) & has.keys()):
                yield f"{at}.{name}: may be missing now"
        else:
            for name in sorted(is_required - was_required):
                yield f"{at}.{name}: required now"
        for part in ("items", "additionalProperties"):
            inner = [
                next((s[part] for s in side if isinstance(s.get(part), dict)), None)
                for side in (before, now)
            ]
            if inner[0] is not None and inner[1] is not None:
                yield from self.schema(f"{at}[]", inner[0], inner[1], answer=answer)

    @staticmethod
    def _kind(
        at: str,
        before: list[dict[str, Any]],
        now: list[dict[str, Any]],
        answer: bool,
    ) -> Iterator[str]:
        had, has = _types(before), _types(now)
        # an answer may promise more, a question may allow more
        fits = had == _ANY or has <= had if answer else has == _ANY or had <= has
        if not fits:
            yield f"{at}: {'/'.join(sorted(has))} instead of {'/'.join(sorted(had))}"
        # a client has to bear a value it does not know, the server does not
        if not answer and (allowed := _values(now)) is not None:
            asked = _values(before)
            lost = sorted(map(str, asked - allowed)) if asked else []
            if asked is None or lost:
                yield f"{at}: takes only some values now {' '.join(lost)}".rstrip()

    def operation(
        self, at: str, old: dict[str, Any], new: dict[str, Any]
    ) -> Iterator[str]:
        had = {(p["in"], p["name"]): p for p in old.get("parameters", ())}
        has = {(p["in"], p["name"]): p for p in new.get("parameters", ())}
        for key, parameter in had.items():
            name = f"{at} ?{key[1]}"
            if key not in has:
                yield f"{name}: gone"
                continue
            yield from self.schema(
                name, parameter["schema"], has[key]["schema"], answer=False
            )
        for key, parameter in has.items():
            before = had.get(key, {})
            if parameter.get("required") and not before.get("required"):
                yield f"{at} ?{key[1]}: required now"
        yield from self._body(at, old, new)
        for status, answer in old.get("responses", {}).items():
            # the refusals are the problem codes
            if not status.startswith("2"):
                continue
            if status not in new.get("responses", {}):
                yield f"{at}: no {status} any more"
                continue
            yield from self._content(
                f"{at} {status}", answer, new["responses"][status], answer=True
            )

    def _body(self, at: str, old: dict[str, Any], new: dict[str, Any]) -> Iterator[str]:
        before, now = old.get("requestBody"), new.get("requestBody")
        if before is None:
            if now is not None and now.get("required"):
                yield f"{at}: a body is required now"
            return
        yield from self._content(f"{at} body", before, now or {}, answer=False)

    def _content(
        self, at: str, old: dict[str, Any], new: dict[str, Any], *, answer: bool
    ) -> Iterator[str]:
        for kind, content in old.get("content", {}).items():
            now = new.get("content", {}).get(kind)
            if now is None:
                yield f"{at}: no {kind} any more"
                continue
            yield from self.schema(
                at, content.get("schema", {}), now.get("schema", {}), answer=answer
            )

    def all(self) -> Iterator[str]:
        for path, methods in self._old.paths.items():
            for method, operation in methods.items():
                at = f"{method.upper()} {path}"
                now = self._new.paths.get(path, {}).get(method)
                if now is None:
                    yield f"{at}: gone"
                else:
                    yield from self.operation(at, operation, now)
        for name, fields in self._old.events.items():
            if name not in self._new.events:
                yield f"event {name}: gone"
                continue
            yield from self.schema(
                f"event {name}",
                {"properties": fields},
                {"properties": self._new.events[name]},
                answer=True,
            )


def broken(
    old: dict[str, Any],
    new: dict[str, Any],
    old_core: dict[str, Any] | None = None,
    new_core: dict[str, Any] | None = None,
) -> list[str]:
    """What a client of ``old`` cannot rely on in ``new``.

    A module's document leaves out the schemas it shares with the core's.
    """

    def shared(core: dict[str, Any] | None) -> dict[str, Any]:
        return (core or {}).get("components", {}).get("schemas", {})

    return list(
        _Comparison(_Side(old, shared(old_core)), _Side(new, shared(new_core))).all()
    )


def contracts(root: Path) -> list[Path]:
    """Today's documents, the core's first."""
    return [
        root / "contracts" / NAME,
        *sorted(root.glob(f"extensions/*/contracts/{NAME}")),
    ]


def _kept(path: Path) -> Path:
    return path.parent / KEPT / NAME


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def problems(root: Path) -> list[str]:
    """What broke since the release, in every contract of the tree."""
    core = contracts(root)[0]
    found = []
    kept = sorted(
        {path.parents[1] / NAME for path in root.glob(f"**/contracts/{KEPT}/{NAME}")}
    )
    for path in kept:
        name = path.relative_to(root).as_posix()
        found += [
            f"{name}: {problem}"
            for problem in broken(
                _read(_kept(path)), _read(path), _read(_kept(core)), _read(core)
            )
        ]
    return found


def not_kept(root: Path) -> list[str]:
    """The documents that differ from what is kept as released."""
    return [
        path.relative_to(root).as_posix()
        for path in contracts(root)
        if _read(path) != _read(_kept(path))
    ]


def main(argv: list[str] | None = None, root: Path = Path()) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--release", action="store_true", help="keep as released")
    action.add_argument("--released", action="store_true", help="is it kept?")
    options = parser.parse_args(argv)
    found = problems(root)
    if options.released:
        found += [
            f"{name}: run python scripts/check_client_api.py --release"
            for name in not_kept(root)
        ]
    for problem in found:
        print(problem)
    print(f"contract for clients: {len(found)} problem(s)")
    if options.release and not found:
        for path in contracts(root):
            _kept(path).parent.mkdir(exist_ok=True)
            shutil.copyfile(path, _kept(path))
            print(f"kept {_kept(path)}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
