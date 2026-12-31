"""Tests for the AudioService orchestration (all collaborators mocked)."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any

import pytest

from app.audio.audio_service import AudioService
from app.audio.ebur128 import LoudnessMeasurement
from app.audio.gapless import EdgeSilence
from app.audio.replaygain import AlbumGainValues, ReplayGainValues
from app.config import Settings


def _measurement(lufs: float = -14.0) -> LoudnessMeasurement:
    return LoudnessMeasurement(integrated_lufs=lufs, true_peak_dbfs=-1.0, lra=8.0)


@dataclass
class FakeTrack:
    id: int
    file_path: str | None
    duration: int | None = 180
    audio_analyzed_at: str | None = None
    track_number: int | None = None
    disc_number: int | None = None
    leading_silence_ms: int | None = None
    trailing_silence_ms: int | None = None


@dataclass
class FakeRequest:
    id: str
    tracks: list[FakeTrack] = field(default_factory=list)
    parent_request_id: str | None = None
    artist_name: str | None = None
    album_name: str | None = None
    source_type: str = "link"


class FakeRepository:
    def __init__(self, request: FakeRequest | None) -> None:
        self._request = request
        self.track_audio_calls: list[tuple[int, dict[str, Any]]] = []
        self.gapless_calls: list[tuple[str, int]] = []
        self.album_gain_calls: list[tuple[int, dict[str, Any]]] = []

    async def update_track_album_gain(
        self, session: Any, track_id: int, **kwargs: Any
    ) -> None:
        self.album_gain_calls.append((track_id, kwargs))

    async def get_request_with_tracks(self, session: Any, request_id: str) -> Any:
        return self._request

    async def update_track_audio(self, session: Any, track_id: int, **kwargs: Any):
        self.track_audio_calls.append((track_id, kwargs))
        return None

    async def update_request_gapless(
        self, session: Any, request_id: str, gapless_verified: int
    ):
        self.gapless_calls.append((request_id, gapless_verified))
        return None


class FakeAnalyzer:
    def __init__(self) -> None:
        self.track_calls: list[str] = []
        self.album_calls: list[list[str]] = []

    async def analyze_track(self, path: str) -> LoudnessMeasurement:
        self.track_calls.append(path)
        return _measurement()

    async def analyze_album(self, paths: list[str]) -> LoudnessMeasurement:
        self.album_calls.append(paths)
        return _measurement(-15.0)


class FakeTagger:
    def __init__(self) -> None:
        self.calls: list[tuple[str, ReplayGainValues]] = []
        self.album_calls: list[tuple[str, AlbumGainValues]] = []

    def write_tags(self, path: str, values: ReplayGainValues) -> None:
        self.calls.append((path, values))

    def write_album_tags(self, path: str, album: AlbumGainValues) -> None:
        self.album_calls.append((path, album))


class FakeGapless:
    def __init__(self) -> None:
        self.calls: list[tuple[str, float]] = []

    async def measure_edge_silence(
        self, path: str, duration_seconds: float
    ) -> EdgeSilence:
        self.calls.append((path, duration_seconds))
        return EdgeSilence(leading_ms=0, trailing_ms=0)


class FakeNavidrome:
    def __init__(self) -> None:
        self.scan_calls = 0

    async def soon(self) -> bool:
        self.scan_calls += 1
        return True


def _settings(**overrides: Any) -> Settings:
    return Settings(audio_concurrency=2, **overrides)


class FakeSession:
    async def __aenter__(self) -> FakeSession:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


class FakeSessionFactory:
    def __call__(self) -> FakeSession:
        return FakeSession()


def _service(
    repository: FakeRepository,
    analyzer: FakeAnalyzer,
    tagger: FakeTagger,
    gapless: FakeGapless,
    navidrome: FakeNavidrome,
    settings: Settings,
    covers: Any = None,
) -> AudioService:
    return AudioService(
        session_factory=FakeSessionFactory(),
        repository_module=repository,
        analyzer=analyzer,
        tagger=tagger,
        gapless=gapless,
        rescan=navidrome,
        settings=settings,
        covers=covers,
    )


def _tracks(count: int, analyzed: int = 0) -> list[FakeTrack]:
    return [
        FakeTrack(id=i + 1, file_path=f"/m/a/0{i + 1}.flac")
        for i in range(count - analyzed)
    ] + [
        FakeTrack(
            id=count - analyzed + i + 1,
            file_path=f"/m/a/0{count - analyzed + i + 1}.flac",
            audio_analyzed_at="2025-01-01T00:00:00+00:00",
        )
        for i in range(analyzed)
    ]


@pytest.mark.asyncio
async def test_happy_path_three_tracks() -> None:
    request = FakeRequest(id="r1", tracks=_tracks(3))
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("r1")

    assert len(analyzer.track_calls) == 3
    assert len(analyzer.album_calls) == 1
    assert len(analyzer.album_calls[0]) == 3
    assert len(tagger.calls) == 3
    assert len(repo.track_audio_calls) == 3
    assert all(kwargs["audio_analyzed_at"] for _, kwargs in repo.track_audio_calls)
    assert repo.gapless_calls == [("r1", 1)]
    assert navidrome.scan_calls == 1


@pytest.mark.asyncio
async def test_idempotency_only_pending_processed() -> None:
    request = FakeRequest(id="r1", tracks=_tracks(3, analyzed=2))
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("r1")

    assert len(analyzer.track_calls) == 1
    assert len(tagger.calls) == 1
    assert len(repo.track_audio_calls) == 1


@pytest.mark.asyncio
async def test_one_track_failure_others_complete() -> None:
    request = FakeRequest(id="r1", tracks=_tracks(3))
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()

    async def _fail(path: str) -> LoudnessMeasurement:
        analyzer.track_calls.append(path)
        if "02" in path:
            raise RuntimeError("boom")
        return _measurement()

    analyzer.analyze_track = _fail  # type: ignore[method-assign]
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("r1")

    assert len(analyzer.track_calls) == 3
    assert len(tagger.calls) == 2
    assert len(repo.track_audio_calls) == 2
    assert navidrome.scan_calls == 1


@pytest.mark.asyncio
async def test_disabled_no_collaborator_calls() -> None:
    request = FakeRequest(id="r1", tracks=_tracks(3))
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(
        repo,
        analyzer,
        tagger,
        gapless,
        navidrome,
        _settings(audio_polish_enabled=False),
    )

    await service.process_album_audio("r1")

    assert analyzer.track_calls == []
    assert tagger.calls == []
    assert gapless.calls == []
    assert repo.track_audio_calls == []
    assert navidrome.scan_calls == 0


@pytest.mark.asyncio
async def test_single_track_delegates_album_measurement() -> None:
    request = FakeRequest(id="r1", tracks=_tracks(1))
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("r1")

    assert analyzer.album_calls == []
    assert len(repo.track_audio_calls) == 1
    assert repo.gapless_calls == []


@pytest.mark.asyncio
async def test_silent_playlist_child_still_processed() -> None:
    request = FakeRequest(id="r1", tracks=_tracks(2), parent_request_id="parent")
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("r1")

    assert len(analyzer.track_calls) == 2
    assert len(repo.track_audio_calls) == 2
    assert navidrome.scan_calls == 1


@pytest.mark.asyncio
async def test_no_tracks_returns_silently() -> None:
    request = FakeRequest(id="r1", tracks=[])
    repo = FakeRepository(request)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("r1")

    assert analyzer.track_calls == []
    assert navidrome.scan_calls == 0


@pytest.mark.asyncio
async def test_request_not_found_never_raises() -> None:
    repo = FakeRepository(None)
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    gapless = FakeGapless()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, gapless, navidrome, _settings())

    await service.process_album_audio("missing")

    assert analyzer.track_calls == []


@pytest.mark.asyncio
async def test_measure_edges_fallback_when_duration_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When track row duration is None, _measure_edges probes via mutagen."""
    service = AudioService(
        session_factory=None,  # type: ignore[arg-type]
        repository_module=None,
        analyzer=None,  # type: ignore[arg-type]
        tagger=None,  # type: ignore[arg-type]
        gapless=None,  # type: ignore[arg-type]
        rescan=None,
        settings=Settings(audio_polish_enabled=True),
    )

    monkeypatch.setattr("app.audio.audio_service.read_exact_length", lambda path: 180.5)

    measured_duration: list[float] = []

    class FakeGapless:
        async def measure_edge_silence(self, path: str, duration: float) -> EdgeSilence:
            measured_duration.append(duration)
            return EdgeSilence(leading_ms=100, trailing_ms=200)

    service._gapless = FakeGapless()  # type: ignore[assignment]

    result = await service._measure_edges("/fake/track.flac", duration=None)

    assert result is not None
    assert result.leading_ms == 100
    assert result.trailing_ms == 200
    assert measured_duration == [180.5]


