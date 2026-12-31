"""Unit tests for the Navidrome Subsonic client."""

from __future__ import annotations

import hashlib
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import httpx
import pytest

from app.core.errors import ExternalServiceError
from app.core.navidrome_client import NavidromeClient


@asynccontextmanager
async def _make_client(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    username: str = "admin",
    password: str = "secret",
    scan_trigger_enabled: bool = True,
    base_url: str = "http://navidrome:4533/",
) -> AsyncIterator[tuple[NavidromeClient, list[httpx.Request]]]:
    """Build a client wired to an in-memory transport that records requests."""
    seen: list[httpx.Request] = []

    def recording_handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(recording_handler)
    ) as http_client:
        client = NavidromeClient(
            base_url=base_url,
            username=username,
            password=password,
            http_client=http_client,
            scan_trigger_enabled=scan_trigger_enabled,
        )
        yield client, seen


def _ok(endpoint_key: str, payload: dict) -> dict:
    """Wrap a Subsonic payload into a successful envelope."""
    return {"subsonic-response": {"status": "ok", endpoint_key: payload}}


_OK_BODY = _ok("scanStatus", {"scanning": True, "count": 42})

_ERROR_BODY = {
    "subsonic-response": {
        "status": "failed",
        "version": "1.16.1",
        "error": {"code": 40, "message": "Wrong username or password"},
    }
}

_ARTISTS_BODY = _ok(
    "artists",
    {
        "ignoredArticles": "The ",
        "index": [
            {
                "name": "R",
                "artist": [
                    {"id": "54", "name": "Radiohead", "coverArt": "ar-54"},
                    {"id": "55", "name": "Rush"},
                ],
            }
        ],
    },
)

_ARTIST_BODY = _ok(
    "artist",
    {
        "id": "54",
        "name": "Radiohead",
        "albumCount": 1,
        "album": [
            {
                "id": "12",
                "name": "OK Computer",
                "artist": "Radiohead",
                "artistId": "54",
                "year": 1997,
                "songCount": 2,
                "duration": 258,
                "coverArt": "al-12",
                "genre": "Alternative Rock",
            }
        ],
    },
)

_ALBUM_LIST_BODY = _ok(
    "albumList2",
    {
        "album": [
            {
                "id": "12",
                "name": "OK Computer",
                "artist": "Radiohead",
                "artistId": "54",
                "year": 1997,
                "songCount": 12,
                "duration": 2580,
                "coverArt": "al-12",
                "genre": "Alternative Rock",
            }
        ]
    },
)

_ALBUM_BODY = _ok(
    "album",
    {
        "id": "12",
        "name": "OK Computer",
        "artist": "Radiohead",
        "artistId": "54",
        "year": 1997,
        "songCount": 2,
        "duration": 258,
        "coverArt": "al-12",
        "genre": "Alternative Rock",
        "song": [
            {
                "id": "101",
                "title": "Airbag",
                "track": 1,
                "duration": 284,
                "suffix": "flac",
                "bitRate": 983,
                "size": 35000000,
            },
            {
                "id": "102",
                "title": "No Surprises",
                "track": 8,
                "duration": 229,
                "suffix": "mp3",
                "bitRate": 320,
                "size": 9200000,
            },
        ],
    },
)

_SEARCH_BODY = _ok(
    "searchResult3",
    {
        "artist": [{"id": "54", "name": "Radiohead", "albumCount": 8}],
        "album": [{"id": "12", "name": "OK Computer", "artistId": "54"}],
        "song": [
            {
                "id": "101",
                "title": "Airbag",
                "artist": "Radiohead",
                "artistId": "54",
                "album": "OK Computer",
                "albumId": "12",
                "duration": 284,
            }
        ],
    },
)


@pytest.mark.asyncio
async def test_start_scan_success_builds_subsonic_url_and_auth() -> None:
    """A successful scan hits /navidrome/rest/startScan.view with full auth parameters."""

    async with _make_client(lambda request: httpx.Response(200, json=_OK_BODY)) as (
        client,
        seen,
    ):
        result = await client.start_scan()

    assert result is True
    assert len(seen) == 1
    request = seen[0]
    assert str(request.url.path) == "/navidrome/rest/startScan.view"

    params = dict(request.url.params)
    assert params["u"] == "admin"
    assert params["v"] == NavidromeClient.SUBSONIC_API_VERSION
    assert params["c"] == "Ownify"
    assert params["f"] == "json"
    assert params["s"] and params["t"]
    expected_token = hashlib.md5(("secret" + params["s"]).encode("utf-8")).hexdigest()
    assert params["t"] == expected_token


