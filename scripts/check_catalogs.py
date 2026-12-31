"""Checks of the interface texts: the Fluent catalogs of the bot and the Mini App.

Run from the repository root (needs ``fluent.syntax``, pinned in
``tg_bot/requirements.txt``)::

    python scripts/check_catalogs.py [--extensions FOLDER] [--strict]

``locales/<locale>/{common,bot,mini_app}.ftl`` hold the core's texts and
``extensions/<name>/locales/<locale>/`` those of a module; English is the
source. Prints one line per problem and exits with ``1`` when there is an
error. Checks:

* every file parses; an id is written once per language;
* ``languages.json`` and the folders name the same languages, and so does
  ``INTERFACE_LOCALES`` of the backend, whose image has no catalogs;
* a language has every id of English and no other, with the same placeholders
  and tags. A text a language lacks is a warning — an error for a language of
  tier 1 and, with ``--strict``, for all of them;
* a plural has the forms the language needs;
* only the bot's texts carry markup (``<b>``, ``<i>``, ``<code>``, closed);
  the Mini App's may mark parts with tags of their own;
* buttons, alerts, command descriptions and the bot's descriptions fit their
  limits (told by the end of the id, see ``LIMITS``);
* ids the code asks for exist, and every id is used: written in the code as a
  whole, or built from a prefix (``f"status-{status}"``); ``<id>-emoji`` is used
  with ``<id>``;
* ids of a module start with its name and are not the core's;
* every problem code of ``contracts/problems.json`` (of the core and of a module)
  has its text ``problem-<code>``, which uses only the params of the code.
"""

from __future__ import annotations

import argparse
import ast as python_ast
import json
import sys
from pathlib import Path

from catalog_files import (
    BOT,
    COMMON,
    MINI_APP,
    SOURCE,
    Owner,
    Problem,
    Text,
    find_owners,
    label_of,
    problem_codes,
    read_owner,
)
from catalog_patterns import (
    placeholders,
    plural_problems,
    references,
    tag_problem,
    tags_of,
    variants_of,
    visible_length,
)
from catalog_usage import usage_problems

BACKEND_LOCALES = "backend/app/user_settings/locale.py"

LIMITS = (
    ("-menu-button", 24),
    ("-button", 30),
    ("-command", 64),
    ("-alert", 200),
    ("bot-short-description", 120),
    ("bot-description", 512),
)
BOT_TAGS = {"b", "i", "code"}


def limit_of(message_id: str) -> int | None:
    return next((n for suffix, n in LIMITS if message_id.endswith(suffix)), None)


def markup_problems(text: Text, renderings: list[str]) -> list[str]:
    tags = tags_of(renderings)
    problems = []
    if text.file == COMMON and (tags or any("&" in r for r in renderings)):
        problems.append(f"{text.id}: common texts carry no markup and no '&'")
    if text.file == BOT and tags - BOT_TAGS:
        names = ", ".join(sorted(tags - BOT_TAGS))
        problems.append(f"{text.id}: tags the bot may not use: {names}")
    unbalanced = {p for p in map(tag_problem, renderings) if p}
    problems += [f"{text.id}: {reason}" for reason in sorted(unbalanced)]
    return problems


def message_problems(
    text: Text, locale: str, texts: dict[str, Text], source: Text | None
) -> list[str]:
    renderings = variants_of(text.pattern, texts)
    problems = plural_problems(text, locale) + markup_problems(text, renderings)
    limit = limit_of(text.id)
    length = max(map(visible_length, renderings))
    if limit is not None and length > limit:
        problems.append(f"{text.id}: {length} characters, at most {limit}")
    for name in sorted(references(text.pattern) - set(texts)):
        problems.append(f"{text.id}: refers to {name}, which does not exist")
    if source is not None and source is not text:
        problems += _source_problems(text, source, renderings, texts)
    return problems


def _source_problems(
    text: Text, source: Text, renderings: list[str], texts: dict[str, Text]
) -> list[str]:
    """How a translation differs from the English message."""
    problems = []
    if text.file != source.file:
        problems.append(f"{text.id}: belongs in {source.file}")
    mine, wanted = placeholders(text.pattern), placeholders(source.pattern)
    if mine != wanted:
        problems.append(
            f"{text.id}: placeholders {sorted(mine)}, English has {sorted(wanted)}"
        )
    if text.file == MINI_APP:
        source_tags = tags_of(variants_of(source.pattern, texts))
        if tags_of(renderings) != source_tags:
            problems.append(f"{text.id}: tags differ from English")
    return problems


