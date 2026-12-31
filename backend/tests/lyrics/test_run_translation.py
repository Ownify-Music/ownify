"""What the model is asked and what becomes of its answer."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.lyrics.runs import (
    LRC,
    LRC_RU,
    PLAIN,
    FakeLyricsProvider,
    FakeNotifier,
    FakeTranslator,
    album_dir,
    create_request_with_tracks,
    fetch_request,
    fetch_tracks,
    make_service,
    plain,
    read,
    synced,
)

import app.db.models  # noqa: F401
from app.access.limits import TokenMeter
from app.db.repository import (
    commit_lyrics_reset,
    reset_tracks_for_retranslate,
    update_request_resolution,
    update_request_status,
)

# Ten-line fixture for ratio math: one backfilled line out of ten = 0.1.
_LRC_10 = "\n".join(
    f"[{(10 + index * 20) // 60:02d}:{(10 + index * 20) % 60:02d}.00]"
    f"English line {index + 1}"
    for index in range(10)
)


@pytest.mark.asyncio
async def test_translation_failure_writes_original_and_marks_failed(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator(raise_error=True)
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed_partial"

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == "failed"
    assert tracks[0].lyrics_kind == "synced"
    assert tracks[0].lyrics_file_path is not None

    # original (untranslated) LRC must be the fallback content
    assert read(tracks[0].lyrics_file_path) == LRC

    assert notifier.calls[0]["payload"]["failed_tracks"] == 1


@pytest.mark.asyncio
async def test_plain_translation_failure_writes_original_txt(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Karma Police": plain(PLAIN)})
    translator = FakeTranslator(raise_error=True)
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Karma Police",
                "file_path": os.path.join(
                    album_dir(music_dir), "03 - Karma Police.flac"
                ),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    track = tracks[0]
    assert track.lyrics_status == "failed"
    assert track.lyrics_kind == "plain"
    assert read(track.lyrics_file_path) == PLAIN

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed_partial"
    assert notifier.calls[0]["payload"]["failed_tracks"] == 1
    assert notifier.calls[0]["payload"]["plain_tracks"] == 1


@pytest.mark.asyncio
async def test_translation_disabled_writes_original(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=notifier,
        translation_enabled=False,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == "untranslated"
    assert tracks[0].lyrics_kind == "synced"
    assert read(tracks[0].lyrics_file_path) == LRC
    assert translator.synced_calls == []
    # Untranslated is a success: the request completes, and the summary
    # counts the track and says that translation is unavailable.
    request = await fetch_request(session_factory, request_id)
    assert request is not None and request.status == "completed"
    payload = notifier.calls[-1]["payload"]
    assert notifier.calls[-1]["notification_type"] == "lyrics_completed"
    assert payload["status"] == "completed"
    assert payload["untranslated_tracks"] == 1
    assert payload["translated_tracks"] == 0
    assert payload["translation_available"] is False


class _SpentLimits:
    """Everybody's tokens of the day are used up."""

    def __init__(self) -> None:
        self.saved: list[int] = []

    async def meter(self, telegram_user_id: int) -> TokenMeter:
        return TokenMeter("2026-12-25", 5, lambda: 5)

    async def save(self, telegram_user_id: int) -> None:
        self.saved.append(telegram_user_id)


@pytest.mark.asyncio
async def test_spent_tokens_leave_the_lyrics_untranslated(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    path = os.path.join(album_dir(str(tmp_path)), "01 - Airbag.flac")
    limits = _SpentLimits()
    service = make_service(
        session_factory,
        provider=FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)}),
        translator=FakeTranslator(),
        limits=limits,
    )
    request_id = await create_request_with_tracks(
        session_factory, tracks=[{"title": "Airbag", "file_path": path}]
    )
    await service.process_album_lyrics(request_id)

    (track,) = await fetch_tracks(session_factory, request_id)
    assert track.lyrics_status == "untranslated"
    assert len(limits.saved) == 1


@pytest.mark.asyncio
async def test_llm_budget_exhaustion(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    music_dir = str(tmp_path)
    titles = ("Airbag", "Paranoid Android", "Karma Police")
    provider = FakeLyricsProvider(
        results_by_title={title: synced(LRC) for title in titles}
    )
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=notifier,
        max_llm_calls=2,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": title,
                "file_path": os.path.join(
                    album_dir(music_dir), f"{i:02d} - {title}.flac"
                ),
            }
            for i, title in enumerate(titles, start=1)
        ],
    )

    with caplog.at_level(logging.WARNING):
        await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    statuses = sorted(track.lyrics_status for track in tracks)
    assert statuses == ["failed", "translated", "translated"]
    assert len(translator.synced_calls) == 2

    for track in tracks:
        assert track.lyrics_kind == "synced"
        assert track.lyrics_file_path is not None
        content = read(track.lyrics_file_path)
        if track.lyrics_status == "translated":
            assert content == LRC_RU
        else:
            # original (untranslated) LRC is written when the budget ran out
            assert content == LRC

    budget_warnings = [
        record for record in caplog.records if "budget" in record.getMessage().lower()
    ]
    assert budget_warnings

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed_partial"

    payload = notifier.calls[0]["payload"]
    assert payload["translated_tracks"] == 2
    assert payload["failed_tracks"] == 1


