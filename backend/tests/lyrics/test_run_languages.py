"""Languages of the lyrics: detection, instrumentals and romanization."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.lyrics.runs import (
    JA,
    JA_READING,
    KO,
    KO_READING,
    LRC,
    LRC_JA,
    LRC_RU,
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
from app.db.repository import (
    commit_lyrics_reset,
    reset_tracks_for_retranslate,
)
from app.lyrics import romanizer

# Long English fixture: enough non-whitespace characters for langdetect.
_LRC_EN_LONG = (
    "[00:12.34] Yesterday all my troubles seemed so far away\n"
    "[00:20.00] Now it looks as though they're here to stay\n"
    "[00:28.00] Oh I believe in yesterday"
)
# Instrumental fixtures: no translatable content anywhere.
_LRC_TIMECODE_ONLY = "[00:12.34]\n[00:20.00]\n[00:28.00]"
_WHITESPACE_PLAIN = "   \n\t  \n"
_CHORUS = "Baby you are so beautiful"
_LRC_JA_ROMANIZED = f"[00:12.34] {JA} ({JA_READING})\n[00:20.00] {KO} ({KO_READING})"
_LRC_JA_MIXED = f"[00:12.34] {KO}\n[00:20.00] {_CHORUS}\n[00:28.00] {JA}"
_LRC_JA_MIXED_ROMANIZED = (
    f"[00:12.34] {KO} ({KO_READING})\n"
    f"[00:20.00] {_CHORUS}\n"
    f"[00:28.00] {JA} ({JA_READING})"
)
_PLAIN_JA = f"{JA}\n\n{_CHORUS}"
_PLAIN_JA_ROMANIZED = f"{JA} ({JA_READING})\n\n{_CHORUS}"


@pytest.mark.asyncio
async def test_same_language_skip_writes_original_without_llm(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """English lyrics with target ``en`` skip the LLM and write the original."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(_LRC_EN_LONG)})
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=notifier,
        target_language="en",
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
    assert track.lyrics_status == "translated"
    assert track.lyrics_kind == "synced"
    assert track.source_language == "en"
    assert read(track.lyrics_file_path) == _LRC_EN_LONG
    assert translator.synced_calls == []

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"


@pytest.mark.asyncio
async def test_detection_failure_proceeds_with_normal_llm_flow(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A ``None`` detection result never blocks translation."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory, provider=provider, translator=translator, notifier=notifier
    )

    def _fail(text: str) -> None:
        return None

    monkeypatch.setattr("app.lyrics.track_lyrics.detect_language", _fail)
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
    assert tracks[0].source_language is None
    assert read(tracks[0].lyrics_file_path) == LRC_RU
    assert len(translator.synced_calls) == 1