# ─── Whole-album pass on re-runs, album order, album-pass failure ────────────


def _numbered(track_id: int, number: int, disc: int | None = None, **kw: Any):
    return FakeTrack(
        id=track_id,
        file_path=f"/m/a/{disc or 1}-{number:02d}.flac",
        track_number=number,
        disc_number=disc,
        **kw,
    )


_DONE = "2025-01-01T00:00:00+00:00"


@pytest.mark.asyncio
async def test_rerun_for_one_track_measures_the_whole_album() -> None:
    tracks = [
        _numbered(
            1, 1, audio_analyzed_at=_DONE, leading_silence_ms=0, trailing_silence_ms=0
        ),
        _numbered(2, 2),
        _numbered(
            3, 3, audio_analyzed_at=_DONE, leading_silence_ms=0, trailing_silence_ms=0
        ),
    ]
    repo = FakeRepository(FakeRequest(id="r1", tracks=tracks))
    analyzer = FakeAnalyzer()
    tagger = FakeTagger()
    service = _service(
        repo, analyzer, tagger, FakeGapless(), FakeNavidrome(), _settings()
    )

    await service.process_album_audio("r1")

    assert analyzer.track_calls == ["/m/a/1-02.flac"]
    assert analyzer.album_calls == [
        ["/m/a/1-01.flac", "/m/a/1-02.flac", "/m/a/1-03.flac"]
    ]
    assert [track_id for track_id, _ in repo.track_audio_calls] == [2]
    # reference -18 LUFS vs the -15 LUFS album program
    assert repo.track_audio_calls[0][1]["rg_album_gain"] == pytest.approx(-3.0)
    assert [track_id for track_id, _ in repo.album_gain_calls] == [1, 3]
    assert all(
        kwargs["rg_album_gain"] == pytest.approx(-3.0)
        for _, kwargs in repo.album_gain_calls
    )
    assert [path for path, _ in tagger.album_calls] == [
        "/m/a/1-01.flac",
        "/m/a/1-03.flac",
    ]
    assert repo.gapless_calls == [("r1", 1)]


