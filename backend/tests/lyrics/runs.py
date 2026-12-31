"""The pieces of a lyrics run: tracks, a provider, a model and a bot that are not real."""

from __future__ import annotations

import os
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tests.notification_contract import check_payload

import app.db.models  # noqa: F401
from app.core.errors import TranslationError
from app.db.models import Request, Track
from app.db.repository import (
    create_request,
    update_request_resolution,
)
from app.lyrics.llm_client import LlmBudget, LlmCallLimitError, TokenLimitError
from app.lyrics.lyrics_files import as_text
from app.lyrics.lyrics_provider import LyricsResult
from app.lyrics.lyrics_service import LyricsService

LRC = "[00:12.34] Hello world\n[00:20.00] Second line"
LRC_RU = "[00:12.34] Привет мир\n[00:20.00] Вторая строка"
PLAIN = "Hello world\nSecond line"
PLAIN_RU = "Привет мир\nВторая строка"
# CJK fixtures: kana, hangul and an English chorus line inside one album.
JA = "さようなら"
KO = "사랑해"
JA_READING = "Sayounara"
KO_READING = "Saranghae"
LRC_JA = f"[00:12.34] {JA}\n[00:20.00] {KO}"


def synced(text: str) -> LyricsResult:
    """Build a synced LyricsResult stub."""
    return LyricsResult(kind="synced", text=text, provider="test-provider")


def plain(text: str) -> LyricsResult:
    """Build a plain LyricsResult stub."""
    return LyricsResult(kind="plain", text=text, provider="test-provider")


class FakeLyricsProvider:
    """LyricsProvider stub returning canned results per track title."""

    def __init__(
        self, results_by_title: dict[str, LyricsResult | None] | None = None
    ) -> None:
        self.results_by_title = results_by_title or {}
        self.calls: list[tuple[str, str, str, Any]] = []
        self.sources: list[tuple[str, str] | None] = []

    async def get_best(
        self,
        artist: str,
        track: str,
        album: str,
        duration: Any,
        source: tuple[str, str] | None = None,
        **_options: Any,
    ) -> LyricsResult | None:
        self.calls.append((artist, track, album, duration))
        self.sources.append(source)
        return self.results_by_title.get(track)


class FakeTranslator:
    """LyricsTranslator stub recording calls and raising on demand.

    ``backfilled_count`` is the number of zip positions the stub reports as
    restored to the original text — it drives the quality-scoring tests.
    ``synced_output`` overrides the canned synced document (used to return a
    "translation" that still carries CJK text).
    """

    def __init__(
        self,
        *,
        raise_error: bool = False,
        backfilled_count: int = 0,
        synced_output: str | None = None,
    ) -> None:
        self.raise_error = raise_error
        self.backfilled_count = backfilled_count
        self.synced_output = synced_output
        self.synced_calls: list[tuple[str, str, str]] = []
        self.plain_calls: list[tuple[str, str, str]] = []
        self.romanize_calls: list[bool | None] = []

    @staticmethod
    def _spend(budget: LlmBudget | None) -> None:
        """Consume one call like the real LLM client does per HTTP attempt."""
        if budget is not None and budget.meter is not None and budget.meter.spent:
            raise TokenLimitError("tokens used up")
        if budget is not None and not budget.try_take():
            raise LlmCallLimitError("per-request LLM call budget exhausted")

    async def translate_synced_detailed(
        self,
        lrc_raw: str,
        target_language: str,
        mode: str,
        budget: LlmBudget | None = None,
        romanize: bool | None = None,
        **_options: Any,
    ) -> tuple[str, int]:
        self._spend(budget)
        self.romanize_calls.append(romanize)
        self.synced_calls.append((lrc_raw, target_language, mode))
        if self.raise_error:
            raise TranslationError("invalid output after retries")
        if self.synced_output is not None:
            return self.synced_output, self.backfilled_count
        return LRC_RU, self.backfilled_count

    async def translate_synced(
        self,
        lrc_raw: str,
        target_language: str,
        mode: str,
        budget: LlmBudget | None = None,
    ) -> str:
        document, _ = await self.translate_synced_detailed(
            lrc_raw, target_language, mode, budget
        )
        return document

    async def translate_plain(
        self,
        plain_text: str,
        target_language: str,
        mode: str,
        budget: LlmBudget | None = None,
        romanize: bool | None = None,
        **_options: Any,
    ) -> str:
        self._spend(budget)
        self.romanize_calls.append(romanize)
        self.plain_calls.append((plain_text, target_language, mode))
        if self.raise_error:
            raise TranslationError("collapsed line structure")
        return PLAIN_RU


class FakeNavidrome:
    """Navidrome stub recording rescans."""

    def __init__(self) -> None:
        self.scan_calls = 0

    async def soon(self) -> bool:
        self.scan_calls += 1
        return True


