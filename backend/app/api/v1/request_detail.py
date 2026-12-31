"""Fields of the request detail shared by the internal API and the TMA.

The two schemas differ only in the track paths (internal only), so both
routers build their response from the same field maps. Extensions add their
own fields through request views (``ExtensionRegistry.add_request_view``):
each view gets the request row and returns its fields, and names the
responses that carry them with the model of their fields. A response takes
the fields its schema has in the view (:func:`view_fields`); the core schemas
accept them as extra fields, and the API document declares them
(:func:`declare_view_fields`).
"""

from __future__ import annotations

import copy
from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.lyrics_statuses import LYRICS_UNTRANSLATED
from app.db.models import Request, Track
from app.extensions.registry import RequestViewContribution
from app.pipeline.retry import can_retry

RequestView = RequestViewContribution
# {request id: fields} of load_view_fields
LoadedFields = Mapping[str, Mapping[str, Any]]

_REF_TEMPLATE = "#/components/schemas/{model}"


def ordered_tracks(row: Request) -> list[Track]:
    """Tracks by track number; unnumbered tracks last."""
    return sorted(
        row.tracks, key=lambda t: (t.track_number is None, t.track_number or 0)
    )


async def load_view_fields(
    session: AsyncSession, rows: Sequence[Request], views: Sequence[RequestView]
) -> LoadedFields:
    """The extensions' fields that take a query, for all ``rows`` at once."""
    loaded: dict[str, dict[str, Any]] = {}
    if not rows:
        return loaded
    for view in views:
        if view.load is None:
            continue
        for request_id, fields in (await view.load(session, rows)).items():
            loaded.setdefault(request_id, {}).update(fields)
    return loaded


def view_fields(
    row: Request,
    views: Sequence[RequestView],
    model: type[BaseModel],
    loaded: LoadedFields | None = None,
) -> dict[str, Any]:
    """The extensions' fields of ``row`` in the response ``model``.

    Each view contributes the fields its model for ``model``'s name declares,
    validated by that model; ``loaded`` holds those read by
    :func:`load_view_fields`.
    """
    fields: dict[str, Any] = {}
    for view in views:
        declared = view.schemas.get(model.__name__)
        if declared is None:
            continue
        values = {**view.build(row), **(loaded or {}).get(row.id, {})}
        known = {name: values[name] for name in declared.model_fields if name in values}
        fields.update(declared.model_validate(known).model_dump(mode="json"))
    return fields


def declare_view_fields(
    document: dict[str, Any], views: Iterable[RequestView]
) -> dict[str, Any]:
    """``document`` (an OpenAPI document) with the views' fields declared.

    The properties of each view's model join the response schema of the same
    name; the schemas the model references join the components. The
    document is copied, never changed in place.
    """
    document = copy.deepcopy(document)
    schemas = document.setdefault("components", {}).setdefault("schemas", {})
    for view in views:
        for name, model in view.schemas.items():
            target = schemas.get(name)
            if target is None:
                continue
            schema = model.model_json_schema(
                ref_template=_REF_TEMPLATE, mode="serialization"
            )
            for def_name, definition in schema.get("$defs", {}).items():
                schemas.setdefault(def_name, definition)
            target["properties"] = {
                **target.get("properties", {}),
                **schema.get("properties", {}),
            }
            required = [
                field
                for field in schema.get("required", [])
                if field not in target.get("required", [])
            ]
            if required:
                target["required"] = [*target.get("required", []), *required]
    return document


def request_detail_fields(
    row: Request, retry_types: Collection[str] = ()
) -> dict[str, Any]:
    """Request-level fields of the detail response (without tracks)."""
    return {
        "request_id": row.id,
        "status": row.status,
        "artist_name": row.artist_name,
        "album_name": row.album_name,
        "source_type": row.source_type,
        "source_url": row.source_url,
        "request_type": row.request_type,
        "track_title": row.track_title,
        "audio_quality": row.audio_quality,
        "lossy": bool(row.lossy),
        "parent_request_id": row.parent_request_id,
        "gapless_verified": row.gapless_verified,
        "error": row.error,
        "error_code": row.error_code,
        "error_params": row.error_params,
        "can_retry": can_retry(
            row,
            has_files=any(track.file_path for track in row.tracks),
            retry_types=retry_types,
        ),
        "deleted_at": row.deleted_at,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "untranslated_tracks": sum(
            1 for track in row.tracks if track.lyrics_status == LYRICS_UNTRANSLATED
        ),
        "translation_available": get_settings().lyrics_translation_enabled,
    }


def track_fields(track: Track) -> dict[str, Any]:
    """Track fields shared by both schemas (no filesystem paths)."""
    return {
        "title": track.title,
        "track_number": track.track_number,
        "disc_number": track.disc_number,
        "wanted": track.wanted is not False,
        "lyrics_status": track.lyrics_status,
        "lyrics_kind": track.lyrics_kind,
        "source_language": track.source_language,
        "rg_track_gain": track.rg_track_gain,
        "rg_album_gain": track.rg_album_gain,
        "rg_track_peak": track.rg_track_peak,
        "rg_album_peak": track.rg_album_peak,
        "loudness_lufs": track.loudness_lufs,
        "enc_delay": track.enc_delay,
        "enc_padding": track.enc_padding,
        "leading_silence_ms": track.leading_silence_ms,
        "trailing_silence_ms": track.trailing_silence_ms,
        "audio_analyzed_at": track.audio_analyzed_at,
        "codec": track.codec,
        "bit_depth": track.bit_depth,
        "sample_rate": track.sample_rate,
        "bitrate_kbps": track.bitrate_kbps,
        "lossy": bool(track.lossy),
        "lyrics_source": track.lyrics_source,
    }