@pytest.mark.asyncio
async def test_album_pass_uses_disc_and_track_order() -> None:
    tracks = [
        _numbered(1, 2, disc=2),
        _numbered(2, 1, disc=2),
        _numbered(3, 2, disc=1),
        _numbered(4, 1, disc=1),
    ]
    repo = FakeRepository(FakeRequest(id="r1", tracks=tracks))
    analyzer = FakeAnalyzer()
    service = _service(
        repo, analyzer, FakeTagger(), FakeGapless(), FakeNavidrome(), _settings()
    )

    await service.process_album_audio("r1")

    assert analyzer.album_calls == [
        ["/m/a/1-01.flac", "/m/a/1-02.flac", "/m/a/2-01.flac", "/m/a/2-02.flac"]
    ]


@pytest.mark.asyncio
async def test_album_pass_failure_still_persists_track_values() -> None:
    repo = FakeRepository(FakeRequest(id="r1", tracks=_tracks(3)))
    analyzer = FakeAnalyzer()

    async def _fail_album(paths: list[str]) -> LoudnessMeasurement:
        analyzer.album_calls.append(paths)
        raise RuntimeError("ebur128 timeout")

    analyzer.analyze_album = _fail_album  # type: ignore[method-assign]
    tagger = FakeTagger()
    navidrome = FakeNavidrome()
    service = _service(repo, analyzer, tagger, FakeGapless(), navidrome, _settings())

    await service.process_album_audio("r1")

    assert len(repo.track_audio_calls) == 3
    for _, kwargs in repo.track_audio_calls:
        assert kwargs["audio_analyzed_at"]
        assert kwargs["rg_track_gain"] == pytest.approx(-4.0)
        assert kwargs["rg_album_gain"] is None
        assert kwargs["rg_album_peak"] is None
    assert all(values.album_gain_db is None for _, values in tagger.calls)
    assert repo.album_gain_calls == []
    assert repo.gapless_calls == [("r1", 1)]
    assert navidrome.scan_calls == 1


