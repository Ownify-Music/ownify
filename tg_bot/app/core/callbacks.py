"""Callback data of the core's buttons.

A button is often made in one feature and answered in another, and features
do not import each other, so the codecs of all of them are here. Every payload
stays within Telegram's 64-byte limit (bytes, not characters:
``CALLBACK_DATA_MAX_BYTES``). A decoder returns ``None`` for data of another
button and for data that is not whole.
"""

import re
from collections.abc import Mapping

from app.core.request_ids import REQUEST_ID_RE

_LANG_PREFIX = "lang:"
_SETTING_PREFIX = "set:"
_SERVER_PREFIX = "srv:"
_TRANSLATE_PREFIX = "tr:"
_RETRY_PREFIX = "retry:"
_HISTORY_PREFIX = "hist:"
_DELETION_PREFIX = "del:"
_SILENCE_PREFIX = "sil:"
_REPLACE_PREFIX = "relyr:"
_ARTIST_REQUEST_PREFIX = "art:r:"
_ARTIST_ID_PREFIX = "art:m:"
_ARTIST_NAME_PREFIX = "art:n:"
_SETTING_RE = re.compile(r"[a-z]{1,8}:[a-z0-9.\-]{1,16}")
_LANG_FORCE_PREFIX = "langf:"

CALLBACK_DATA_MAX_BYTES = 64

_LANG_CODE_RE = re.compile(r"[a-z]{2,5}", re.IGNORECASE)
_MBID_RE = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
_PAGE_RE = re.compile(r"p([1-9]\d{0,3})")
_DELETION_STEPS = {"a": "ask", "y": "delete", "n": "keep"}
_SILENCE_STEPS = {"t": "trim", "l": "leave"}


def request_id_after(data: str, prefix: str) -> str | None:
    """The request id of ``{prefix}{request_id}``."""
    if not data.startswith(prefix):
        return None
    request_id = data[len(prefix) :]
    return request_id if REQUEST_ID_RE.fullmatch(request_id) else None


def _encode_step(
    prefix: str, steps: Mapping[str, str], step: str, request_id: str
) -> str:
    """``{prefix}{letter}:{request_id}``: a step is known by its letter."""
    code = next(code for code, name in steps.items() if name == step)
    return f"{prefix}{code}:{request_id}"


def _decode_step(
    prefix: str, steps: Mapping[str, str], data: str
) -> tuple[str, str] | None:
    for code, step in steps.items():
        if request_id := request_id_after(data, f"{prefix}{code}:"):
            return step, request_id
    return None


def encode_lang_pick(request_id: str, lang: str) -> str:
    """Encode a language-picker button (`lang:{request_id}:{code}`)."""
    return f"{_LANG_PREFIX}{request_id}:{lang}"


def decode_lang_pick(data: str) -> tuple[str, str] | None:
    """Decode a language-picker button into `(request_id, language_code)`.

    Returns ``None`` for any other prefix, a malformed request id, or a
    language code that is not 2-5 letters.
    """
    if not data.startswith(_LANG_PREFIX):
        return None
    payload = data[len(_LANG_PREFIX) :]
    if ":" not in payload:
        return None
    request_id, code = payload.split(":", 1)
    if not REQUEST_ID_RE.fullmatch(request_id):
        return None
    if not _LANG_CODE_RE.fullmatch(code):
        return None
    return request_id, code


def encode_lang_page(request_id: str, page: int) -> str:
    """Encode a turn of the language picker (`lang:{request_id}:p2`)."""
    return f"{_LANG_PREFIX}{request_id}:p{page}"


def decode_lang_page(data: str) -> tuple[str, int] | None:
    """Decode `lang:{request_id}:p2` into ``(request_id, page)``."""
    request_id, _, page = data.removeprefix(_LANG_PREFIX).partition(":")
    found = _PAGE_RE.fullmatch(page)
    if not data.startswith(_LANG_PREFIX) or found is None:
        return None
    if not REQUEST_ID_RE.fullmatch(request_id):
        return None
    return request_id, int(found.group(1))


def encode_lang_force(request_id: str) -> str:
    """Encode the force-retranslate toggle (`langf:{request_id}`, 38 bytes)."""
    return f"{_LANG_FORCE_PREFIX}{request_id}"


def decode_lang_force(data: str) -> str | None:
    """Decode a `langf:{request_id}` toggle back into the request id."""
    return request_id_after(data, _LANG_FORCE_PREFIX)


def encode_setting(key: str, value: str) -> str:
    """Encode a `/settings` tap: `set:{key}:{value}` (``-`` = the default).

    Menus use the key ``menu`` (`set:menu:lang`). Keys and values are short
    ASCII tokens, so the data stays far below ``CALLBACK_DATA_MAX_BYTES``.
    """
    return f"{_SETTING_PREFIX}{key}:{value}"


def decode_setting(data: str) -> tuple[str, str] | None:
    """Decode `set:{key}:{value}` into ``(key, value)``; ``None`` when malformed."""
    if not data.startswith(_SETTING_PREFIX):
        return None
    return _key_and_value(data[len(_SETTING_PREFIX) :])


