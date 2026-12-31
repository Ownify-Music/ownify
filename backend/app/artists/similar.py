"""Artists the same people listen to, from ListenBrainz.

The data set of ListenBrainz Labs carries a score; its name changes now and
then (``SIMILAR_ARTISTS_ALGORITHM``). When the Labs do not answer, the radio
of the main service names a few similar artists without one.
"""

from __future__ import annotations

import logging

from app.artists.open_api import OpenApi
from app.core.errors import ExternalServiceError

logger = logging.getLogger(__name__)

LABS = "https://labs.api.listenbrainz.org/similar-artists/json"
RADIO = "https://api.listenbrainz.org/1/lb-radio/artist/{mbid}"
MAX_SIMILAR = 20
# the Labs compute an answer nobody asked for lately, which takes a while
_LABS_TIMEOUT = 12.0


async def read_similar(api: OpenApi, mbid: str, algorithm: str) -> list[dict[str, str]]:
    """``[{"name", "mbid"}]``, the closest first.

    Raises:
        ExternalServiceError: neither service answered.
    """
    try:
        found = await api.get(
            LABS,
            {"artist_mbids": mbid, "algorithm": algorithm},
            attempts=1,
            timeout=_LABS_TIMEOUT,
        )
        if isinstance(found, list):
            return _unique(
                [(item.get("artist_mbid"), item.get("name")) for item in found], mbid
            )
        logger.info("similar artists: an unexpected answer, asking the radio")
    except ExternalServiceError as error:
        logger.info("similar artists: %s, asking the radio", error)
    radio = await api.get(
        RADIO.format(mbid=mbid),
        {
            "mode": "easy",
            "max_similar_artists": 10,
            "max_recordings_per_artist": 2,
            "pop_begin": 0,
            "pop_end": 100,
        },
    )
    recordings = [item for items in radio.values() for item in items]
    return _unique(
        [
            (item.get("similar_artist_mbid"), item.get("similar_artist_name"))
            for item in recordings
        ],
        mbid,
    )


def _unique(
    found: list[tuple[str | None, str | None]], own_mbid: str
) -> list[dict[str, str]]:
    names = {mbid: name for mbid, name in reversed(found) if mbid and name}
    names.pop(own_mbid, None)
    ordered = dict.fromkeys(mbid for mbid, _ in found if mbid in names)
    return [{"name": str(names[mbid]), "mbid": str(mbid)} for mbid in ordered][
        :MAX_SIMILAR
    ]