@pytest.mark.asyncio
async def test_llm_budget_zero_disables_guard(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Paranoid Android": synced(LRC)}
    )
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=notifier,
        max_llm_calls=0,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Paranoid Android",
                "file_path": os.path.join(
                    album_dir(music_dir), "02 - Paranoid Android.flac"
                ),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    assert all(track.lyrics_status == "translated" for track in tracks)
    assert len(translator.synced_calls) == 2

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"


@pytest.mark.asyncio
async def test_retranslate_with_overrides_and_flag(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    music_dir = str(tmp_path)
    translated_path = os.path.join(album_dir(music_dir), "03 - Karma Police.ttml")
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Paranoid Android": synced(LRC)}
    )
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Paranoid Android",
                "file_path": os.path.join(
                    album_dir(music_dir), "02 - Paranoid Android.flac"
                ),
            },
            {
                "title": "Karma Police",
                "file_path": os.path.join(
                    album_dir(music_dir), "03 - Karma Police.flac"
                ),
                "lyrics_status": "translated",
                "lyrics_kind": "synced",
                "lyrics_file_path": translated_path,
            },
        ],
    )

    await service.process_album_lyrics(
        request_id,
        overrides={"target_language": "en", "mode": "bilingual"},
        is_retranslate=True,
    )

    # Only the pending (reset) tracks were re-processed with the overrides.
    assert len(translator.synced_calls) == 2
    assert all(
        language == "en" and mode == "bilingual"
        for _, language, mode in translator.synced_calls
    )
    fetched_titles = {call[1] for call in provider.calls}
    assert fetched_titles == {"Airbag", "Paranoid Android"}

    tracks = await fetch_tracks(session_factory, request_id)
    by_title = {track.title: track for track in tracks}
    karma = by_title["Karma Police"]
    assert karma.lyrics_status == "translated"
    assert karma.lyrics_kind == "synced"
    assert karma.lyrics_file_path == translated_path
    for title in ("Airbag", "Paranoid Android"):
        track = by_title[title]
        assert track.lyrics_status == "translated"
        assert track.lyrics_kind == "synced"
        assert track.lyrics_file_path is not None

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    payload = notifier.calls[0]["payload"]
    assert payload["retranslate"] is True
    assert payload["synced_tracks"] == 3
    assert payload["plain_tracks"] == 0


@pytest.mark.asyncio
async def test_high_backfill_ratio_flags_low_quality_but_writes_file(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """40% backfilled (1 of 2 lines) → translated_low_quality, file still written."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator(backfilled_count=1)
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    track = tracks[0]
    assert track.lyrics_status == "translated_low_quality"
    assert track.lyrics_kind == "synced"
    assert track.lyrics_file_path is not None
    assert os.path.exists(track.lyrics_file_path)
    assert read(track.lyrics_file_path) == LRC_RU

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    # low quality is a SUCCESS outcome for the request-level aggregation
    assert request.status == "completed"

    payload = notifier.calls[0]["payload"]
    assert payload["low_quality_tracks"] == 1
    assert payload["translated_tracks"] == 1
    assert payload["low_quality_tracks"] <= payload["translated_tracks"]


@pytest.mark.asyncio
async def test_low_backfill_ratio_stays_translated(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """10% backfilled (1 of 10 lines) → plain ``translated``."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(_LRC_10)})
    translator = FakeTranslator(backfilled_count=1)
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == "translated"
    assert read(tracks[0].lyrics_file_path) == LRC_RU

    payload = notifier.calls[0]["payload"]
    assert payload["low_quality_tracks"] == 0
    assert payload["translated_tracks"] == 1


@pytest.mark.asyncio
async def test_ratio_threshold_above_one_never_flags(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """``LYRICS_LOW_QUALITY_RATIO=1.1``: even a fully backfilled zip stays translated."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator(backfilled_count=2)
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=notifier,
        low_quality_ratio=1.1,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].lyrics_status == "translated"

    payload = notifier.calls[0]["payload"]
    assert payload["low_quality_tracks"] == 0


@pytest.mark.asyncio
async def test_payload_counts_invariant_with_low_quality_tracks(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """The lyrics_completed counts stay consistent when low-quality tracks exist."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Paranoid Android": synced(LRC)}
    )
    translator = FakeTranslator(backfilled_count=1)
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Paranoid Android",
                "file_path": os.path.join(
                    album_dir(music_dir), "02 - Paranoid Android.flac"
                ),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    payload = notifier.calls[0]["payload"]
    assert payload["total_tracks"] == 2
    assert payload["low_quality_tracks"] == 2
    # translated_tracks includes the low-quality tracks
    assert payload["translated_tracks"] == 2
    assert payload["low_quality_tracks"] <= payload["translated_tracks"]
    assert (
        payload["translated_tracks"]
        + payload["not_found_tracks"]
        + payload["failed_tracks"]
        + payload["instrumental_tracks"]
        == payload["total_tracks"]
    )