class FakeNotifier:
    """TgNotifier stub recording notification kwargs.

    ``calls`` collects ``lyrics_completed`` / ``lyrics_track_retried`` /
    ``request_failed`` envelopes; ``started_calls`` collects ``lyrics_started``
    envelopes separately so per-test assertions on the closing payload stay
    unambiguous. The per-track stub mirrors the real notifier's wire payload,
    including its always-true ``retranslate`` flag.
    """

    def __init__(self, check_contract: bool = True) -> None:
        self.calls: list[dict[str, Any]] = []
        self.started_calls: list[dict[str, Any]] = []
        self._check_contract = check_contract

    async def notify(
        self,
        *,
        telegram_user_id: int,
        notification_type: str,
        request_id: str,
        payload: dict[str, Any] | None = None,
    ) -> bool:
        if self._check_contract:
            check_payload(notification_type, payload)
        self.calls.append(
            {
                "telegram_user_id": telegram_user_id,
                "notification_type": notification_type,
                "request_id": request_id,
                "payload": payload,
            }
        )
        return True

    async def notify_lyrics_started(
        self,
        *,
        telegram_user_id: int,
        request_id: str,
        artist_name: str | None,
        album_name: str | None,
        total_tracks: int,
        telegram_chat_id: int | None = None,
        telegram_message_id: int | None = None,
        track_title: str | None = None,
    ) -> bool:
        self.started_calls.append(
            {
                "telegram_user_id": telegram_user_id,
                "notification_type": "lyrics_started",
                "request_id": request_id,
                "payload": {
                    "artist_name": artist_name,
                    "album_name": album_name,
                    "total_tracks": total_tracks,
                    "telegram_chat_id": telegram_chat_id,
                    "telegram_message_id": telegram_message_id,
                    **({"track_title": track_title} if track_title else {}),
                },
            }
        )
        return True

    async def notify_lyrics_track_retried(
        self,
        *,
        telegram_user_id: int,
        request_id: str,
        artist_name: str | None,
        album_name: str | None,
        track_number: int,
        track_title: str | None,
        lyrics_status: str,
        telegram_chat_id: int | None = None,
        telegram_message_id: int | None = None,
    ) -> bool:
        self.calls.append(
            {
                "telegram_user_id": telegram_user_id,
                "notification_type": "lyrics_track_retried",
                "request_id": request_id,
                "payload": {
                    "artist_name": artist_name,
                    "album_name": album_name,
                    "track_number": track_number,
                    "track_title": track_title,
                    "lyrics_status": lyrics_status,
                    "retranslate": True,
                    "telegram_chat_id": telegram_chat_id,
                    "telegram_message_id": telegram_message_id,
                },
            }
        )
        return True


def make_track(
    session: AsyncSession,
    request_id: str,
    *,
    title: str,
    track_number: int,
    file_path: str | None,
    lyrics_status: str = "pending",
    lyrics_kind: str | None = None,
    lyrics_file_path: str | None = None,
) -> Track:
    track = Track(
        request_id=request_id,
        title=title,
        artist_name="Radiohead",
        album_name="OK Computer",
        track_number=track_number,
        file_path=file_path,
        lyrics_status=lyrics_status,
        lyrics_kind=lyrics_kind,
        lyrics_file_path=lyrics_file_path,
    )
    session.add(track)
    return track


async def create_request_with_tracks(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    tracks: list[dict[str, Any]],
    telegram_chat_id: int | None = None,
    telegram_message_id: int | None = None,
) -> str:
    """Persist a resolved request plus ``tracks``; return the request id."""
    async with session_factory() as session:
        request = await create_request(
            session,
            42,
            "link",
            "https://music.example/album/x",
            telegram_chat_id=telegram_chat_id,
            telegram_message_id=telegram_message_id,
        )
        await update_request_resolution(session, request.id, "Radiohead", "OK Computer")
        for index, data in enumerate(tracks, start=1):
            make_track(
                session,
                request.id,
                title=data["title"],
                track_number=index,
                file_path=data.get("file_path"),
                lyrics_status=data.get("lyrics_status", "pending"),
                lyrics_kind=data.get("lyrics_kind"),
                lyrics_file_path=data.get("lyrics_file_path"),
            )
        await session.commit()
        request_id = request.id

    return request_id


def make_service(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    provider: FakeLyricsProvider | None = None,
    translator: FakeTranslator | None = None,
    navidrome: FakeNavidrome | None = None,
    notifier: FakeNotifier | None = None,
    **extra: Any,
) -> LyricsService:
    return LyricsService(
        session_factory=session_factory,
        lyrics_provider=provider or FakeLyricsProvider(),
        translator=translator or FakeTranslator(),
        rescan=navidrome,
        notifier=notifier,
        translation_enabled=extra.pop("translation_enabled", True),
        target_language=extra.pop("target_language", "ru"),
        mode="translated",
        concurrency=2,
        scan_trigger=True,
        max_llm_calls=extra.pop("max_llm_calls", 50),
        detect_language_enabled=extra.pop("detect_language_enabled", True),
        low_quality_ratio=extra.pop("low_quality_ratio", 0.3),
        cjk_romanize=extra.pop("cjk_romanize", False),
        **extra,
    )


async def fetch_tracks(
    session_factory: async_sessionmaker[AsyncSession], request_id: str
) -> list[Track]:
    async with session_factory() as session:
        rows = (
            (await session.execute(select(Track).where(Track.request_id == request_id)))
            .scalars()
            .all()
        )
        return list(rows)


async def fetch_request(
    session_factory: async_sessionmaker[AsyncSession], request_id: str
) -> Request | None:
    async with session_factory() as session:
        return await session.get(Request, request_id)


def album_dir(music_dir: str) -> str:
    """Build the per-test album directory path."""
    return os.path.join(music_dir, "Radiohead", "OK Computer")


def read(path: str) -> str:
    """What a lyrics file says, whatever its format."""
    with open(path, encoding="utf-8") as handle:
        content = handle.read()
    shown = as_text(content)
    return content if shown is content else shown.removesuffix("\n")
