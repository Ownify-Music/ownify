"""Extension fields of the request responses: values and API document."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel, Field

from app.api.request_schemas import RequestDetailResponse, RequestListItem
from app.api.v1.request_detail import (
    declare_view_fields,
    load_view_fields,
    view_fields,
)
from app.extensions.registry import RequestViewContribution


class _Inner(BaseModel):
    label: str


class _ListFields(BaseModel):
    origin: str | None = None


class _DetailFields(_ListFields):
    notes: list[str] = Field(default_factory=list)
    inner: _Inner | None = None


def _view() -> RequestViewContribution:
    def build(row: Any) -> dict[str, Any]:
        return {"origin": row.origin, "notes": ["a"], "inner": {"label": "x"}}

    return RequestViewContribution(
        "demo",
        build,
        {"RequestDetailResponse": _DetailFields, "RequestListItem": _ListFields},
    )


def test_a_response_takes_the_fields_its_schema_has_in_the_view() -> None:
    row = SimpleNamespace(id="r", origin="catalog-a")

    assert view_fields(row, [_view()], RequestListItem) == {"origin": "catalog-a"}  # type: ignore[arg-type]
    assert view_fields(row, [_view()], RequestDetailResponse) == {  # type: ignore[arg-type]
        "origin": "catalog-a",
        "notes": ["a"],
        "inner": {"label": "x"},
    }
    assert view_fields(row, [], RequestDetailResponse) == {}  # type: ignore[arg-type]


def test_the_core_schemas_keep_the_extra_fields() -> None:
    item = RequestListItem(
        request_id="r", status="queued", created_at="now", origin="catalog-a"
    )

    assert item.model_dump()["origin"] == "catalog-a"


def test_the_document_declares_the_view_fields() -> None:
    document = {
        "components": {
            "schemas": {
                "RequestListItem": {
                    "properties": {"status": {}},
                    "required": ["status"],
                },
                "RequestDetailResponse": {"properties": {}},
            }
        }
    }

    declared = declare_view_fields(document, [_view()])

    schemas = declared["components"]["schemas"]
    assert set(schemas["RequestListItem"]["properties"]) == {"status", "origin"}
    assert schemas["RequestListItem"]["required"] == ["status"]
    detail = schemas["RequestDetailResponse"]["properties"]
    assert detail["inner"]["anyOf"][0] == {"$ref": "#/components/schemas/_Inner"}
    assert "_Inner" in schemas
    assert document["components"]["schemas"]["RequestDetailResponse"] == {
        "properties": {}
    }


async def test_the_fields_that_take_a_query_are_read_once_for_all_rows() -> None:
    calls: list[list[str]] = []

    async def load(_session: Any, rows: Any) -> dict[str, dict[str, Any]]:
        calls.append([row.id for row in rows])
        return {"b": {"origin": "counted"}}

    rows = [SimpleNamespace(id=name, origin="row") for name in ("a", "b")]
    views = [_view(), replace(_view(), load=load)]

    loaded = await load_view_fields(None, rows, views)  # type: ignore[arg-type]

    assert calls == [["a", "b"]]
    assert [
        view_fields(row, views[1:], RequestListItem, loaded)["origin"]  # type: ignore[arg-type]
        for row in rows
    ] == ["row", "counted"]
    assert await load_view_fields(None, [], views) == {}  # type: ignore[arg-type]
    assert len(calls) == 1
