"""Having one track's lyrics done again."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.api.track_lyrics_world import (
    DETAIL_URL,
    HEADERS,
    OTHER_USER_ID,
    OWNER_BODY,
    OWNER_PARAMS,
    RETRY_URL,
    TMA_DETAIL_URL,
    USER_ID,
    LyricsEnv,
    TrackSpec,
    lines,
    not_found,
    request_status,
    seed_request,
)

import app.db.models  # noqa: F401
from app.api.deps import verify_tma_user
from app.config import get_settings
from app.core.tma_auth import TmaUser
from app.db import repository
from app.lyrics.lyrics_files import as_text
from app.lyrics.lyrics_provider import LyricsResult
from app.lyrics.lyrics_service import LyricsService

# The provider document handed to the pipeline in the single-track run.
_FETCHED_LRC = "[00:01.00]first line\n[00:02.00]second line"
_TRANSLATED_LRC = "[00:01.00] первая строка\n[00:02.00] вторая строка\n"


class _StubProvider:
    """Lyrics provider returning one fixed synced document, counting calls."""

    def __init__(self, text: str = _FETCHED_LRC) -> None:
        self.calls: list[tuple[str, str]] = []
        self._text = text

    async def get_best(
        self,
        artist: str,
        title: str,
        album: str,
        duration: float | None = None,
        source: tuple[str, str] | None = None,
        **_options: Any,
    ) -> LyricsResult:
        self.calls.append((artist, title))
        return LyricsResult(kind="synced", text=self._text, provider="stub")


class _StubTranslator:
    """Translator returning a fixed document with no backfilled lines."""

    async def translate_synced_detailed(
        self,
        text: str,
        target_language: str,
        mode: str,
        budget: Any = None,
        romanize: bool | None = None,
        **_options: Any,
    ) -> tuple[str, int]:
        return _TRANSLATED_LRC, 0

    async def translate_plain(
        self,
        text: str,
        target_language: str,
        mode: str,
        budget: Any = None,
        romanize: bool | None = None,
        **_options: Any,
    ) -> str:
        return _TRANSLATED_LRC


async def _reload(
    factory: async_sessionmaker[AsyncSession], request_id: str
) -> dict[int, Any]:
    """Return the request's tracks keyed by track number."""
    async with factory() as session:
        row = await repository.get_request_with_tracks(session, request_id)
    assert row is not None
    return {track.track_number: track for track in row.tracks}


async def _move_request(
    factory: async_sessionmaker[AsyncSession], request_id: str, new_status: str
) -> None:
    """Move the request into another state."""
    async with factory() as session:
        await repository.update_request_status(session, request_id, new_status)


def _read(path: str | None) -> str:
    """Read a lyrics file written by the pipeline."""
    assert path is not None
    return as_text(Path(path).read_text(encoding="utf-8"))


@pytest.mark.asyncio
async def test_retry_resets_only_the_target_track(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            TrackSpec(1, "translated", "synced", "en", lines("one")),
            not_found(2),
            TrackSpec(3, "failed", "plain", "en", lines("three")),
        ),
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=2),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 202
    assert response.json() == {
        "request_id": seed.request_id,
        "track_id": seed.track_ids[2],
        "track_number": 2,
        "status": "processing_lyrics",
    }

    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "translated"
    assert tracks[1].lyrics_file_path == seed.lyrics_files[1]
    assert Path(seed.lyrics_files[1]).exists()
    assert tracks[3].lyrics_status == "failed"
    assert Path(seed.lyrics_files[3]).exists()
    assert tracks[2].lyrics_status == "pending"
    assert tracks[2].lyrics_kind is None
    assert tracks[2].lyrics_file_path is None
    assert lyrics_env.processor.calls == [(seed.request_id, None, True)]
    # the addressed track id reaches the pipeline: the run closes with the
    # per-track notification instead of the album summary
    assert lyrics_env.processor.single_track_ids == [seed.track_ids[2]]
    assert (
        await request_status(lyrics_env.factory, seed.request_id) == "processing_lyrics"
    )


