"""Takes the place of the library in the backend: asks the stand-in."""

import json
import os
from urllib.parse import urlencode
from urllib.request import ProxyHandler, build_opener

_open = build_opener(ProxyHandler({})).open


def search(
    search_term: str,
    providers: list[str],
    synced_only: bool = False,
    plain_only: bool = False,
    enhanced: bool = False,
) -> str | None:
    query = urlencode(
        {"term": search_term, "provider": providers[0], "plain": plain_only}
    )
    with _open(f"{os.environ['STAND_IN_URL']}/lyrics?{query}", timeout=60) as answer:
        return json.load(answer)["text"]