@pytest.mark.asyncio
async def test_album_pass_failure_on_rerun_keeps_earlier_album_gain() -> None:
    tracks = [_numbered(1, 1, audio_analyzed_at=_DONE), _numbered(2, 2)]
    repo = FakeRepository(FakeRequest(id="r1", tracks=tracks))
    analyzer = FakeAnalyzer()

    async def _fail_album(paths: list[str]) -> LoudnessMeasurement:
        raise RuntimeError("boom")

    analyzer.analyze_album = _fail_album  # type: ignore[method-assign]
    tagger = FakeTagger()
    service = _service(
        repo, analyzer, tagger, FakeGapless(), FakeNavidrome(), _settings()
    )

    await service.process_album_audio("r1")

    assert [track_id for track_id, _ in repo.track_audio_calls] == [2]
    assert repo.album_gain_calls == []
    assert tagger.album_calls == []


# ─── Per-request serialization ───────────────────────────────────────────────


class MarkingRepository(FakeRepository):
    """Serves several requests and marks tracks analyzed like the real DB."""

    def __init__(self, *requests: FakeRequest) -> None:
        super().__init__(None)
        self._requests = {request.id: request for request in requests}
        self._tracks = {
            track.id: track for request in requests for track in request.tracks
        }

    async def get_request_with_tracks(self, session: Any, request_id: str) -> Any:
        return self._requests.get(request_id)

    async def get_request(self, session: Any, request_id: str) -> Any:
        return self._requests.get(request_id)

    async def update_track_audio(self, session: Any, track_id: int, **kwargs: Any):
        await super().update_track_audio(session, track_id, **kwargs)
        self._tracks[track_id].audio_analyzed_at = kwargs["audio_analyzed_at"]


class GatedAnalyzer(FakeAnalyzer):
    """Blocks every track analysis until ``release`` is set."""

    def __init__(self) -> None:
        super().__init__()
        self.release = asyncio.Event()
        self.active = 0
        self.max_active = 0

    async def analyze_track(self, path: str) -> LoudnessMeasurement:
        self.track_calls.append(path)
        self.active += 1
        self.max_active = max(self.max_active, self.active)
        try:
            await self.release.wait()
        finally:
            self.active -= 1
        return _measurement()


async def _settle() -> None:
    for _ in range(20):
        await asyncio.sleep(0)


def _gated_service(repo: FakeRepository, analyzer: FakeAnalyzer) -> AudioService:
    return _service(
        repo, analyzer, FakeTagger(), FakeGapless(), FakeNavidrome(), _settings()
    )


@pytest.mark.asyncio
async def test_concurrent_runs_for_one_request_are_serialized() -> None:
    request = FakeRequest(id="r1", tracks=[FakeTrack(id=1, file_path="/m/a/01.flac")])
    repo = MarkingRepository(request)
    analyzer = GatedAnalyzer()
    service = _gated_service(repo, analyzer)

    first = asyncio.create_task(service.process_album_audio("r1"))
    second = asyncio.create_task(service.process_album_audio("r1"))
    await _settle()

    assert analyzer.track_calls == ["/m/a/01.flac"]

    analyzer.release.set()
    await asyncio.gather(first, second)

    # The waiting run re-read the tracks and found the work already done.
    assert analyzer.track_calls == ["/m/a/01.flac"]
    assert [track_id for track_id, _ in repo.track_audio_calls] == [1]
    assert analyzer.max_active == 1
    assert len(service._locks) == 0


