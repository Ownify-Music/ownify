"""Asynchronous client for the Navidrome Subsonic API."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import secrets
from collections.abc import Mapping, Sequence
from typing import Any

import httpx

from app.core.errors import ExternalServiceError, OwnifyError

logger = logging.getLogger(__name__)


# Subsonic: the requested data was not found. Navidrome also answers an empty
# library with it, not with an empty index.
_NOT_FOUND = 70


def is_not_found(error: OwnifyError) -> bool:
    """Whether Navidrome answered that it has no such item."""
    details = error.details if isinstance(error.details, dict) else {}
    return details.get("subsonic_code") == _NOT_FOUND


class NavidromeClient:
    """Trigger music-library rescans and read catalog data over Subsonic."""

    SUBSONIC_API_VERSION = "1.16.1"
    CLIENT_NAME = "Ownify"

    _REQUEST_TIMEOUT = 10.0

    # Subsonic: 10 = required parameter missing, 40 = wrong username or password
    _BAD_LOGIN = frozenset({10, 40})

    def __init__(
        self,
        base_url: str,
        username: str,
        password: str,
        *,
        http_client: httpx.AsyncClient | None = None,
        scan_trigger_enabled: bool = True,
    ) -> None:
        """Initialize a client with Navidrome's URL and Subsonic credentials.

        Args:
            base_url: Service URL, e.g. ``http://navidrome:4533``.
            username: Subsonic account username.
            password: Subsonic account password (used for token auth).
            http_client: Shared HTTP client; one is created when omitted.
            scan_trigger_enabled: Master switch mirroring the
                ``NAVIDROME_SCAN_TRIGGER`` setting; when ``False`` the scan
                is skipped entirely.
        """
        clean_url = base_url.rstrip("/")
        if not clean_url.endswith("/navidrome"):
            self.base_url = f"{clean_url}/navidrome"
        else:
            self.base_url = clean_url
        self.username = username
        self.password = password
        self.scan_trigger_enabled = scan_trigger_enabled
        self._http_client = http_client or httpx.AsyncClient()
        self._owns_http_client = http_client is None

    async def __aenter__(self) -> NavidromeClient:
        """Return this client for async context-manager usage."""
        return self

    async def __aexit__(self, *args: object) -> None:
        """Close the HTTP client when it was created by this instance."""
        await self.close()

    async def close(self) -> None:
        """Close the internally owned HTTP client."""
        if self._owns_http_client:
            await self._http_client.aclose()
            self._owns_http_client = False

    async def check_login(self, attempts: int = 6, delay: float = 10.0) -> None:
        """Log once at startup whether Navidrome accepts the configured account.

        Navidrome creates no account by itself: the first visit to its web UI
        creates the admin, whose credentials go to ``backend/.env``. Until
        then the Mini App's library pages and rescans fail, so a missing or
        rejected account is reported with what to do. An unreachable
        Navidrome (still starting) is retried ``attempts`` times.
        """
        if not self.username or not self.password:
            logger.warning(
                "navidrome: NAVIDROME_USER / NAVIDROME_PASSWORD are empty — open "
                "Navidrome's web UI (/navidrome/), create the admin user and put "
                "its credentials into backend/.env"
            )
            return
        for attempt in range(attempts):
            try:
                await self._get_subsonic("ping")
            except ExternalServiceError as error:
                if (error.details or {}).get("subsonic_code") in self._BAD_LOGIN:
                    logger.warning(
                        "navidrome rejects NAVIDROME_USER / NAVIDROME_PASSWORD — "
                        "create that user in Navidrome's web UI (/navidrome/; "
                        "the first visit creates the admin) or fix backend/.env"
                    )
                    return
                if attempt + 1 == attempts:
                    logger.warning("navidrome: login not checked: %s", error)
                    return
                await asyncio.sleep(delay)
            else:
                logger.info("navidrome: login ok (user %s)", self.username)
                return

    async def accepts_login(self) -> bool | None:
        """Whether the configured account works; ``None``: no answer."""
        try:
            await self._get_subsonic("ping")
        except ExternalServiceError as error:
            code = (error.details or {}).get("subsonic_code")
            return False if code in self._BAD_LOGIN else None
        return True

    async def start_scan(self) -> bool:
        """Start a library scan via ``GET /rest/startScan.view``.

        Fire-and-forget by design: every failure mode is logged and reduced
        to a ``False`` return value instead of propagating an exception.

        Returns:
            ``True`` when Navidrome acknowledged the scan, otherwise ``False``.
        """
        if not self.scan_trigger_enabled:
            logger.info("navidrome scan trigger disabled; skipping rescan")
            return False
        if not self.username or not self.password:
            logger.warning("navidrome credentials incomplete; skipping rescan")
            return False

        try:
            response = await self._http_client.request(
                "GET",
                f"{self.base_url}/rest/startScan.view",
                params=self._auth_params(),
                timeout=self._REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as error:
            logger.warning(
                "navidrome startScan failed: HTTP %d (%s)",
                error.response.status_code,
                error.response.text[:200],
            )
            return False
        except (httpx.TimeoutException, httpx.RequestError) as error:
            logger.warning("navidrome startScan request failed: %s", error)
            return False
        except ValueError:
            logger.warning("navidrome startScan returned a non-JSON body")
            return False

        return self._evaluate_response(data)

    async def get_scan_status(self) -> dict[str, Any]:
        """Return the library scan status via ``GET /rest/getScanStatus.view``.

        Returns:
            ``{"scanning": bool, "count": int}`` — the known-track count.

        Raises:
            ExternalServiceError: when Navidrome is unreachable, returns a
                non-JSON body, or reports a failed Subsonic status.
        """
        data = await self._get_subsonic("getScanStatus")
        envelope = data.get("subsonic-response", {})
        scan_status = envelope.get("scanStatus")
        if not isinstance(scan_status, Mapping):
            raise ExternalServiceError("navidrome getScanStatus: malformed response")
        return {
            "scanning": bool(scan_status.get("scanning", False)),
            "count": int(scan_status.get("count", 0)),
        }

    async def last_scan(self) -> str | None:
        """When the library was scanned last, as Navidrome writes it.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic("getScanStatus")
        status = data["subsonic-response"].get("scanStatus")
        value = status.get("lastScan") if isinstance(status, Mapping) else None
        return str(value) if value else None

    async def get_playlist_songs(self, playlist_id: str) -> list[str]:
        """Return the song ids of a playlist in order.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status (code 70: there is no such playlist).
        """
        data = await self._get_subsonic("getPlaylist", {"id": playlist_id})
        playlist = data["subsonic-response"].get("playlist")
        if not isinstance(playlist, Mapping):
            raise ExternalServiceError("navidrome getPlaylist: malformed response")
        return [str(entry["id"]) for entry in playlist.get("entry") or []]

    async def create_playlist(self, name: str, song_ids: Sequence[str]) -> str:
        """Create a playlist of the configured account; its id.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._post_subsonic(
            "createPlaylist", {"name": name, "songId": list(song_ids)}
        )
        playlist = data["subsonic-response"].get("playlist")
        if not isinstance(playlist, Mapping) or not playlist.get("id"):
            raise ExternalServiceError("navidrome createPlaylist: malformed response")
        return str(playlist["id"])

    async def replace_playlist(self, playlist_id: str, song_ids: Sequence[str]) -> None:
        """Give a playlist other songs, in this order.

        Navidrome drops unknown ids and ignores an empty list, both without
        an error.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        await self._post_subsonic(
            "createPlaylist", {"playlistId": playlist_id, "songId": list(song_ids)}
        )

    async def update_playlist(
        self, playlist_id: str, *, comment: str, public: bool
    ) -> None:
        """Set a playlist's comment and who sees it.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        await self._post_subsonic(
            "updatePlaylist",
            {
                "playlistId": playlist_id,
                "comment": comment,
                "public": "true" if public else "false",
            },
        )

    async def get_artists(self) -> dict[str, Any]:
        """Return the raw artists index via ``GET /rest/getArtists.view``.

        The response is the untouched Subsonic ``artists`` block (the
        ``ignoredArticles`` wrapper plus the ``index`` list) — reshaping into
        DTOs belongs to the library domain, not to the transport client.

        Raises:
            ExternalServiceError: when Navidrome is unreachable, returns a
                non-JSON body, or reports a failed Subsonic status.
        """
        try:
            data = await self._get_subsonic("getArtists")
        except ExternalServiceError as error:
            if is_not_found(error):
                return {"index": []}
            raise
        envelope = data.get("subsonic-response", {})
        artists = envelope.get("artists")
        if not isinstance(artists, Mapping):
            raise ExternalServiceError("navidrome getArtists: malformed response")
        return dict(artists)

    async def get_artist(self, artist_id: str) -> dict[str, Any]:
        """Return one artist with their albums via ``GET /rest/getArtist.view``.

        Returns:
            The raw Subsonic ``artist`` block (metadata plus the ``album``
            list) — reshaping belongs to the library domain.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic("getArtist", {"id": artist_id})
        envelope = data.get("subsonic-response", {})
        artist = envelope.get("artist")
        if not isinstance(artist, Mapping):
            raise ExternalServiceError("navidrome getArtist: malformed response")
        return dict(artist)

    async def get_album_list(
        self, list_type: str, size: int, offset: int, genre: str | None = None
    ) -> dict[str, Any]:
        """Return a page of albums via ``GET /rest/getAlbumList2.view``.

        Args:
            list_type: One of ``newest|recent|frequent|random|alphabeticalByName``,
                or ``byGenre`` together with ``genre``.
            size: Page size (validated upstream by the library service).
            offset: Page offset.
            genre: The genre of a ``byGenre`` list.

        Returns:
            The raw Subsonic ``albumList2`` block (an ``album`` list).

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic(
            "getAlbumList2",
            {
                "type": list_type,
                "size": size,
                "offset": offset,
                **({"genre": genre} if genre else {}),
            },
        )
        envelope = data.get("subsonic-response", {})
        album_list = envelope.get("albumList2")
        if not isinstance(album_list, Mapping):
            raise ExternalServiceError("navidrome getAlbumList2: malformed response")
        return dict(album_list)

    async def get_genres(self) -> list[dict[str, Any]]:
        """Return the genres of the files via ``GET /rest/getGenres.view``.

        Returns:
            The raw Subsonic ``genre`` entries (``value``, ``songCount``,
            ``albumCount``); empty when no file has one.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic("getGenres")
        genres = data.get("subsonic-response", {}).get("genres")
        if not isinstance(genres, Mapping):
            raise ExternalServiceError("navidrome getGenres: malformed response")
        return [dict(item) for item in genres.get("genre") or []]

    async def get_album(self, album_id: str) -> dict[str, Any]:
        """Return one album with its songs via ``GET /rest/getAlbum.view``.

        Returns:
            The raw Subsonic ``album`` block (metadata plus the ``song``
            list) — reshaping belongs to the library domain.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic("getAlbum", {"id": album_id})
        envelope = data.get("subsonic-response", {})
        album = envelope.get("album")
        if not isinstance(album, Mapping):
            raise ExternalServiceError("navidrome getAlbum: malformed response")
        return dict(album)

    async def get_song(self, song_id: str) -> dict[str, Any]:
        """Return one song via ``GET /rest/getSong.view`` (the raw block).

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic("getSong", {"id": song_id})
        song = data.get("subsonic-response", {}).get("song")
        if not isinstance(song, Mapping):
            raise ExternalServiceError("navidrome getSong: malformed response")
        return dict(song)

    async def search3(self, query: str) -> dict[str, Any]:
        """Search artists, albums, and songs via ``GET /rest/search3.view``.

        Returns:
            The raw Subsonic ``searchResult3`` block (``artist``, ``album``,
            and ``song`` lists) — reshaping belongs to the library domain.

        Raises:
            ExternalServiceError: on transport failures or a failed Subsonic
                status.
        """
        data = await self._get_subsonic("search3", {"query": query})
        envelope = data.get("subsonic-response", {})
        result = envelope.get("searchResult3")
        if not isinstance(result, Mapping):
            raise ExternalServiceError("navidrome search3: malformed response")
        return dict(result)

    async def get_cover_art(self, art_id: str, size: int | None = None) -> bytes:
        """Return raw cover-art image bytes via ``GET /rest/getCoverArt.view``.

        Args:
            art_id: The Subsonic ``coverArt`` id of an artist, album, or song.
            size: Optional maximum edge length in pixels requested from
                Navidrome's scaler.

        Returns:
            The binary image body exactly as served (JPEG/PNG).

        Raises:
            ExternalServiceError: on transport failures, HTTP errors, or a
                JSON error body (Subsonic reports auth failures with a 200
                status and a JSON envelope instead of an image).
        """
        params = self._auth_params()
        params["id"] = art_id
        if size is not None:
            params["size"] = str(size)
        try:
            response = await self._http_client.request(
                "GET",
                f"{self.base_url}/rest/getCoverArt.view",
                params=params,
                timeout=self._REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as error:
            raise ExternalServiceError(
                f"navidrome getCoverArt failed: HTTP {error.response.status_code}",
                details={"status_code": error.response.status_code},
            ) from None
        except (httpx.TimeoutException, httpx.RequestError) as error:
            raise ExternalServiceError(
                f"navidrome getCoverArt request failed: {error}"
            ) from None

        content_type = response.headers.get("content-type", "")
        if content_type.startswith("application/json"):
            raise ExternalServiceError("navidrome getCoverArt: subsonic status failed")
        return response.content

    async def _get_subsonic(
        self, endpoint: str, params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Issue an authenticated Subsonic GET and return the parsed JSON.

        Args:
            endpoint: Subsonic endpoint name (without the ``.view`` suffix).
            params: Extra query parameters merged over the auth parameters.

        Raises:
            ExternalServiceError: on HTTP errors, timeouts, non-JSON bodies,
                or a ``"status": "failed"`` Subsonic envelope.
        """
        given = {key: str(value) for key, value in (params or {}).items()}
        return await self._call(
            "GET", endpoint, params={**self._auth_params(), **given}
        )

    async def _post_subsonic(
        self, endpoint: str, form: dict[str, str | list[str]]
    ) -> dict[str, Any]:
        """Like :meth:`_get_subsonic` with a form: a long list fits no address."""
        return await self._call("POST", endpoint, data={**self._auth_params(), **form})

    async def _call(self, method: str, endpoint: str, **request: Any) -> dict[str, Any]:
        try:
            response = await self._http_client.request(
                method,
                f"{self.base_url}/rest/{endpoint}.view",
                timeout=self._REQUEST_TIMEOUT,
                **request,
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as error:
            raise ExternalServiceError(
                f"navidrome {endpoint} failed: HTTP {error.response.status_code}"
            ) from None
        except (httpx.TimeoutException, httpx.RequestError) as error:
            raise ExternalServiceError(
                f"navidrome {endpoint} request failed: {error}"
            ) from None
        except ValueError:
            raise ExternalServiceError(
                f"navidrome {endpoint} returned a non-JSON body"
            ) from None

        envelope = data.get("subsonic-response") if isinstance(data, Mapping) else None
        if not isinstance(envelope, Mapping) or envelope.get("status") != "ok":
            error = envelope.get("error") if isinstance(envelope, Mapping) else None
            code = error.get("code") if isinstance(error, Mapping) else None
            message = error.get("message") if isinstance(error, Mapping) else None
            reason = f" (code {code}: {message})" if code is not None else ""
            raise ExternalServiceError(
                f"navidrome {endpoint}: subsonic status failed{reason}",
                details={"subsonic_code": code},
            )
        return data

    @staticmethod
    def _evaluate_response(data: Any) -> bool:
        """Inspect a Subsonic response envelope and log the scan outcome."""
        envelope = data.get("subsonic-response") if isinstance(data, Mapping) else None
        if not isinstance(envelope, Mapping):
            logger.warning("navidrome startScan response malformed: %r", data)
            return False

        if envelope.get("status") != "ok":
            error = (
                envelope.get("error")
                if isinstance(envelope.get("error"), Mapping)
                else None
            )
            logger.warning(
                "navidrome startScan rejected: status=%r error=%s",
                envelope.get("status"),
                error.get("message") if error else error,
            )
            return False

        scan_status = envelope.get("scanStatus")
        count = scan_status.get("count") if isinstance(scan_status, Mapping) else None
        logger.info("navidrome library scan started (known tracks=%s)", count)
        return True

    def _auth_params(self) -> dict[str, str]:
        """Build Subsonic auth parameters using salted MD5 token auth.

        The scheme follows the standard Subsonic authentication: the client
        sends ``u`` (user), ``t`` (hex MD5 of ``password + salt``), ``s``
        (random salt), plus the mandatory version/client/format fields.
        """
        salt = secrets.token_hex(12)
        token = hashlib.md5((self.password + salt).encode("utf-8")).hexdigest()
        return {
            "u": self.username,
            "t": token,
            "s": salt,
            "v": self.SUBSONIC_API_VERSION,
            "c": self.CLIENT_NAME,
            "f": "json",
        }
