"""How a call outside Telegram says whose it is.

A program sends its token as ``Authorization: Bearer``, a browser keeps it in
a cookie that no script can read. A page of somebody else can make a browser
send a call too, so one that changes something needs a header only a page of
this server can add.
"""

from __future__ import annotations

from urllib.parse import urlsplit

from fastapi import Request, Response, status

from app.core.problems import Problem, ProblemError

COOKIE = "ownify_session"
_COOKIE_PATH = "/api/v1/tma"
# browsers keep no cookie longer than 400 days
_COOKIE_SECONDS = 400 * 24 * 3600
OWN_PAGE_HEADER = "X-Ownify-App"
_READING = ("GET", "HEAD")


def token_of(request: Request) -> str | None:
    """The token of the call; ``None`` when it brings neither header nor cookie."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    # another scheme is meant for a proxy in front of this server
    if scheme.lower() == "bearer":
        return token.strip()
    cookie = request.cookies.get(COOKIE)
    if cookie is not None and request.method not in _READING:
        ensure_own_page(request)
    return cookie


def ensure_own_page(request: Request) -> None:
    """``403`` for a call another site made the browser send."""
    if (
        request.headers.get(OWN_PAGE_HEADER) != "1"
        or request.headers.get("sec-fetch-site", "same-origin") != "same-origin"
    ):
        raise ProblemError(
            status.HTTP_403_FORBIDDEN,
            Problem.FOREIGN_PAGE,
            "This call has to come from a page of Ownify",
        )


def client_address(request: Request) -> str | None:
    """The address of the client as the gateway saw it."""
    if "x-ownify-gateway" in request.headers and (
        address := request.headers.get("x-real-ip")
    ):
        return address[:64]
    return request.client.host if request.client else None


def is_secure(request: Request) -> bool:
    """Whether the cookie travels encrypted; ``400`` when it would not.

    What the browser itself calls the page counts; a proxy between them may
    say nothing. This computer needs no encryption to itself.
    """
    origin = urlsplit(request.headers.get("origin", ""))
    scheme = origin.scheme or request.headers.get("x-forwarded-proto", "http")
    if scheme == "https":
        return True
    host = origin.hostname or urlsplit(f"//{request.headers.get('host', '')}").hostname
    if host in ("localhost", "127.0.0.1", "::1") or (host or "").endswith(".localhost"):
        return False
    raise ProblemError(
        status.HTTP_400_BAD_REQUEST,
        Problem.INSECURE_ADDRESS,
        "A browser is signed in only by HTTPS or on this computer itself",
    )


def give_cookie(response: Response, token: str, *, secure: bool) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=_COOKIE_SECONDS,
        path=_COOKIE_PATH,
        secure=secure,
        httponly=True,
        samesite="strict",
    )


def take_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE, path=_COOKIE_PATH)