@pytest.mark.asyncio
async def test_start_scan_url_has_no_double_slash_from_trailing_base() -> None:
    """A trailing slash on the base URL must not produce a double slash."""

    async with _make_client(lambda request: httpx.Response(200, json=_OK_BODY)) as (
        client,
        seen,
    ):
        await client.start_scan()

    assert "//rest" not in str(seen[0].url)


@pytest.mark.asyncio
async def test_start_scan_tokens_rotate_between_calls() -> None:
    """Each call generates a fresh salt and matching token."""

    async with _make_client(lambda request: httpx.Response(200, json=_OK_BODY)) as (
        client,
        seen,
    ):
        await client.start_scan()
        await client.start_scan()

    first = dict(seen[0].url.params)
    second = dict(seen[1].url.params)
    assert first["s"] != second["s"]
    for request_params in (first, second):
        assert (
            request_params["t"]
            == hashlib.md5(("secret" + request_params["s"]).encode("utf-8")).hexdigest()
        )


@pytest.mark.asyncio
async def test_start_scan_skipped_when_trigger_disabled() -> None:
    """The master switch short-circuits before any HTTP traffic."""

    async with _make_client(
        lambda request: httpx.Response(200, json=_OK_BODY),
        scan_trigger_enabled=False,
    ) as (client, seen):
        result = await client.start_scan()

    assert result is False
    assert seen == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "credentials",
    [
        {"username": "", "password": ""},
        {"username": "admin", "password": ""},
        {"username": "", "password": "secret"},
    ],
)
async def test_start_scan_skipped_without_complete_credentials(
    credentials: dict[str, str],
) -> None:
    """Incomplete credentials skip the rescan instead of failing the pipeline."""

    async with _make_client(
        lambda request: httpx.Response(200, json=_OK_BODY),
        username=credentials["username"],
        password=credentials["password"],
    ) as (client, seen):
        result = await client.start_scan()

    assert result is False
    assert seen == []


@pytest.mark.asyncio
async def test_start_scan_rejected_by_subsonic_error_envelope() -> None:
    """A well-formed rejection is logged and surfaces as ``False``."""

    async with _make_client(lambda request: httpx.Response(200, json=_ERROR_BODY)) as (
        client,
        _,
    ):
        result = await client.start_scan()

    assert result is False


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [401, 403, 500])
async def test_start_scan_http_error_is_never_raised(status_code: int) -> None:
    """HTTP failures degrade to a ``False`` return value."""

    async with _make_client(
        lambda request: httpx.Response(status_code, text="denied")
    ) as (client, _):
        result = await client.start_scan()

    assert result is False


@pytest.mark.asyncio
async def test_start_scan_connect_error_is_never_raised() -> None:
    """Transport errors are absorbed and reported as ``False``."""

    def broken_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    async with _make_client(broken_handler) as (client, _):
        result = await client.start_scan()

    assert result is False


@pytest.mark.asyncio
async def test_start_scan_timeout_is_never_raised() -> None:
    """Timeouts are absorbed like any other transport failure."""

    def slow_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow")

    async with _make_client(slow_handler) as (client, _):
        result = await client.start_scan()

    assert result is False


@pytest.mark.asyncio
async def test_start_scan_non_json_body_is_never_raised() -> None:
    """Garbage payloads are treated as a failed scan attempt."""

    async with _make_client(
        lambda request: httpx.Response(200, text="<html>ok</html>")
    ) as (
        client,
        _,
    ):
        result = await client.start_scan()

    assert result is False


@pytest.mark.asyncio
async def test_get_scan_status_returns_counts() -> None:
    """The scan status is reduced to ``scanning`` + ``count``."""

    async with _make_client(lambda request: httpx.Response(200, json=_OK_BODY)) as (
        client,
        seen,
    ):
        status = await client.get_scan_status()

    assert status == {"scanning": True, "count": 42}
    assert str(seen[0].url.path) == "/navidrome/rest/getScanStatus.view"


