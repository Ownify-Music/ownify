"""An artist's biography: the introduction of their Wikipedia article.

MusicBrainz links an artist to Wikidata, Wikidata to the articles in every
language. The text is kept whole; clients shorten it.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.artists.open_api import OpenApi
from app.user_settings.locale import language_of

WIKIDATA = "https://www.wikidata.org/w/api.php"
WIKIPEDIA = "https://{language}.wikipedia.org/w/api.php"
LICENSE = "CC BY-SA 4.0"
FALLBACK = "en"


@dataclass(frozen=True)
class Biography:
    text: str
    url: str


def languages_for(locale: str) -> tuple[str, ...]:
    """The Wikipedias to look in: the reader's language, then English."""
    return tuple(dict.fromkeys((language_of(locale), FALLBACK)))


async def read_biography(
    api: OpenApi, wikidata_id: str, language: str
) -> Biography | None:
    """The introduction in one language, ``None`` when there is no article.

    Raises:
        ExternalServiceError: Wikidata or Wikipedia did not answer.
    """
    site = f"{language}wiki"
    entities = await api.get(
        WIKIDATA,
        {
            "action": "wbgetentities",
            "ids": wikidata_id,
            "props": "sitelinks",
            "sitefilter": site,
            "format": "json",
        },
    )
    entity = (entities.get("entities") or {}).get(wikidata_id) or {}
    title = ((entity.get("sitelinks") or {}).get(site) or {}).get("title")
    if not title:
        return None
    answer = await api.get(
        WIKIPEDIA.format(language=language),
        {
            "action": "query",
            "prop": "extracts|info",
            "exintro": 1,
            "explaintext": 1,
            "inprop": "url",
            "redirects": 1,
            "format": "json",
            "formatversion": 2,
            "titles": title,
        },
    )
    pages = (answer.get("query") or {}).get("pages") or [{}]
    text = str(pages[0].get("extract") or "").strip()
    url = str(pages[0].get("canonicalurl") or pages[0].get("fullurl") or "")
    return Biography(text, url) if text and url else None