@pytest.mark.parametrize(
    ("lyrics_status", "kind"),
    [("translated_low_quality", "synced"), ("failed", "plain")],
)
@pytest.mark.asyncio
async def test_retry_selective_covers_low_quality_and_failed(
    lyrics_env: LyricsEnv, tmp_path: Any, lyrics_status: str, kind: str
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (TrackSpec(1, lyrics_status, kind, "en", lines("one")),),
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 202
    assert not Path(seed.lyrics_files[1]).exists()
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "pending"
    assert tracks[1].lyrics_kind is None
    assert tracks[1].source_language == "en"
    assert lyrics_env.processor.single_track_ids == [seed.track_ids[1]]


@pytest.mark.asyncio
async def test_retry_force_resets_translated_track(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            TrackSpec(1, "translated", "synced", "en", lines("one")),
            TrackSpec(2, "instrumental"),
        ),
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={**OWNER_BODY, "force": True},
    )

    assert response.status_code == 202
    assert not Path(seed.lyrics_files[1]).exists()
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "pending"
    assert tracks[2].lyrics_status == "instrumental"


@pytest.mark.asyncio
async def test_retry_forwards_normalised_overrides(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={**OWNER_BODY, "target_language": " en ", "mode": "bilingual"},
    )

    assert response.status_code == 202
    assert lyrics_env.processor.calls == [
        (seed.request_id, {"target_language": "en", "mode": "bilingual"}, True)
    ]
    assert lyrics_env.processor.single_track_ids == [seed.track_ids[1]]


@pytest.mark.asyncio
async def test_retry_unknown_request_returns_404(lyrics_env: LyricsEnv) -> None:
    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id="a" * 32, track_number=1),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}
    assert lyrics_env.processor.calls == []


@pytest.mark.asyncio
async def test_retry_unknown_track_returns_404(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=9),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Track not found"}
    assert lyrics_env.processor.calls == []


@pytest.mark.asyncio
async def test_retry_rejects_up_to_date_track(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "translated", "synced"),)
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Track lyrics are up to date (status: 'translated')"
    }
    assert lyrics_env.processor.calls == []
    assert Path(seed.lyrics_files[1]).exists()
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "translated"


@pytest.mark.asyncio
async def test_retry_rejects_instrumental_track_even_when_forced(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "instrumental"),)
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={**OWNER_BODY, "force": True},
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Track lyrics are up to date (status: 'instrumental')"
    }
    assert lyrics_env.processor.calls == []


@pytest.mark.parametrize(
    "request_status",
    ["queued", "searching", "importing", "imported", "processing_lyrics"],
)
@pytest.mark.asyncio
async def test_retry_rejects_non_terminal_request_states(
    lyrics_env: LyricsEnv, tmp_path: Any, request_status: str
) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))
    await _move_request(lyrics_env.factory, seed.request_id, request_status)

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": f"Cannot retry lyrics: request is in state '{request_status}'"
    }
    assert lyrics_env.processor.calls == []


@pytest.mark.asyncio
async def test_retry_rejects_while_pipeline_is_running(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))

    await lyrics_env.task_manager.spawn(
        f"lyrics:{seed.request_id}", asyncio.Event().wait()
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Lyrics pipeline already running for this request"
    }
    assert lyrics_env.processor.calls == []
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "not_found"
    lyrics_env.task_manager.cancel(f"lyrics:{seed.request_id}")


@pytest.mark.asyncio
async def test_retry_rejects_invalid_mode(lyrics_env: LyricsEnv, tmp_path: Any) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={**OWNER_BODY, "mode": "chatty"},
    )

    assert response.status_code == 422
    assert lyrics_env.processor.calls == []