@pytest.mark.asyncio
async def test_get_artists_returns_raw_index_block() -> None:
    """The artists index is returned untouched for the library domain."""

    async with _make_client(
        lambda request: httpx.Response(200, json=_ARTISTS_BODY)
    ) as (client, seen):
        artists = await client.get_artists()

    assert artists["index"][0]["name"] == "R"
    assert str(seen[0].url.path) == "/navidrome/rest/getArtists.view"


@pytest.mark.asyncio
async def test_get_artist_passes_id_and_returns_block() -> None:
    """``getArtist`` sends the id parameter and returns the artist block."""

    async with _make_client(lambda request: httpx.Response(200, json=_ARTIST_BODY)) as (
        client,
        seen,
    ):
        artist = await client.get_artist("54")

    assert artist["name"] == "Radiohead"
    assert dict(seen[0].url.params)["id"] == "54"
    assert str(seen[0].url.path) == "/navidrome/rest/getArtist.view"


@pytest.mark.asyncio
async def test_get_album_list_passes_type_size_offset() -> None:
    """``getAlbumList2`` forwards the pagination parameters verbatim."""

    async with _make_client(
        lambda request: httpx.Response(200, json=_ALBUM_LIST_BODY)
    ) as (client, seen):
        album_list = await client.get_album_list("newest", 30, 60)

    assert album_list["album"][0]["id"] == "12"
    params = dict(seen[0].url.params)
    assert params["type"] == "newest"
    assert params["size"] == "30"
    assert params["offset"] == "60"


@pytest.mark.asyncio
async def test_get_album_passes_id_and_returns_songs() -> None:
    """``getAlbum`` sends the id parameter and returns the album block."""

    async with _make_client(lambda request: httpx.Response(200, json=_ALBUM_BODY)) as (
        client,
        seen,
    ):
        album = await client.get_album("12")

    assert album["name"] == "OK Computer"
    assert len(album["song"]) == 2
    assert dict(seen[0].url.params)["id"] == "12"


@pytest.mark.asyncio
async def test_search3_passes_query_and_returns_results() -> None:
    """``search3`` forwards the query and returns the three result groups."""

    async with _make_client(lambda request: httpx.Response(200, json=_SEARCH_BODY)) as (
        client,
        seen,
    ):
        result = await client.search3("radiohead")

    assert result["artist"][0]["id"] == "54"
    assert dict(seen[0].url.params)["query"] == "radiohead"


@pytest.mark.asyncio
async def test_get_cover_art_returns_binary_bytes() -> None:
    """The cover-art endpoint returns the raw image body."""

    png_bytes = b"\x89PNG\r\n\x1a\nfake-image-data"

    async with _make_client(
        lambda request: httpx.Response(
            200, content=png_bytes, headers={"content-type": "image/png"}
        )
    ) as (client, seen):
        data = await client.get_cover_art("al-12", 300)

    assert data == png_bytes
    params = dict(seen[0].url.params)
    assert params["id"] == "al-12"
    assert params["size"] == "300"


@pytest.mark.asyncio
async def test_get_cover_art_without_size_omits_param() -> None:
    """A ``None`` size must not add the ``size`` query parameter."""

    async with _make_client(
        lambda request: httpx.Response(
            200, content=b"jpeg", headers={"content-type": "image/jpeg"}
        )
    ) as (client, seen):
        await client.get_cover_art("al-12", None)

    assert "size" not in dict(seen[0].url.params)


@pytest.mark.asyncio
async def test_get_cover_art_json_error_body_raises() -> None:
    """A JSON error envelope (auth failure) maps to ``ExternalServiceError``."""

    async with _make_client(
        lambda request: httpx.Response(
            200, json=_ERROR_BODY, headers={"content-type": "application/json"}
        )
    ) as (client, _):
        with pytest.raises(ExternalServiceError):
            await client.get_cover_art("al-12", None)