async def _three_track_request(
    session_factory: async_sessionmaker[AsyncSession],
    music_dir: str,
    wanted: list[dict[str, Any]] | None,
) -> str:
    """A three-track album request whose wanted set is ``wanted``."""
    titles = ("Airbag", "Paranoid Android", "Subterranean Homesick Alien")
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": title,
                "file_path": os.path.join(
                    album_dir(music_dir), f"{index:02d} - {title}.flac"
                ),
            }
            for index, title in enumerate(titles, start=1)
        ],
    )
    async with session_factory() as session:
        await update_request_resolution(
            session, request_id, "Radiohead", "OK Computer", wanted_tracks=wanted
        )
    return request_id


def _all_synced_provider() -> FakeLyricsProvider:
    return FakeLyricsProvider(
        results_by_title={
            "Airbag": synced(LRC),
            "Paranoid Android": synced(LRC),
            "Subterranean Homesick Alien": synced(LRC),
        }
    )


@pytest.mark.asyncio
async def test_unmatched_wanted_entry_translates_every_track(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    music_dir = str(tmp_path)
    translator = FakeTranslator()
    service = make_service(
        session_factory, provider=_all_synced_provider(), translator=translator
    )
    request_id = await _three_track_request(
        session_factory,
        music_dir,
        [{"disc_number": 2, "track_number": 9, "title": "Not On This Album"}],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    assert len(translator.synced_calls) == 3
    assert all(track.wanted for track in tracks)
    assert {track.lyrics_status for track in tracks} == {"translated"}


@pytest.mark.asyncio
async def test_request_without_wanted_spec_translates_every_track(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    music_dir = str(tmp_path)
    translator = FakeTranslator()
    service = make_service(
        session_factory, provider=_all_synced_provider(), translator=translator
    )
    request_id = await _three_track_request(session_factory, music_dir, None)

    await service.process_album_lyrics(request_id)

    assert len(translator.synced_calls) == 3


class _OwnerSettings:
    """``user_settings`` stand-in returning fixed effective values."""

    def __init__(self, **values: Any) -> None:
        self.values = {
            "translation": "auto",
            "target_language": "ru",
            "lyrics_mode": "translated",
            "cjk_romanize": False,
            **values,
        }
        self.users: list[int] = []

    async def effective(self, telegram_user_id: int) -> Any:
        self.users.append(telegram_user_id)
        return SimpleNamespace(values=self.values)


@pytest.mark.asyncio
async def test_manual_translation_writes_every_track_untranslated(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    translator = FakeTranslator()
    owner = _OwnerSettings(translation="manual")
    service = make_service(
        session_factory,
        provider=_all_synced_provider(),
        translator=translator,
        user_settings=owner,
    )
    request_id = await _three_track_request(session_factory, str(tmp_path), None)

    await service.process_album_lyrics(request_id)

    assert owner.users == [42]
    assert translator.synced_calls == []
    tracks = await fetch_tracks(session_factory, request_id)
    assert {track.lyrics_status for track in tracks} == {"untranslated"}
    request = await fetch_request(session_factory, request_id)
    assert request is not None and request.status == "completed"

    # The Translate button (a retranslate) translates them anyway.
    async with session_factory() as session:
        reset = await reset_tracks_for_retranslate(session, request_id)
        await commit_lyrics_reset(session, reset)
        await update_request_status(session, request_id, "processing_lyrics")
    await service.process_album_lyrics(request_id, is_retranslate=True)
    assert len(translator.synced_calls) == 3


@pytest.mark.asyncio
async def test_owner_language_mode_and_romanization_reach_the_translator(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=_all_synced_provider(),
        translator=translator,
        user_settings=_OwnerSettings(
            target_language="de", lyrics_mode="bilingual", cjk_romanize=True
        ),
    )
    request_id = await _three_track_request(session_factory, str(tmp_path), None)

    await service.process_album_lyrics(request_id)

    assert {(lang, mode) for _, lang, mode in translator.synced_calls} == {
        ("de", "bilingual")
    }
    assert translator.romanize_calls == [True, True, True]


@pytest.mark.asyncio
async def test_a_retranslate_language_wins_over_the_owner_setting(
    session_factory: async_sessionmaker[AsyncSession], tmp_path: Path
) -> None:
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=_all_synced_provider(),
        translator=translator,
        user_settings=_OwnerSettings(target_language="de"),
    )
    request_id = await _three_track_request(session_factory, str(tmp_path), None)

    await service.process_album_lyrics(request_id, overrides={"target_language": "es"})

    assert {lang for _, lang, _ in translator.synced_calls} == {"es"}
