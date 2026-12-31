"""One text of a catalog: its placeholders, plural forms, length and tags."""

from __future__ import annotations

import html
import re
from collections.abc import Iterable, Iterator

from catalog_files import Text
from fluent.syntax import ast

# stands in for a value whose length is not known
SAMPLE_LENGTH = 10
# … and for ``$count``, a number like "1,234"
COUNT_LENGTH = 5

PLURAL_FORMS = {"zero", "one", "two", "few", "many", "other"}
# the forms whole numbers need; "many" of es, fr, it, pt (millions) is left out
REQUIRED_FORMS: dict[str, set[str]] = {
    **dict.fromkeys(("ru", "uk", "pl"), {"one", "few", "many"}),
    "ar": PLURAL_FORMS,
    **dict.fromkeys(
        ("en", "es", "de", "fr", "pt-BR", "it", "tr", "hi"), {"one", "other"}
    ),
    **dict.fromkeys(("ja", "zh-Hans", "ko", "id", "vi"), {"other"}),
}

_TAG = re.compile(r"<(/?)([A-Za-z][\w-]*)[^>]*>")


def walk(node: object) -> Iterator[ast.BaseNode]:
    """``node`` and every node below it."""
    if isinstance(node, ast.BaseNode):
        yield node
        for value in vars(node).values():
            yield from walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from walk(item)


def placeholders(pattern: ast.Pattern) -> set[str]:
    return {n.id.name for n in walk(pattern) if isinstance(n, ast.VariableReference)}


def references(pattern: ast.Pattern) -> set[str]:
    return {n.id.name for n in walk(pattern) if isinstance(n, ast.MessageReference)}


def _variant_key(variant: ast.Variant) -> str:
    key = variant.key
    return key.name if isinstance(key, ast.Identifier) else key.value


def plural_problems(text: Text, locale: str) -> list[str]:
    """Plurals of a message that lack a form the language needs."""
    required = REQUIRED_FORMS.get(locale)
    if required is None:
        return [f"no plural forms known for {locale!r} (REQUIRED_FORMS)"]
    problems = []
    for node in walk(text.pattern):
        if not isinstance(node, ast.SelectExpression):
            continue
        keys = {_variant_key(variant) for variant in node.variants}
        if not keys & (PLURAL_FORMS - {"other"}):
            continue  # chosen by a word, not by a number
        missing = sorted(required - keys)
        if missing:
            problems.append(f"{text.id}: plural without {', '.join(missing)}")
    return problems


def variants_of(pattern: ast.Pattern, texts: dict[str, Text]) -> list[str]:
    """The renderings of a pattern that matter for length and markup.

    Each select contributes one rendering per variant while the others show
    their longest: enough to find the longest text and unclosed tags.
    """
    results = [""]
    for element in pattern.elements:
        options = _options(element, texts)
        longest = max(options, key=visible_length)
        base = max(results, key=visible_length)
        results = [r + longest for r in results] + [
            base + option for option in options if option != longest
        ]
    return results


def _options(element: ast.BaseNode, texts: dict[str, Text]) -> list[str]:
    if isinstance(element, ast.TextElement):
        return [element.value]
    expression = getattr(element, "expression", element)
    if isinstance(expression, ast.SelectExpression):
        return [
            option
            for variant in expression.variants
            for option in variants_of(variant.value, texts)
        ]
    if isinstance(expression, ast.StringLiteral):
        return [html.escape(expression.parse()["value"])]
    if isinstance(expression, ast.MessageReference):
        target = texts.get(expression.id.name)
        return variants_of(target.pattern, texts) if target else [""]
    if isinstance(expression, ast.Placeable):
        return _options(expression, texts)
    if isinstance(expression, ast.VariableReference) and expression.id.name == "count":
        return ["0" * COUNT_LENGTH]
    return ["x" * SAMPLE_LENGTH]


def visible_length(text: str) -> int:
    return len(html.unescape(_TAG.sub("", text)))


def tag_problem(rendering: str) -> str | None:
    """Why the tags of a rendering are not balanced."""
    open_tags: list[str] = []
    for closing, name in _TAG.findall(rendering):
        if not closing:
            open_tags.append(name)
        elif not open_tags or open_tags.pop() != name:
            return f"</{name}> closes nothing"
    return f"<{open_tags[-1]}> is not closed" if open_tags else None


def tags_of(renderings: Iterable[str]) -> set[str]:
    return {name for text in renderings for _closing, name in _TAG.findall(text)}