@pytest.mark.asyncio
async def test_get_cover_art_http_error_raises() -> None:
    """HTTP failures on the binary endpoint raise ``ExternalServiceError``."""

    async with _make_client(lambda request: httpx.Response(404, text="not found")) as (
        client,
        _,
    ):
        with pytest.raises(ExternalServiceError):
            await client.get_cover_art("missing", None)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method_name", "kwargs"),
    [
        ("get_artist", ("54",)),
        ("get_album_list", ("newest", 30, 0)),
        ("get_album", ("12",)),
        ("search3", ("radiohead",)),
    ],
)
async def test_read_methods_failed_status_raises(
    method_name: str, kwargs: tuple
) -> None:
    """A ``"status": "failed"`` envelope raises ``ExternalServiceError``."""

    async with _make_client(lambda request: httpx.Response(200, json=_ERROR_BODY)) as (
        client,
        _,
    ):
        with pytest.raises(ExternalServiceError):
            await getattr(client, method_name)(*kwargs)


@pytest.mark.asyncio
async def test_read_methods_transport_error_raises() -> None:
    """Transport failures on read methods raise ``ExternalServiceError``."""

    def broken_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused")

    async with _make_client(broken_handler) as (client, _):
        with pytest.raises(ExternalServiceError):
            await client.get_artists()


async def test_get_artists_treats_error_70_as_an_empty_library() -> None:
    body = {
        "subsonic-response": {
            "status": "failed",
            "error": {"code": 70, "message": "Library not found or empty"},
        }
    }
    async with _make_client(lambda _r: httpx.Response(200, json=body)) as (client, _):
        assert await client.get_artists() == {"index": []}


async def test_failed_status_names_the_subsonic_code() -> None:
    async with _make_client(lambda _r: httpx.Response(200, json=_ERROR_BODY)) as (
        client,
        _,
    ):
        with pytest.raises(ExternalServiceError) as raised:
            await client.get_artists()
    assert "code 40" in str(raised.value)
    assert raised.value.details["subsonic_code"] == 40


async def test_check_login_reports_a_rejected_account(caplog) -> None:
    async with _make_client(lambda _r: httpx.Response(200, json=_ERROR_BODY)) as (
        client,
        seen,
    ):
        await client.check_login(attempts=3, delay=0)
    assert len(seen) == 1
    assert "rejects NAVIDROME_USER" in caplog.text


async def test_check_login_reports_empty_credentials(caplog) -> None:
    async with _make_client(
        lambda _r: httpx.Response(200, json=_OK_BODY), username="", password=""
    ) as (client, seen):
        await client.check_login()
    assert seen == []
    assert "are empty" in caplog.text


async def test_check_login_retries_while_navidrome_starts(caplog) -> None:
    answers = iter([httpx.ConnectError("down"), None])

    def handler(request: httpx.Request) -> httpx.Response:
        error = next(answers)
        if error is not None:
            raise error
        return httpx.Response(200, json={"subsonic-response": {"status": "ok"}})

    caplog.set_level("INFO")
    async with _make_client(handler) as (client, seen):
        await client.check_login(attempts=3, delay=0)
    assert len(seen) == 2
    assert "login ok" in caplog.text


@pytest.mark.asyncio
async def test_genres_and_the_albums_of_one() -> None:
    def answer(request: httpx.Request) -> httpx.Response:
        name = request.url.path.rsplit("/", 1)[-1]
        body: dict[str, object] = {"status": "ok"}
        if name == "getGenres.view":
            body["genres"] = {"genre": [{"value": "R&B", "songCount": 2}]}
        else:
            body["albumList2"] = {"album": [{"id": "1"}]}
        return httpx.Response(200, json={"subsonic-response": body})

    async with _make_client(answer) as (client, seen):
        assert await client.get_genres() == [{"value": "R&B", "songCount": 2}]
        await client.get_album_list("byGenre", 10, 0, "R&B")
        await client.get_album_list("newest", 10, 0)

    assert seen[1].url.params["genre"] == "R&B"
    assert "genre" not in seen[2].url.params


@pytest.mark.asyncio
async def test_a_library_without_genres() -> None:
    body = {"subsonic-response": {"status": "ok", "genres": {}}}
    async with _make_client(lambda _: httpx.Response(200, json=body)) as (client, _):
        assert await client.get_genres() == []
