"""Async HTTP client for the Ownify backend REST API."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

import httpx


class BackendError(Exception):
    """Raised when the backend responds with an error or is unreachable.

    ``code`` with ``params`` is the backend's problem code, ``None`` when the
    answer has none; ``detail`` is English, for logs.
    """

    def __init__(
        self,
        status_code: int | None,
        detail: str,
        code: str | None = None,
        params: dict[str, Any] | None = None,
    ) -> None:
        self.status_code = status_code
        self.detail = detail
        self.code = code
        self.params = params or {}
        super().__init__(detail)


# an update waits at most this long for the user's language
LOCALE_TIMEOUT_SECONDS = 2.0
# and this long for the list of people
ACCESS_TIMEOUT_SECONDS = 3.0
# and a card this long for what the modules offer
OFFER_TIMEOUT_SECONDS = 2.0
# trying out every service; the slowest answers count
CHECKS_TIMEOUT_SECONDS = 60.0
# cutting an album of large files on a slow server
TRIM_TIMEOUT_SECONDS = 600.0


class BackendClient:
    """Thin `httpx.AsyncClient` wrapper carrying the internal auth header."""

    def __init__(
        self, base_url: str, internal_token: str, timeout: float = 10.0
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._internal_token = internal_token
        self._timeout = timeout
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self._base_url,
                headers={"X-Internal-Token": self._internal_token},
                timeout=self._timeout,
            )
        return self._client

    @staticmethod
    def _error(response: httpx.Response) -> BackendError:
        """The refusal of the backend with its problem code."""
        status = response.status_code
        try:
            payload = response.json()
        except ValueError:
            return BackendError(status, response.text or f"HTTP {status}")
        if not isinstance(payload, dict):
            return BackendError(status, str(payload))
        detail = payload.get("detail")
        code, params = payload.get("code"), payload.get("params")
        return BackendError(
            status,
            detail if isinstance(detail, str) else str(payload),
            code if isinstance(code, str) else None,
            params if isinstance(params, dict) else None,
        )

    async def call(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json: dict[str, Any] | None = None,
        content: bytes | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """One call of the internal API; an error status raises ``BackendError``.

        ``content`` is a body that is no JSON, a file for instance.
        ``timeout`` (seconds) replaces the client's own.
        """
        try:
            response = await self.client.request(
                method,
                path,
                params=params,
                json=json,
                content=content,
                timeout=httpx.USE_CLIENT_DEFAULT if timeout is None else timeout,
            )
        except httpx.HTTPError as exc:
            raise BackendError(None, str(exc)) from exc
        if response.status_code >= 400:
            raise self._error(response)
        if response.status_code == httpx.codes.NO_CONTENT:
            return {}
        try:
            payload = response.json()
        except ValueError as exc:
            raise BackendError(
                response.status_code, "Backend returned a non-JSON response"
            ) from exc
        return payload if isinstance(payload, dict) else {"data": payload}

    async def update_telegram_message(
        self,
        request_id: str,
        telegram_chat_id: int,
        telegram_message_id: int,
    ) -> dict[str, Any]:
        """PUT /api/v1/requests/{id}/telegram-message — re-register the card.

        Called after a send-fallback so subsequent notifications edit the
        new card instead of falling back again.
        """
        return await self.call(
            "PUT",
            f"/api/v1/requests/{path_segment(request_id)}/telegram-message",
            json={
                "telegram_chat_id": telegram_chat_id,
                "telegram_message_id": telegram_message_id,
            },
        )

    async def get_request(
        self, request_id: str, *, telegram_user_id: int
    ) -> dict[str, Any]:
        """GET /api/v1/requests/{id} — fetch a single request by id.

        `telegram_user_id` is the acting user; the backend returns 403 when
        they do not own the request.
        """
        return await self.call(
            "GET",
            f"/api/v1/requests/{path_segment(request_id)}",
            params={"telegram_user_id": telegram_user_id},
        )

    async def list_requests(
        self,
        telegram_user_id: int,
        limit: int = 10,
        offset: int = 0,
        query: str | None = None,
    ) -> dict[str, Any]:
        """GET /api/v1/requests — a page of the user's requests, newest first.

        ``query`` keeps the requests in which every word of it occurs.
        """
        params: dict[str, Any] = {
            "telegram_user_id": telegram_user_id,
            "limit": limit,
            "offset": offset,
        }
        if query:
            params["q"] = query
        return await self.call("GET", "/api/v1/requests", params=params)

    async def retry_request(
        self,
        request_id: str,
        *,
        telegram_user_id: int,
        telegram_chat_id: int | None = None,
        telegram_message_id: int | None = None,
    ) -> dict[str, Any]:
        """POST /api/v1/requests/{id}/retry — repeat a failed request.

        The chat and message are the card that shows the new attempt. The
        answer carries the id of the request that runs now; 409 when it did
        not fail or the same input is already under way.
        """
        return await self.call(
            "POST",
            f"/api/v1/requests/{path_segment(request_id)}/retry",
            json={
                "telegram_user_id": telegram_user_id,
                "telegram_chat_id": telegram_chat_id,
                "telegram_message_id": telegram_message_id,
            },
        )

    async def retranslate_request(
        self,
        request_id: str,
        *,
        telegram_user_id: int,
        force: bool = False,
        target_language: str | None = None,
    ) -> dict[str, Any]:
        """POST /api/v1/requests/{id}/retranslate — re-run the lyrics pipeline.

        `telegram_user_id` is the acting user (403 when they do not own the
        request). Without ``target_language`` their own setting applies.
        """
        body: dict[str, Any] = {"telegram_user_id": telegram_user_id, "force": force}
        if target_language is not None:
            body["target_language"] = target_language
        return await self.call(
            "POST",
            f"/api/v1/requests/{path_segment(request_id)}/retranslate",
            json=body,
        )

    async def retry_lyrics(
        self,
        request_id: str,
        track_number: int,
        *,
        telegram_user_id: int,
        replace_edited: bool = False,
    ) -> dict[str, Any]:
        """POST /api/v1/requests/{id}/tracks/{track}/retry-lyrics — one track.

        The body carries only the acting user (403 when they do not own the
        request), so the backend applies its defaults (selective reset); the
        rest of the album is left untouched. Lyrics a user corrected are
        replaced only with ``replace_edited`` (409 ``lyrics_edited``).
        """
        body: dict[str, Any] = {"telegram_user_id": telegram_user_id}
        if replace_edited:
            body["replace_edited"] = True
        return await self.call(
            "POST",
            f"/api/v1/requests/{path_segment(request_id)}/tracks/{path_segment(track_number)}/retry-lyrics",
            json=body,
        )

    async def get_lyrics_preview(
        self, request_id: str, track_number: int, *, telegram_user_id: int
    ) -> dict[str, Any]:
        """GET /api/v1/requests/{id}/tracks/{track}/lyrics — preview one track.

        The endpoint is keyed by the same human-facing track number as the
        retry call, so a preview needs no album-detail pre-fetch.
        `telegram_user_id` is the acting user (403 when they do not own the
        request).
        """
        return await self.call(
            "GET",
            f"/api/v1/requests/{path_segment(request_id)}/tracks/{path_segment(track_number)}/lyrics",
            params={"telegram_user_id": telegram_user_id},
        )

    async def get_settings(self, telegram_user_id: int) -> dict[str, Any]:
        """GET /api/v1/settings — the acting user's effective settings."""
        return await self.call(
            "GET",
            "/api/v1/settings",
            params={"telegram_user_id": telegram_user_id},
        )

    async def update_settings(
        self, telegram_user_id: int, changes: dict[str, Any]
    ) -> dict[str, Any]:
        """PATCH /api/v1/settings — change the acting user's settings.

        ``None`` values restore the server default. The backend answers 409
        for a setting it locks (the reason is the detail) and 422 for a value
        it does not allow.
        """
        return await self.call(
            "PATCH",
            "/api/v1/settings",
            json={"telegram_user_id": telegram_user_id, **changes},
        )

    async def report_language(
        self,
        telegram_user_id: int,
        language_code: str | None,
        *,
        name: str | None = None,
        username: str | None = None,
    ) -> str:
        """PUT /api/v1/users/{id}/locale — the language to answer this user in.

        Reports the ``language_code`` of Telegram; the backend knows whether
        the user chose another language. ``name`` and ``username`` are what
        others on this server see.
        """
        answer = await self.call(
            "PUT",
            f"/api/v1/users/{path_segment(telegram_user_id)}/locale",
            json={"language_code": language_code, "name": name, "username": username},
            timeout=LOCALE_TIMEOUT_SECONDS,
        )
        return str(answer.get("locale") or "")

    async def get_access(self) -> tuple[frozenset[int], frozenset[int]]:
        """GET /api/v1/access — everybody with access, and the administrators."""
        answer = await self.call(
            "GET", "/api/v1/access", timeout=ACCESS_TIMEOUT_SECONDS
        )
        return frozenset(answer["users"]), frozenset(answer["admins"])

    async def create_invitation(self, telegram_user_id: int) -> dict[str, Any]:
        """POST /api/v1/invitations — ``id``, ``token``, ``expires_at``."""
        return await self.call(
            "POST",
            "/api/v1/invitations",
            json={"telegram_user_id": telegram_user_id},
        )

    async def revoke_invitation(
        self, invitation_id: int | str, telegram_user_id: int
    ) -> None:
        """DELETE /api/v1/invitations/{id}; ``404`` when it is not open."""
        await self.call(
            "DELETE",
            f"/api/v1/invitations/{path_segment(invitation_id)}",
            params={"telegram_user_id": telegram_user_id},
        )

    async def create_device_code(self, telegram_user_id: int) -> dict[str, Any]:
        """POST /api/v1/devices/codes — ``code``, ``expires_at``."""
        return await self.call(
            "POST",
            "/api/v1/devices/codes",
            json={"telegram_user_id": telegram_user_id},
        )

    async def get_devices(self, telegram_user_id: int) -> list[dict[str, Any]]:
        """GET /api/v1/devices — where the person is signed in."""
        answer = await self.call(
            "GET",
            "/api/v1/devices",
            params={"telegram_user_id": telegram_user_id},
        )
        return list(answer["items"])

    async def end_device(self, device_id: str, telegram_user_id: int) -> None:
        """DELETE /api/v1/devices/{id}; ``404`` when it is signed out."""
        await self.call(
            "DELETE",
            f"/api/v1/devices/{path_segment(device_id)}",
            params={"telegram_user_id": telegram_user_id},
        )

    async def get_server_settings(self, telegram_user_id: int) -> dict[str, Any]:
        """GET /api/v1/server-settings — ``values``, ``defaults``, ``customized``."""
        return await self.call(
            "GET",
            "/api/v1/server-settings",
            params={"telegram_user_id": telegram_user_id},
        )

    async def update_server_settings(
        self, telegram_user_id: int, changes: Mapping[str, Any]
    ) -> dict[str, Any]:
        """PATCH /api/v1/server-settings; ``None`` restores the value of .env."""
        return await self.call(
            "PATCH",
            "/api/v1/server-settings",
            json={"telegram_user_id": telegram_user_id, "changes": dict(changes)},
        )

    async def report_bot(self, username: str) -> None:
        """PUT /api/v1/bot — the name links to this bot are made of."""
        await self.call("PUT", "/api/v1/bot", json={"username": username})

    async def get_queue(self, telegram_user_id: int, limit: int) -> dict[str, Any]:
        """GET /api/v1/queue — what is under way for everybody."""
        return await self.call(
            "GET",
            "/api/v1/queue",
            params={"telegram_user_id": telegram_user_id, "limit": limit},
        )

    async def get_shared(self, payload: str) -> dict[str, Any]:
        """GET /api/v1/shared/{payload} — what a shared link leads to."""
        return await self.call("GET", f"/api/v1/shared/{path_segment(payload)}")

    async def request_shared(
        self,
        payload: str,
        *,
        telegram_user_id: int,
        telegram_chat_id: int | None = None,
        telegram_message_id: int | None = None,
    ) -> dict[str, Any]:
        """POST /api/v1/shared/{payload}/request — ask for it once more."""
        return await self.call(
            "POST",
            f"/api/v1/shared/{path_segment(payload)}/request",
            json={
                "telegram_user_id": telegram_user_id,
                "telegram_chat_id": telegram_chat_id,
                "telegram_message_id": telegram_message_id,
            },
        )

    async def accept_invitation(
        self,
        token: str,
        telegram_user_id: int,
        *,
        name: str | None = None,
        username: str | None = None,
    ) -> bool:
        """POST /api/v1/invitations/accept; ``False``: they had access already."""
        answer = await self.call(
            "POST",
            "/api/v1/invitations/accept",
            json={
                "token": token,
                "telegram_user_id": telegram_user_id,
                "name": name,
                "username": username,
            },
        )
        return bool(answer.get("joined"))

    async def start_library_scan(self, telegram_user_id: int) -> dict[str, Any]:
        """POST /api/v1/library/scan — start a scan; ``409`` while one runs."""
        return await self.call(
            "POST",
            "/api/v1/library/scan",
            json={"telegram_user_id": telegram_user_id},
        )

    async def clear_cache(self, name: str, telegram_user_id: int) -> int:
        """DELETE /api/v1/caches/{name}: how many entries were forgotten."""
        answer = await self.call(
            "DELETE",
            f"/api/v1/caches/{path_segment(name)}",
            params={"telegram_user_id": telegram_user_id},
        )
        return int(answer.get("removed") or 0)

    async def preview_deletion(
        self, request_id: str, telegram_user_id: int
    ) -> dict[str, Any]:
        """GET /api/v1/requests/{id}/deletion — what deleting its files would do."""
        return await self.call(
            "GET",
            f"/api/v1/requests/{path_segment(request_id)}/deletion",
            params={"telegram_user_id": telegram_user_id},
        )

    async def delete_files(
        self, request_id: str, telegram_user_id: int
    ) -> dict[str, Any]:
        """DELETE /api/v1/requests/{id}/files — the request itself stays."""
        return await self.call(
            "DELETE",
            f"/api/v1/requests/{path_segment(request_id)}/files",
            params={"telegram_user_id": telegram_user_id},
        )

    async def trim_silence(
        self, request_id: str, telegram_user_id: int
    ) -> dict[str, Any]:
        """POST /api/v1/requests/{id}/silence — trim the tracks it was told of."""
        return await self.call(
            "POST",
            f"/api/v1/requests/{path_segment(request_id)}/silence",
            params={"telegram_user_id": telegram_user_id},
            timeout=TRIM_TIMEOUT_SECONDS,
        )

    async def leave_silence(self, request_id: str, telegram_user_id: int) -> None:
        """DELETE /api/v1/requests/{id}/silence — never offer it again."""
        await self.call(
            "DELETE",
            f"/api/v1/requests/{path_segment(request_id)}/silence",
            params={"telegram_user_id": telegram_user_id},
        )

    async def get_usage(self, telegram_user_id: int) -> dict[str, Any]:
        """GET /api/v1/usage — ``own``, and ``server`` for administrators."""
        return await self.call(
            "GET", "/api/v1/usage", params={"telegram_user_id": telegram_user_id}
        )

    async def run_checks(self, telegram_user_id: int) -> dict[str, Any]:
        """POST /api/v1/checks — look now what works; for administrators."""
        return await self.call(
            "POST",
            "/api/v1/checks",
            params={"telegram_user_id": telegram_user_id},
            timeout=CHECKS_TIMEOUT_SECONDS,
        )

    async def get_lyrics_coverage(self) -> dict[str, Any]:
        """GET /api/v1/reports/lyrics-coverage — tracks by their lyrics."""
        return await self.call("GET", "/api/v1/reports/lyrics-coverage")

    async def get_library_stats(self) -> dict[str, Any]:
        """GET /api/v1/stats — the library in numbers; ``None`` = not readable."""
        return await self.call("GET", "/api/v1/stats")

    async def get_artist(
        self,
        telegram_user_id: int,
        *,
        name: str | None = None,
        mbid: str | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        """GET /api/v1/artists — what is known about one artist.

        Named by exactly one of the keywords; ``state: "pending"`` means the
        backend is still reading and may be asked again.
        """
        named = {"name": name, "mbid": mbid, "request_id": request_id}
        return await self.call(
            "GET",
            "/api/v1/artists",
            params={
                "telegram_user_id": telegram_user_id,
                **{key: value for key, value in named.items() if value},
            },
        )

    async def list_remote_extensions(self, telegram_user_id: int) -> dict[str, Any]:
        """GET /api/v1/remote-extensions — the containers that answer.

        Their settings carry the user's values, their texts the user's language.
        """
        return await self.call(
            "GET",
            "/api/v1/remote-extensions",
            params={"telegram_user_id": telegram_user_id},
            timeout=OFFER_TIMEOUT_SECONDS,
        )

    async def update_remote_settings(
        self, telegram_user_id: int, name: str, values: dict[str, Any]
    ) -> dict[str, Any]:
        """PATCH /api/v1/remote-extensions/{name}/settings — ``None`` = default."""
        return await self.call(
            "PATCH",
            f"/api/v1/remote-extensions/{path_segment(name)}/settings",
            json={"telegram_user_id": telegram_user_id, "values": values},
        )

    async def start_remote_action(
        self, telegram_user_id: int, name: str, action: str, target: dict[str, Any]
    ) -> dict[str, Any]:
        """POST /api/v1/remote-extensions/{name}/actions/{action} — start a job."""
        return await self.call(
            "POST",
            f"/api/v1/remote-extensions/{path_segment(name)}"
            f"/actions/{path_segment(action)}",
            json={"telegram_user_id": telegram_user_id, "target": target},
        )

    async def aclose(self) -> None:
        """Close the underlying httpx client, if it was created."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()


def path_segment(value: object) -> str:
    """URL-quote one path segment (``/``, ``?``, ``.`` sequences stay inert).

    Defense in depth: handlers validate ids first, but nothing that reaches
    a backend URL — called with the internal token — may change its path.
    """
    return quote(str(value), safe="")