@pytest.mark.asyncio
async def test_runs_for_different_requests_stay_parallel() -> None:
    first_request = FakeRequest(id="r1", tracks=[FakeTrack(1, "/m/a/01.flac")])
    second_request = FakeRequest(id="r2", tracks=[FakeTrack(2, "/m/b/01.flac")])
    repo = MarkingRepository(first_request, second_request)
    analyzer = GatedAnalyzer()
    service = _gated_service(repo, analyzer)

    tasks = [
        asyncio.create_task(service.process_album_audio(request_id))
        for request_id in ("r1", "r2")
    ]
    await _settle()

    assert analyzer.active == 2

    analyzer.release.set()
    await asyncio.gather(*tasks)
    assert len(service._locks) == 0


@pytest.mark.asyncio
async def test_backfill_and_request_task_do_not_overlap() -> None:
    request = FakeRequest(id="r1", tracks=[FakeTrack(1, "/m/a/01.flac")])
    repo = MarkingRepository(request)
    analyzer = GatedAnalyzer()
    service = _gated_service(repo, analyzer)

    backfill = asyncio.create_task(service.run_backfill(["r1"]))
    await _settle()
    request_task = asyncio.create_task(service.process_album_audio("r1"))
    await _settle()

    assert analyzer.max_active == 1
    analyzer.release.set()
    await asyncio.gather(backfill, request_task)
    assert analyzer.track_calls == ["/m/a/01.flac"]
    assert len(repo.track_audio_calls) == 1


@pytest.mark.asyncio
async def test_cancelled_waiter_releases_its_lock_entry() -> None:
    request = FakeRequest(id="r1", tracks=[FakeTrack(1, "/m/a/01.flac")])
    repo = MarkingRepository(request)
    analyzer = GatedAnalyzer()
    service = _gated_service(repo, analyzer)

    holder = asyncio.create_task(service.process_album_audio("r1"))
    await _settle()
    waiter = asyncio.create_task(service.process_album_audio("r1"))
    await _settle()

    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter

    analyzer.release.set()
    await holder
    assert len(service._locks) == 0


@pytest.mark.asyncio
async def test_cancelled_holder_lets_the_waiter_run() -> None:
    request = FakeRequest(id="r1", tracks=[FakeTrack(1, "/m/a/01.flac")])
    repo = MarkingRepository(request)
    analyzer = GatedAnalyzer()
    service = _gated_service(repo, analyzer)

    holder = asyncio.create_task(service.process_album_audio("r1"))
    await _settle()
    waiter = asyncio.create_task(service.process_album_audio("r1"))
    await _settle()

    holder.cancel()
    with pytest.raises(asyncio.CancelledError):
        await holder
    analyzer.release.set()
    await waiter

    assert len(analyzer.track_calls) == 2
    assert [track_id for track_id, _ in repo.track_audio_calls] == [1]
    assert len(service._locks) == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("source_type", ["link", "library"])
async def test_covers_go_into_the_tracks_of_this_run(source_type: str) -> None:
    class _Covers:
        embedded: list[str] = []

        def applies_to(self, source: str | None) -> bool:
            return source != "library"

        def embed(self, path: str) -> bool:
            self.embedded.append(path)
            return True

    covers = _Covers()
    covers.embedded = []
    request = FakeRequest(
        id="r1", tracks=_tracks(3, analyzed=1), source_type=source_type
    )
    service = _service(
        FakeRepository(request),
        FakeAnalyzer(),
        FakeTagger(),
        FakeGapless(),
        FakeNavidrome(),
        _settings(),
        covers,
    )

    await service.process_album_audio("r1")

    expected = ["/m/a/01.flac", "/m/a/02.flac"] if source_type == "link" else []
    assert covers.embedded == expected