def encode_server(key: str, value: str) -> str:
    """Encode a tap on the settings of the server: `srv:{key}:{value}`."""
    return f"{_SERVER_PREFIX}{key}:{value}"


def decode_server(data: str) -> tuple[str, str] | None:
    """Decode `srv:{key}:{value}`; ``None`` when malformed."""
    if not data.startswith(_SERVER_PREFIX):
        return None
    return _key_and_value(data[len(_SERVER_PREFIX) :])


def _key_and_value(body: str) -> tuple[str, str] | None:
    if not _SETTING_RE.fullmatch(body):
        return None
    key, value = body.split(":", 1)
    return key, value


def encode_translate(request_id: str) -> str:
    """Encode a final card's `[ 🌐 Translate ]` button (`tr:{request_id}`)."""
    return f"{_TRANSLATE_PREFIX}{request_id}"


def decode_translate(data: str) -> str | None:
    """Decode `tr:{request_id}`; ``None`` when malformed."""
    return request_id_after(data, _TRANSLATE_PREFIX)


def encode_retry(request_id: str) -> str:
    """Encode a failed request's `[ 🔁 Retry ]` button (`retry:{request_id}`)."""
    return f"{_RETRY_PREFIX}{request_id}"


def decode_retry(data: str) -> str | None:
    """Decode `retry:{request_id}`; ``None`` when malformed."""
    return request_id_after(data, _RETRY_PREFIX)


def encode_deletion(step: str, request_id: str) -> str:
    """Encode a step of deleting: `ask` (`del:a:{request_id}`), `delete`, `keep`."""
    return _encode_step(_DELETION_PREFIX, _DELETION_STEPS, step, request_id)


def decode_deletion(data: str) -> tuple[str, str] | None:
    """Decode `del:a:{request_id}` into ``(step, request_id)``."""
    return _decode_step(_DELETION_PREFIX, _DELETION_STEPS, data)


def encode_silence(step: str, request_id: str) -> str:
    """Encode what to do with long silence: `trim` (`sil:t:{request_id}`), `leave`."""
    return _encode_step(_SILENCE_PREFIX, _SILENCE_STEPS, step, request_id)


def decode_silence(data: str) -> tuple[str, str] | None:
    """Decode `sil:t:{request_id}` into ``(step, request_id)``."""
    return _decode_step(_SILENCE_PREFIX, _SILENCE_STEPS, data)


def encode_replace_lyrics(request_id: str, track_number: int) -> str:
    """Encode "replace the corrected lyrics" (`relyr:{request_id}:{number}`)."""
    return f"{_REPLACE_PREFIX}{request_id}:{track_number}"


def decode_replace_lyrics(data: str) -> tuple[str, int] | None:
    """Decode `relyr:{request_id}:{number}`; ``None`` when malformed."""
    request_id, _, number = data.removeprefix(_REPLACE_PREFIX).partition(":")
    if not data.startswith(_REPLACE_PREFIX) or not REQUEST_ID_RE.fullmatch(request_id):
        return None
    if not re.fullmatch(r"[1-9][0-9]{0,3}", number):
        return None
    return request_id, int(number)


def encode_history_page(page: int) -> str:
    """Encode a page of `/history` (`hist:p2`)."""
    return f"{_HISTORY_PREFIX}p{page}"


def decode_history_page(data: str) -> int | None:
    """Decode `hist:p2`; ``None`` when malformed."""
    if not data.startswith(_HISTORY_PREFIX):
        return None
    found = _PAGE_RE.fullmatch(data[len(_HISTORY_PREFIX) :])
    return int(found.group(1)) if found else None


def encode_artist(
    *, request_id: str = "", mbid: str = "", name: str = ""
) -> str | None:
    """Encode a button that opens an artist card.

    The artist of a request (`art:r:{request_id}`), of an id (`art:m:{mbid}`,
    42 bytes) or, when nothing surer is known, of a name (`art:n:{name}`);
    ``None`` for a name that is too long.
    """
    if request_id:
        return f"{_ARTIST_REQUEST_PREFIX}{request_id}"
    if mbid:
        return f"{_ARTIST_ID_PREFIX}{mbid}"
    data = f"{_ARTIST_NAME_PREFIX}{name}"
    return data if name and len(data.encode()) <= CALLBACK_DATA_MAX_BYTES else None


def decode_artist(data: str) -> dict[str, str] | None:
    """Decode an artist button into the argument that names the artist."""
    if request_id := request_id_after(data, _ARTIST_REQUEST_PREFIX):
        return {"request_id": request_id}
    mbid = data.removeprefix(_ARTIST_ID_PREFIX)
    if mbid != data and _MBID_RE.fullmatch(mbid):
        return {"mbid": mbid}
    name = data.removeprefix(_ARTIST_NAME_PREFIX)
    if name not in (data, ""):
        return {"name": name}
    return None