def locale_problems(
    owner: Owner, core: Owner, locale: str, optional: bool
) -> list[Problem]:
    """Problems of one owner's catalog in one language."""
    texts = owner.texts.get(locale, {})
    english = owner.texts.get(SOURCE, {})
    visible = {**english, **texts}
    if owner.is_module:
        # the English text stands in where the language lacks one
        base = {**core.texts.get(SOURCE, {}), **core.texts.get(locale, {})}
        visible = {**base, **visible}
    problems = [
        Problem(text.path, message)
        for text in texts.values()
        for message in message_problems(text, locale, visible, english.get(text.id))
    ]
    problems += [
        Problem(text.path, f"{text.id}: English has no such text")
        for text in texts.values()
        if text.id not in english
    ]
    problems += [
        Problem(f"{text.path} [{locale}]", f"{text.id}: not translated", optional)
        for text in english.values()
        if text.id not in texts
    ]
    return problems


def language_problems(core: Owner, languages: list[dict]) -> list[Problem]:
    listed = [item["locale"] for item in languages]
    path = "locales/languages.json"
    problems = [
        Problem(path, f"{locale}: listed, but has no folder")
        for locale in listed
        if locale not in core.texts
    ]
    problems += [
        Problem(path, f"{locale}: has a folder, but is not listed")
        for locale in core.texts
        if locale not in listed
    ]
    for item in languages:
        if item.get("direction") not in ("ltr", "rtl") or not item.get("name"):
            problems.append(Problem(path, f"{item['locale']}: name, direction"))
    return problems


def backend_problems(root: Path, languages: list[dict]) -> list[Problem]:
    """``INTERFACE_LOCALES`` of the backend against ``languages.json``."""
    path = root / BACKEND_LOCALES
    try:
        tree = python_ast.parse(path.read_text(encoding="utf-8"))
    except OSError:
        return [Problem(BACKEND_LOCALES, "cannot be read")]
    for node in tree.body:
        if (
            isinstance(node, python_ast.AnnAssign)
            and isinstance(node.target, python_ast.Name)
            and node.target.id == "INTERFACE_LOCALES"
            and node.value is not None
        ):
            known = list(python_ast.literal_eval(node.value))
            listed = [item["locale"] for item in languages]
            if known == listed:
                return []
            return [
                Problem(
                    BACKEND_LOCALES,
                    f"INTERFACE_LOCALES {known}, languages.json has {listed}",
                )
            ]
    return [Problem(BACKEND_LOCALES, "INTERFACE_LOCALES is not there")]


def module_id_problems(owner: Owner, core: Owner) -> list[Problem]:
    core_ids = set(core.texts.get(SOURCE, {}))
    problems = []
    for text in owner.texts.get(SOURCE, {}).values():
        if text.id in core_ids:
            problems.append(Problem(text.path, f"{text.id}: is a text of the core"))
        elif not text.id.startswith(f"{owner.name}-"):
            problems.append(
                Problem(text.path, f"{text.id}: must start with '{owner.name}-'")
            )
    return problems


def problem_text_problems(owner: Owner, root: Path) -> list[Problem]:
    texts = owner.texts.get(SOURCE, {})
    label = label_of(owner.folder / SOURCE / COMMON, root)
    problems = []
    for name, params in problem_codes(owner, root).items():
        text = texts.get(name)
        if text is None or text.file != COMMON:
            problems.append(Problem(label, f"{name}: this problem code has no text"))
            continue
        extra = sorted(placeholders(text.pattern) - set(params))
        if extra:
            problems.append(
                Problem(text.path, f"{name}: the code has no params {extra}")
            )
    return problems


def check(
    root: Path, extensions: Path | None = None, strict: bool = False
) -> list[Problem]:
    owners = find_owners(root, extensions or root / "extensions")
    core = owners[0]
    problems = [problem for owner in owners for problem in read_owner(owner, root)]
    languages = json.loads((core.folder / "languages.json").read_text(encoding="utf-8"))
    problems += language_problems(core, languages)
    problems += backend_problems(root, languages)
    for owner in owners:
        if owner.is_module:
            problems += module_id_problems(owner, core)
        problems += problem_text_problems(owner, root)
        for item in languages:
            optional = item.get("tier") != 1 and not strict
            problems += locale_problems(owner, core, item["locale"], optional)
    return problems + usage_problems(owners, root)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the interface texts.")
    parser.add_argument("--extensions", type=Path, help="folder of the modules")
    parser.add_argument(
        "--strict", action="store_true", help="untranslated texts are errors"
    )
    args = parser.parse_args(argv)
    problems = check(Path.cwd(), args.extensions, args.strict)
    for problem in problems:
        print(str(problem).encode("ascii", "backslashreplace").decode())
    errors = sum(not problem.warning for problem in problems)
    print(f"text catalogs: {errors} error(s), {len(problems) - errors} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
