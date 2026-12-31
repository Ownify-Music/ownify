"""Texts of `/cost`, `/doctor` and `/coverage`."""

from collections.abc import Iterable, Mapping
from typing import Any

from app.core.formatting import money, number, percent
from app.core.messages import check_name, esc, fit_message
from app.core.problems import problem_text
from app.core.texts import Html, t

_SEPARATOR = " · "
_PERIODS = ("today", "week", "month")
#: The most rows of a list; the first are those that used the most.
_ROWS = 5

_CHECK_EMOJI = {"ok": "✅", "off": "➖", "warning": "⚠️", "failed": "❌"}


# ─── /cost ────────────────────────────────────────────────────────────────────


def msg_cost(usage: Mapping[str, Any]) -> str:
    """The person's use; for administrators the server's before it."""
    server = usage.get("server")
    own = _periods(usage["own"])
    blocks = [f"💸 <b>{t('usage-title')}</b>"]
    if server is None:
        blocks.append(own)
        known = _has_cost(usage["own"])
    else:
        blocks += [f"<b>{t('usage-everyone')}</b>\n{_periods(server)}"]
        if server.get("budget_usd"):
            blocks.append(_budget(server))
        # of one person, their use is everybody's
        if len(server["people"]) > 1:
            blocks.append(f"{t('queue-own')}\n{own}")
            people = ((row["name"], row["use"]) for row in server["people"])
            blocks.append(_list("usage-by-person", people))
        for text_id, rows in (
            ("usage-by-module", server["extensions"]),
            ("usage-by-model", server["models"]),
        ):
            if rows:
                blocks.append(_list(text_id, ((r["name"], r["use"]) for r in rows)))
        known = _has_cost(server)
    if not known:
        blocks.append(f"<i>{t('usage-no-prices')}</i>")
    return fit_message("\n\n".join(blocks))


def _has_cost(use: Mapping[str, Any]) -> bool:
    """Whether the prices were set, or nothing was used that has a price."""
    month = use["month"]
    return month["cost_usd"] is not None or not month["calls"]


def _periods(use: Mapping[str, Any]) -> str:
    return "\n".join(
        f"{t(f'usage-{period}')}: {_use(use[period])}" for period in _PERIODS
    )


def _use(use: Mapping[str, Any]) -> str:
    facts = [] if use["cost_usd"] is None else [money(use["cost_usd"])]
    facts.append(t("usage-tokens", count=use["tokens"]))
    facts.append(t("usage-calls", count=use["calls"]))
    return _SEPARATOR.join(facts)


def _budget(server: Mapping[str, Any]) -> str:
    text = t(
        "usage-budget",
        spent=money(server.get("spent_today_usd") or 0),
        budget=money(server["budget_usd"]),
    )
    if server.get("paused"):
        return f"⚠️ {text}\n{t('problem-translation_paused')}"
    return text


def _list(text_id: str, rows: Iterable[tuple[str | None, Mapping[str, Any]]]) -> str:
    lines = [f"<b>{t(text_id)}</b>"]
    shown = list(rows)
    for name, use in shown[:_ROWS]:
        cost = (
            "" if use["cost_usd"] is None else f"{money(use['cost_usd'])}{_SEPARATOR}"
        )
        lines.append(
            f"{esc(name or '?')}: {cost}{t('usage-tokens', count=use['tokens'])}"
        )
    if len(shown) > _ROWS:
        lines.append(t("and-more", count=len(shown) - _ROWS))
    return "\n".join(lines)


# ─── /doctor ──────────────────────────────────────────────────────────────────


def msg_checks(checks: Mapping[str, Any]) -> str:
    """One row for each check; what is wrong says why."""
    problems = checks["problems"]
    lines = [
        f"🩺 <b>{t('checks-title')}</b>",
        t("checks-problems", count=problems) if problems else t("checks-all-good"),
        "",
        *(_check(item) for item in checks["items"]),
    ]
    return fit_message("\n".join(lines))


def _check(item: Mapping[str, Any]) -> str:
    state = item["state"]
    line = f"{_CHECK_EMOJI.get(state, '❔')} {check_name(item['name'], item)}"
    if state == "off":
        return f"{line} — {t('checks-off')}"
    if state == "ok":
        return line
    return f"{line} — {problem_text(item.get('code'), item.get('params'))}"


# ─── /coverage ────────────────────────────────────────────────────────────────


def msg_coverage(coverage: Mapping[str, Any]) -> str:
    """How many tracks have which lyrics, and who had them."""
    tracks = coverage["tracks"]
    if not tracks:
        return Html(f"{t('coverage-title')}\n{t('coverage-empty')}")
    lines = [t("coverage-title"), t("track-count", count=tracks), ""]
    for kind, emoji in (
        ("synced", "📝"),
        ("plain", "📄"),
        ("instrumental", "🎹"),
        ("missing", "🔍"),
        ("translated", "🌐"),
    ):
        lines.append(_share(f"{emoji} {t(f'coverage-{kind}')}", coverage[kind], tracks))
    providers = coverage["providers"]
    if providers:
        found = sum(row["tracks"] for row in providers)
        lines += ["", f"<b>{t('coverage-providers')}</b>"]
        lines += [_share(esc(x["label"]), x["tracks"], found) for x in providers]
    return Html("\n".join(lines))


def _share(name: str, count: int, of: int) -> str:
    return f"{name}: {number(count)}{_SEPARATOR}{percent(count / of)}"