@pytest.mark.asyncio
async def test_detect_language_disabled_skips_detection(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """``LYRICS_DETECT_LANGUAGE=false``: no detection, source_language NULL."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC)})
    translator = FakeTranslator()
    notifier = FakeNotifier()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=notifier,
        detect_language_enabled=False,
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
    assert tracks[0].source_language is None
    assert read(tracks[0].lyrics_file_path) == LRC_RU
    assert len(translator.synced_calls) == 1


@pytest.mark.asyncio
async def test_source_language_persisted_on_translated_track(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """Every fetched track persists its detected language before translation."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(_LRC_EN_LONG)})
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
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    assert tracks[0].source_language == "en"
    assert tracks[0].lyrics_status == "translated"
    assert read(tracks[0].lyrics_file_path) == LRC_RU
    assert len(translator.synced_calls) == 1


@pytest.mark.asyncio
async def test_timecode_only_lrc_marks_instrumental(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A timecode-only LRC fetch yields ``instrumental``: no file, no LLM call."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(_LRC_TIMECODE_ONLY)}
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
            }
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    track = tracks[0]
    assert track.lyrics_status == "instrumental"
    assert track.lyrics_kind is None
    assert track.lyrics_file_path is None
    assert not os.path.exists(os.path.join(album_dir(music_dir), "01 - Airbag.ttml"))
    assert not os.path.exists(os.path.join(album_dir(music_dir), "01 - Airbag.txt"))
    assert translator.synced_calls == []

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    payload = notifier.calls[0]["payload"]
    assert payload["instrumental_tracks"] == 1
    assert payload["translated_tracks"] == 0
    assert payload["not_found_tracks"] == 0
    assert payload["failed_tracks"] == 0
    assert (
        payload["translated_tracks"]
        + payload["not_found_tracks"]
        + payload["failed_tracks"]
        + payload["instrumental_tracks"]
        == payload["total_tracks"]
    )


@pytest.mark.asyncio
async def test_whitespace_plain_text_marks_instrumental(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A whitespace-only plain fetch yields ``instrumental``."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Karma Police": plain(_WHITESPACE_PLAIN)}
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
    assert track.lyrics_status == "instrumental"
    assert track.lyrics_kind is None
    assert track.lyrics_file_path is None
    assert not os.path.exists(
        os.path.join(album_dir(music_dir), "03 - Karma Police.txt")
    )
    assert translator.plain_calls == []

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"


@pytest.mark.asyncio
async def test_provider_miss_instrumental_title_vs_normal_title(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """Provider miss + "Instrumental" title → instrumental; normal title → not_found."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Interlude (Instrumental)": None, "Missing": None}
    )
    notifier = FakeNotifier()
    service = make_service(session_factory, provider=provider, notifier=notifier)

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Interlude (Instrumental)",
                "file_path": os.path.join(
                    album_dir(music_dir), "01 - Interlude (Instrumental).flac"
                ),
            },
            {
                "title": "Missing",
                "file_path": os.path.join(album_dir(music_dir), "02 - Missing.flac"),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    statuses = {track.title: track.lyrics_status for track in tracks}
    assert statuses["Interlude (Instrumental)"] == "instrumental"
    assert statuses["Missing"] == "not_found"

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed_partial"

    payload = notifier.calls[0]["payload"]
    assert payload["instrumental_tracks"] == 1
    assert payload["not_found_tracks"] == 1


@pytest.mark.asyncio
async def test_instrumental_counts_as_success_in_aggregation(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """A translated track plus an instrumental track finalize as ``completed``."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC), "Interlude (Instrumental)": None}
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
                "title": "Interlude (Instrumental)",
                "file_path": os.path.join(
                    album_dir(music_dir), "02 - Interlude (Instrumental).flac"
                ),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    request = await fetch_request(session_factory, request_id)
    assert request is not None
    assert request.status == "completed"

    payload = notifier.calls[0]["payload"]
    assert payload["translated_tracks"] == 1
    assert payload["instrumental_tracks"] == 1
    assert (
        payload["translated_tracks"]
        + payload["not_found_tracks"]
        + payload["failed_tracks"]
        + payload["instrumental_tracks"]
        == payload["total_tracks"]
    )


@pytest.mark.asyncio
async def test_retranslate_never_resets_instrumental(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
) -> None:
    """Selective and forced retranslate resets both leave ``instrumental`` untouched."""
    music_dir = str(tmp_path)
    failed_path = os.path.join(album_dir(music_dir), "02 - Airbag.ttml")
    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Interlude (Instrumental)",
                "file_path": os.path.join(
                    album_dir(music_dir), "01 - Interlude (Instrumental).flac"
                ),
                "lyrics_status": "instrumental",
                "lyrics_kind": None,
                "lyrics_file_path": None,
            },
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "02 - Airbag.flac"),
                "lyrics_status": "failed",
                "lyrics_kind": "synced",
                "lyrics_file_path": failed_path,
            },
        ],
    )

    async with session_factory() as session:
        reset = await reset_tracks_for_retranslate(session, request_id, force=False)
        await commit_lyrics_reset(session, reset)
    assert (reset.reprocessed, reset.skipped) == (1, 1)

    tracks = await fetch_tracks(session_factory, request_id)
    by_title = {track.title: track for track in tracks}
    interlude = by_title["Interlude (Instrumental)"]
    assert interlude.lyrics_status == "instrumental"
    airbag = by_title["Airbag"]
    assert airbag.lyrics_status == "pending"
    assert airbag.lyrics_kind is None
    assert airbag.lyrics_file_path is None

    # A forced reset still never touches instrumental tracks.
    async with session_factory() as session:
        reset = await reset_tracks_for_retranslate(session, request_id, force=True)
        await commit_lyrics_reset(session, reset)
    assert (reset.reprocessed, reset.skipped) == (1, 1)

    tracks = await fetch_tracks(session_factory, request_id)
    by_title = {track.title: track for track in tracks}
    assert by_title["Interlude (Instrumental)"].lyrics_status == "instrumental"
    assert by_title["Airbag"].lyrics_status == "pending"


