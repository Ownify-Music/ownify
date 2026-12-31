"""A track's lyrics on the request: the preview and the detail."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import pytest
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

_PREVIEW_URL = "/api/v1/requests/{request_id}/tracks/{track_number}/lyrics"


@pytest.mark.asyncio
async def test_preview_returns_full_shape_and_caps_content(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            TrackSpec(
                1,
                "translated",
                "synced",
                "en",
                lines("[00:01.00]one", "[00:02.00]two", "[00:03.00]three"),
            ),
        ),
    )
    Path(seed.lyrics_files[1]).write_text(
        "\n".join(
            [
                "[ar:Radiohead]",
                "[00:01.00]one",
                "",
                "[00:02.00]two",
                "[00:03.00]three",
                "[00:04.00]four",
                "[00:05.00]five",
                "[00:06.00]six",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 200
    assert response.json() == {
        "track_id": seed.track_ids[1],
        "track_number": 1,
        "title": "Track 1",
        "lyrics_status": "translated",
        "lyrics_kind": "synced",
        "source_language": "en",
        "lyrics_file_path": seed.lyrics_files[1],
        "content": (
            "[ar:Radiohead]\n[00:01.00]one\n[00:02.00]two\n"
            "[00:03.00]three\n[00:04.00]four"
        ),
        "content_truncated": True,
    }


@pytest.mark.asyncio
async def test_preview_omits_truncation_flag_for_short_file(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (TrackSpec(1, "translated", "synced", "en", lines("one", "two")),),
    )

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["content"] == "one\ntwo"
    assert body["content_truncated"] is False


@pytest.mark.asyncio
async def test_preview_honours_configured_line_cap(
    lyrics_env: LyricsEnv, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            TrackSpec(
                1,
                "translated",
                "synced",
                None,
                lines("one", "two", "three", "four"),
            ),
        ),
    )
    monkeypatch.setenv("LYRICS_PREVIEW_MAX_LINES", "2")
    get_settings.cache_clear()

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["content"] == "one\ntwo"
    assert body["content_truncated"] is True


@pytest.mark.asyncio
async def test_preview_reports_plain_low_quality_track(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (TrackSpec(1, "translated_low_quality", "plain", "ja", lines("line")),),
    )

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["lyrics_status"] == "translated_low_quality"
    assert body["lyrics_kind"] == "plain"
    assert body["source_language"] == "ja"
    assert body["content"] == "line"


@pytest.mark.asyncio
async def test_preview_unknown_request_returns_404(lyrics_env: LyricsEnv) -> None:
    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id="a" * 32, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Request not found"}


@pytest.mark.asyncio
async def test_preview_unknown_track_number_returns_404(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "translated", "synced"),)
    )

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=9),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Track not found"}


@pytest.mark.asyncio
async def test_preview_without_lyrics_file_returns_404(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            not_found(1),
            TrackSpec(2, "instrumental"),
        ),
    )

    for number in (1, 2):
        response = await lyrics_env.client.get(
            _PREVIEW_URL.format(request_id=seed.request_id, track_number=number),
            headers=HEADERS,
            params=OWNER_PARAMS,
        )
        assert response.status_code == 404
        assert response.json() == {"detail": "No lyrics file for this track"}


@pytest.mark.asyncio
async def test_preview_with_deleted_file_returns_404(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "translated", "synced"),)
    )
    Path(seed.lyrics_files[1]).unlink()

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "No lyrics file for this track"}


@pytest.mark.asyncio
async def test_preview_requires_internal_token(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "translated", "synced"),)
    )
    url = _PREVIEW_URL.format(request_id=seed.request_id, track_number=1)

    assert (await lyrics_env.client.get(url)).status_code == 401
    wrong = await lyrics_env.client.get(url, headers={"X-Internal-Token": "nope"})
    assert wrong.status_code == 401


@pytest.mark.asyncio
async def test_preview_rejects_other_users_request(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "translated", "synced"),)
    )

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params={"telegram_user_id": OTHER_USER_ID},
    )
    missing_user = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Request belongs to another user"}
    assert missing_user.status_code == 422


@pytest.mark.asyncio
async def test_internal_detail_exposes_source_language(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (
            TrackSpec(1, "translated", "synced", "ja", lines("one")),
            not_found(2),
        ),
    )

    response = await lyrics_env.client.get(
        DETAIL_URL.format(request_id=seed.request_id),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 200
    tracks = {track["track_number"]: track for track in response.json()["tracks"]}
    assert tracks[1]["source_language"] == "ja"
    assert tracks[2]["source_language"] is None


@pytest.mark.asyncio
async def test_tma_detail_exposes_source_language(
    lyrics_env: LyricsEnv, tmp_path: Any
) -> None:
    seed = await seed_request(
        lyrics_env.factory, tmp_path, (TrackSpec(1, "translated", "synced", "ko"),)
    )
    lyrics_env.app.dependency_overrides[verify_tma_user] = lambda: TmaUser(
        id=USER_ID, first_name="Tester"
    )

    response = await lyrics_env.client.get(
        TMA_DETAIL_URL.format(request_id=seed.request_id)
    )

    assert response.status_code == 200
    assert response.json()["tracks"][0]["source_language"] == "ko"


@pytest.mark.asyncio
async def test_retry_double_tap_runs_once(lyrics_env: LyricsEnv, tmp_path: Any) -> None:
    """Two concurrent retries of one track: the claim lets exactly one through."""
    seed = await seed_request(lyrics_env.factory, tmp_path, (not_found(1),))
    url = RETRY_URL.format(request_id=seed.request_id, track_number=1)

    responses = await asyncio.gather(
        lyrics_env.client.post(url, headers=HEADERS, json=OWNER_BODY),
        lyrics_env.client.post(url, headers=HEADERS, json=OWNER_BODY),
    )

    assert sorted(r.status_code for r in responses) == [202, 409]
    assert len(lyrics_env.processor.calls) == 1
    assert (
        await request_status(lyrics_env.factory, seed.request_id) == "processing_lyrics"
    )


@pytest.mark.asyncio
async def test_preview_reads_the_file_on_a_worker_thread(
    lyrics_env: LyricsEnv, tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import threading

    from app.api.v1 import request_lyrics as requests_module

    loop_thread = threading.get_ident()
    threads: list[int] = []
    real_preview = requests_module.read_lyrics_preview

    def _preview(*args: Any) -> Any:
        threads.append(threading.get_ident())
        return real_preview(*args)

    monkeypatch.setattr(requests_module, "read_lyrics_preview", _preview)
    seed = await seed_request(
        lyrics_env.factory,
        tmp_path,
        (TrackSpec(1, "translated", "synced", "en", lines("one", "two")),),
    )

    response = await lyrics_env.client.get(
        _PREVIEW_URL.format(request_id=seed.request_id, track_number=1),
        headers=HEADERS,
        params=OWNER_PARAMS,
    )

    assert response.status_code == 200
    assert threads and loop_thread not in threads
