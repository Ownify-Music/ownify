"""What breaks a client, and what does not."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

import check_client_api as check

ITEM = {"$ref": "#/components/schemas/Item"}
DOCUMENT: dict[str, Any] = {
    "paths": {
        "/things": {
            "get": {
                "parameters": [
                    {"in": "query", "name": "q", "schema": {"type": "string"}}
                ],
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {"type": "array", "items": ITEM}
                            }
                        }
                    }
                },
            },
            "post": {
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/New"}
                        }
                    },
                },
                "responses": {"204": {"description": ""}},
            },
        }
    },
    "components": {
        "schemas": {
            "Item": {
                "type": "object",
                "required": ["id"],
                "properties": {
                    "id": {"type": "string"},
                    "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                    "parts": {"type": "array", "items": ITEM},
                },
            },
            "New": {
                "type": "object",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string"},
                    "kind": {"type": "string", "enum": ["a", "b"]},
                },
            },
        }
    },
    "x-events": {"thing": {"id": {"type": "string"}}},
}


class Broken(unittest.TestCase):
    def setUp(self) -> None:
        self.new = copy.deepcopy(DOCUMENT)
        self.things = self.new["paths"]["/things"]
        self.item = self.new["components"]["schemas"]["Item"]
        self.asked = self.new["components"]["schemas"]["New"]

    def _is(self, *problems: str) -> None:
        self.assertEqual(check.broken(DOCUMENT, self.new), list(problems))

    def test_growing_breaks_nothing(self) -> None:
        self.new["paths"]["/more"] = {"get": {"responses": {}}}
        self.item["properties"]["more"] = {"type": "string"}
        self.item["required"].append("more")
        self.item["properties"]["note"] = {"type": "string"}
        self.asked["properties"]["more"] = {"type": "string"}
        self.asked["properties"]["name"] = {"type": ["string", "null"]}
        self.asked["properties"]["kind"]["enum"].append("c")
        self.asked["required"] = []
        self.things["get"]["parameters"].append(
            {"in": "query", "name": "limit", "schema": {"type": "integer"}}
        )
        self.new["x-events"]["other"] = {}
        self._is()

    def test_a_route_or_an_event_is_gone(self) -> None:
        del self.things["get"]
        self.new["x-events"] = {}
        self._is("GET /things: gone", "event thing: gone")

    def test_a_field_of_an_answer(self) -> None:
        del self.item["properties"]["note"]
        self._is("GET /things 200[].note: gone")

    def test_a_field_that_may_be_missing_or_empty(self) -> None:
        self.item["required"] = []
        self.item["properties"]["id"] = {"type": ["string", "null"]}
        self._is(
            "GET /things 200[].id: null/string instead of string",
            "GET /things 200[].id: may be missing now",
        )

    def test_a_question_that_wants_more(self) -> None:
        self.asked["properties"]["more"] = {"type": "string"}
        self.asked["required"].append("more")
        self.asked["properties"]["kind"]["enum"] = ["a"]
        self.things["get"]["parameters"][0]["required"] = True
        self._is(
            "GET /things ?q: required now",
            "POST /things body.kind: takes only some values now b",
            "POST /things body.more: required now",
        )

    def test_another_answer(self) -> None:
        self.things["post"]["responses"] = {"200": {}}
        self._is("POST /things: no 204 any more")


class Release(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self._write("contracts", DOCUMENT)
        # a module's document uses a schema of the core's
        module = {"paths": {"/own": copy.deepcopy(DOCUMENT["paths"]["/things"])}}
        self._write("extensions/demo/contracts", module)

    def _write(self, folder: str, document: dict[str, Any]) -> None:
        path = self.root / folder / check.NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(document), encoding="utf-8")

    def _run(self, *options: str) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return check.main(list(options), self.root)

    def test_a_release_keeps_the_promise(self) -> None:
        self.assertEqual(self._run(), 0)  # nothing was promised yet
        self.assertEqual(self._run("--released"), 1)
        self.assertEqual(self._run("--release"), 0)
        self.assertEqual(self._run("--released"), 0)

        changed = copy.deepcopy(DOCUMENT)
        del changed["components"]["schemas"]["Item"]["properties"]["note"]
        self._write("contracts", changed)
        found = check.problems(self.root)
        self.assertEqual(
            found,
            [
                "contracts/client-api.json: GET /things 200[].note: gone",
                "extensions/demo/contracts/client-api.json: GET /own 200[].note: gone",
            ],
        )
        self.assertEqual(self._run("--release"), 1)

    def test_a_contract_that_is_gone_breaks_too(self) -> None:
        self._run("--release")
        (self.root / "extensions/demo/contracts" / check.NAME).unlink()
        self.assertEqual(len(check.problems(self.root)), 2)


if __name__ == "__main__":
    unittest.main()