@pytest.mark.asyncio
async def test_untranslated_write_embeds_cjk_romanization(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """Translation disabled: the original LRC carries ``Original (Romaji)``."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
        translation_enabled=False,
        cjk_romanize=True,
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
    assert track.lyrics_status == "untranslated"
    assert track.lyrics_kind == "synced"
    assert track.lyrics_file_path is not None
    assert read(track.lyrics_file_path) == _LRC_JA_ROMANIZED
    assert translator.synced_calls == []


@pytest.mark.asyncio
async def test_translation_failure_writes_romanized_original(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """A ``TranslationError`` fallback original is romanized before the write."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    translator = FakeTranslator(raise_error=True)
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
        cjk_romanize=True,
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
    assert track.lyrics_status == "failed"
    assert read(track.lyrics_file_path) == _LRC_JA_ROMANIZED


@pytest.mark.asyncio
async def test_budget_exhaustion_writes_romanized_original(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """The exhausted-budget fallback original is romanized too.

    Two CJK tracks share a single LLM call: the track that loses the race is
    marked ``failed`` and keeps its romanized original on disk.
    """
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(
        results_by_title={"Airbag": synced(LRC_JA), "Submarine": synced(LRC_JA)}
    )
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
        max_llm_calls=1,
        cjk_romanize=True,
    )

    request_id = await create_request_with_tracks(
        session_factory,
        tracks=[
            {
                "title": "Airbag",
                "file_path": os.path.join(album_dir(music_dir), "01 - Airbag.flac"),
            },
            {
                "title": "Submarine",
                "file_path": os.path.join(album_dir(music_dir), "02 - Submarine.flac"),
            },
        ],
    )

    await service.process_album_lyrics(request_id)

    tracks = await fetch_tracks(session_factory, request_id)
    statuses = sorted(track.lyrics_status for track in tracks)
    assert statuses == ["failed", "translated"]
    assert len(translator.synced_calls) == 1
    failed = next(track for track in tracks if track.lyrics_status == "failed")
    assert read(failed.lyrics_file_path) == _LRC_JA_ROMANIZED


@pytest.mark.asyncio
async def test_same_language_skip_writes_romanized_original(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The same-language skip writes the romanized original with no LLM call."""
    music_dir = str(tmp_path)
    monkeypatch.setattr("app.lyrics.track_lyrics.detect_language", lambda _text: "ja")
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
        target_language="ja",
        cjk_romanize=True,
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
    assert track.lyrics_status == "translated"
    assert track.source_language == "ja"
    assert read(track.lyrics_file_path) == _LRC_JA_ROMANIZED
    assert translator.synced_calls == []


@pytest.mark.asyncio
async def test_plain_untranslated_write_embeds_cjk_romanization(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """Plain ``.txt`` fallback lines are romanized, blank lines preserved."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Karma Police": plain(_PLAIN_JA)})
    translator = FakeTranslator()
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
        translation_enabled=False,
        cjk_romanize=True,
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
    assert track.lyrics_kind == "plain"
    assert read(track.lyrics_file_path) == _PLAIN_JA_ROMANIZED
    assert translator.plain_calls == []


@pytest.mark.asyncio
async def test_mixed_scripts_romanize_cjk_lines_only(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """K-pop / J-pop style lyrics: English chorus lines stay untouched."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(_LRC_JA_MIXED)})
    service = make_service(
        session_factory,
        provider=provider,
        notifier=FakeNotifier(),
        translation_enabled=False,
        cjk_romanize=True,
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
    content = read(tracks[0].lyrics_file_path)
    assert content == _LRC_JA_MIXED_ROMANIZED
    assert f"[00:20.00] {_CHORUS}\n" in content


@pytest.mark.asyncio
async def test_translated_output_is_never_romanized(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``translated`` output is written verbatim — the romanizer is never called."""

    def _forbidden(_text: str, _script: str) -> str:
        raise AssertionError("translated output must never be romanized")

    monkeypatch.setattr(romanizer, "romanize", _forbidden)
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    translator = FakeTranslator(synced_output=LRC_JA)
    service = make_service(
        session_factory,
        provider=provider,
        translator=translator,
        notifier=FakeNotifier(),
        cjk_romanize=True,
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
    assert track.lyrics_status == "translated"
    assert read(track.lyrics_file_path) == LRC_JA
    assert len(translator.synced_calls) == 1


@pytest.mark.asyncio
async def test_romanization_disabled_keeps_original_lines(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """``LYRICS_CJK_ROMANIZE=false``: the original lyrics are written as-is."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    service = make_service(
        session_factory,
        provider=provider,
        notifier=FakeNotifier(),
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
    assert read(tracks[0].lyrics_file_path) == LRC_JA


@pytest.mark.asyncio
async def test_romanization_failure_leaves_lines_unromanized(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failing backend leaves the lines as-is; the track still succeeds."""
    monkeypatch.setattr(romanizer, "romanize", lambda _text, _script: None)
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    service = make_service(
        session_factory,
        provider=provider,
        notifier=FakeNotifier(),
        translation_enabled=False,
        cjk_romanize=True,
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
    assert track.lyrics_status == "untranslated"
    assert read(track.lyrics_file_path) == LRC_JA


@pytest.mark.asyncio
async def test_romanization_creates_exactly_one_lyrics_file(
    session_factory: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    fake_romanization: None,
) -> None:
    """No sidecar transliteration file: the track keeps its single file."""
    music_dir = str(tmp_path)
    provider = FakeLyricsProvider(results_by_title={"Airbag": synced(LRC_JA)})
    service = make_service(
        session_factory,
        provider=provider,
        notifier=FakeNotifier(),
        translation_enabled=False,
        cjk_romanize=True,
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
    written = tracks[0].lyrics_file_path
    assert written is not None
    assert os.listdir(album_dir(music_dir)) == [os.path.basename(written)]
    assert written.endswith(".ttml")