@pytest.mark.asyncio
async def test_retry_requires_internal_token(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))
    url = RETRY_URL.format(request_id=seed.request_id, track_number=1)

    assert (await lyrics_env.client.post(url)).status_code == 401
    wrong = await lyrics_env.client.post(url, headers={"X-Internal-Token": "nope"})
    assert wrong.status_code == 401
    assert lyrics_env.processor.calls == []


@pytest.mark.asyncio
async def test_retry_rejects_other_users_request(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={"telegram_user_id": OTHER_USER_ID, "force": True},
    )
    missing_user = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={"force": True},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Request belongs to another user"}
    assert missing_user.status_code == 422
    assert lyrics_env.processor.calls == []
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "not_found"
    assert await request_status(lyrics_env.factory, seed.request_id) == "completed"


@pytest.mark.asyncio
async def test_retry_pipeline_processes_only_the_reset_track(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            TrackSpec(1, "translated", "synced", "en", lines("[00:01.00]keep me")),
            not_found(2),
            TrackSpec(3, "translated", "synced", "en", lines("[00:01.00]untouched")),
        ),
    )
    retry = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=2),
        headers=HEADERS,
        json=OWNER_BODY,
    )
    assert retry.status_code == 202
    assert lyrics_env.processor.single_track_ids == [seed.track_ids[2]]

    provider = _StubProvider()
    service = LyricsService(
        lyrics_env.factory,
        provider,
        _StubTranslator(),
        detect_language_enabled=False,
    )
    await service.process_album_lyrics(
        seed.request_id, is_retranslate=True, single_track_id=seed.track_ids[2]
    )

    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert provider.calls == [("Radiohead", "Track 2")]
    assert tracks[2].lyrics_status == "translated"
    assert tracks[2].lyrics_kind == "synced"
    assert _read(tracks[2].lyrics_file_path) == _TRANSLATED_LRC
    assert tracks[1].lyrics_status == "translated"
    assert tracks[1].lyrics_file_path == seed.lyrics_files[1]
    assert _read(seed.lyrics_files[1]) == "[00:01.00]keep me\n"
    assert tracks[3].lyrics_status == "translated"
    assert _read(seed.lyrics_files[3]) == "[00:01.00]untouched\n"
    assert await request_status(lyrics_env.factory, seed.request_id) == "completed"


@pytest.mark.asyncio
async def test_retry_resets_an_untranslated_track(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "untranslated", "plain", "en"),)
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json=OWNER_BODY,
    )

    assert response.status_code == 202
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "pending"


@pytest.mark.asyncio
async def test_retry_untranslated_with_translation_off_returns_409(
    lyrics_env: LyricsEnv, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LYRICS_TRANSLATION_ENABLED", "false")
    get_settings.cache_clear()
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "untranslated", "plain", "en"),)
    )

    response = await lyrics_env.client.post(
        RETRY_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        json={**OWNER_BODY, "force": True},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Translation is disabled on this server"}
    tracks = await _reload(lyrics_env.factory, seed.request_id)
    assert tracks[1].lyrics_status == "untranslated"
    async with lyrics_env.factory() as session:
        request = await repository.get_request(session, seed.request_id)
    assert request is not None and request.status == "completed"


@pytest.mark.asyncio
async def test_detail_exposes_wanted_flag(lyrics_env: LyricsEnv, tmp_path: Any) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (not_found(1), not_found(2))
    )
    async with lyrics_env.factory() as session:
        await repository.set_tracks_wanted(
            session, seed.request_id, [seed.track_ids[2]]
        )
    lyrics_env.app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=USER_ID, first_name="Tester"
    )

    internal = await lyrics_env.client.get(
        DETAIL_URL.format(request_id=seed.request_id),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )
    tma = await lyrics_env.client.get(TMA_DETAIL_URL.format(request_id=seed.request_id))

    for response in (internal, tma):
        assert response.status_code == 200
        wanted = {t["track_number"]: t["wanted"] for t in response.json()["tracks"]}
        assert wanted == {1: False, 2: True}
