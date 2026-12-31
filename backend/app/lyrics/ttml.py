"""Synced lyrics as the player gets them: TTML in the way of Apple Music.

A line is a ``<p>`` with its beginning, its end and a key; words with times
of their own are ``<span>`` inside it. Translations and readings stand apart,
in the head, and name the key of their line::

    <iTunesMetadata xmlns="http://music.apple.com/lyric-ttml-internal">
      <translations><translation xml:lang="ru" type="subtitle">
        <text for="L1">…</text>

so a player knows what is sung and what only explains it. Files from
elsewhere are read as well, and changed without losing what only they have
(singers, parts, background vocals).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from xml.sax.saxutils import escape, quoteattr

from app.lyrics.lrc_shift import GRACE_MS
from app.lyrics.romanizer import detect_cjk_script
from app.lyrics.word_lines import Word, WordLine, parted, respread

_TT = "http://www.w3.org/ns/ttml"
_APPLE = "http://music.apple.com/lyric-ttml-internal"
_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
_UNKNOWN_LANGUAGE = "und"
_TRANSLATION, _READING = "translation", "transliteration"

# how long a line or a word lasts when nothing tells
_LAST_LINE_MS = 5000
_LAST_WORD_MS = 1000
# spans in spans: no song has more
_DEEPEST = 8

_ROOT_RE = re.compile(r"<(?:[\w.-]+:)?tt[\s>]")
_CLOCK_RE = re.compile(r"(?:(?:(\d{1,3}):)?(\d{1,3}):)?(\d{1,6})(?:[.,](\d{1,9}))?")
_OFFSET_RE = re.compile(r"(\d{1,9}(?:\.\d{1,9})?)(h|ms|m|s)")
_UNIT_MS = {"h": 3_600_000, "m": 60_000, "s": 1000, "ms": 1}
_SPACE_RE = re.compile(r"[ \t\r\n]+")
_NOT_XML_RE = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
_LANGUAGE_RE = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{1,8})*")

ET.register_namespace("", _TT)
ET.register_namespace("itunes", _APPLE)
ET.register_namespace("ttm", f"{_TT}#metadata")
ET.register_namespace("tts", f"{_TT}#styling")


@dataclass(frozen=True)
class Document:
    """The lines of a file in the order of singing."""

    lines: list[WordLine]
    # which ``<p>`` of the file each line is
    places: list[int]
    # without times it is a text like any other
    timed: bool
    language: str | None
    translation_language: str | None

    @property
    def bilingual(self) -> bool:
        """Whether lines have translations."""
        return any(line.translation for line in self.lines)

    @property
    def has_words(self) -> bool:
        """Whether words have times of their own."""
        return any(line.words for line in self.lines)


def is_ttml(content: str) -> bool:
    """Whether ``content`` begins like a TTML document."""
    beginning = content[:4096].lstrip("\ufeff \t\r\n")
    return beginning.startswith("<") and _ROOT_RE.search(beginning) is not None


# ─── Reading ──────────────────────────────────────────────────────────────────


class _Tree(ET.TreeBuilder):
    def doctype(self, *_: object) -> None:
        # entities are declared there; lyrics have none
        raise ValueError("a document type is not allowed")


def _tree(content: str) -> ET.Element:
    parser = ET.XMLParser(target=_Tree())
    try:
        parser.feed(content.removeprefix("\ufeff"))
        root = parser.close()
    except ET.ParseError as error:
        raise ValueError(f"not a TTML document: {error}") from error
    if _name(root) != "tt":
        raise ValueError("not a TTML document")
    return root


def parse_ttml(content: str) -> Document:
    """The lines of a document.

    Raises:
        ValueError: it is not TTML, or broken.
    """
    root = _tree(content)
    translations, translated_to = _entries(root, _TRANSLATION)
    readings, _ = _entries(root, _READING)
    lines = [
        (_line(p, translations, readings), place)
        for place, p in enumerate(_paragraphs(root))
    ]
    timed = [(line, place) for line, place in lines if line.time_ms >= 0]
    found = sorted(timed, key=lambda item: item[0].time_ms) if timed else lines
    return Document(
        [line for line, _ in found],
        [place for _, place in found],
        bool(timed),
        root.get(_LANG) or None,
        translated_to,
    )


def _name(element: ET.Element) -> str:
    return str(element.tag).rpartition("}")[2]


def _attribute(element: ET.Element, name: str) -> str | None:
    """An attribute, whatever its namespace: tools disagree about it."""
    for key, value in element.attrib.items():
        if key.rpartition("}")[2] == name:
            return value.strip()
    return None


def _paragraphs(root: ET.Element) -> list[ET.Element]:
    return [
        p
        for body in root
        if _name(body) == "body"
        for p in body.iter()
        if _name(p) == "p"
    ]


def _entries(root: ET.Element, kind: str) -> tuple[dict[str, str], str | None]:
    """What the first block of this kind says about the lines, by their keys."""
    block = _block(root, kind)
    if block is None:
        return {}, None
    entries: dict[str, str] = {}
    for text in block:
        key = _attribute(text, "for")
        if key:
            entries.setdefault(key, _tidy("".join(text.itertext())))
    return entries, block.get(_LANG) or None


def _block(root: ET.Element, kind: str) -> ET.Element | None:
    return next((block for block in root.iter() if _name(block) == kind), None)


def _tidy(text: str) -> str:
    return _SPACE_RE.sub(" ", text).strip(" ")


@dataclass(frozen=True)
class _Piece:
    text: str
    start_ms: int | None = None
    end_ms: int | None = None


def _line(
    p: ET.Element, translations: dict[str, str], readings: dict[str, str]
) -> WordLine:
    """A paragraph; its time is negative when it has none."""
    pieces = list(_pieces(p))
    start, end = _times(p)
    words = _words(pieces, end)
    if start is None:
        start = words[0].start_ms if words else -1
    key = _attribute(p, "key") or ""
    return WordLine(
        start,
        _tidy("".join(piece.text for piece in pieces)),
        words,
        translations.get(key) or _said_inside(p, "x-translation"),
        readings.get(key) or _said_inside(p, "x-roman"),
        end,
    )


def _is_aside(span: ET.Element) -> bool:
    return (_attribute(span, "role") or "").startswith(("x-translation", "x-roman"))


def _said_inside(p: ET.Element, role: str) -> str | None:
    """A translation or a reading some tools put into the line itself."""
    for span in p.iter():
        if (_attribute(span, "role") or "").startswith(role):
            return _tidy("".join(span.itertext())) or None
    return None


def _pieces(node: ET.Element, depth: int = 0) -> Iterator[_Piece]:
    """The text of a paragraph, cut where times begin and end."""
    yield _Piece(node.text or "")
    for child in node:
        name = _name(child)
        if name == "br":
            yield _Piece(" ")
        elif name == "span" and not _is_aside(child):
            start, end = _times(child)
            inner = any(_times(one)[0] is not None for one in child)
            if depth >= _DEEPEST or (start is not None and not inner):
                yield _Piece("".join(child.itertext()), start, end)
            else:
                yield from _pieces(child, depth + 1)
        yield _Piece(child.tail or "")


def _words(pieces: Sequence[_Piece], line_end: int | None) -> tuple[Word, ...]:
    """The timed pieces; what stands between them belongs to the one before."""
    timed: list[tuple[int, int | None, str]] = []
    before = ""
    for piece in pieces:
        text = _SPACE_RE.sub(" ", piece.text)
        if piece.start_ms is not None and text.strip():
            timed.append((piece.start_ms, piece.end_ms, before + text))
            before = ""
        elif timed:
            start, end, word = timed[-1]
            timed[-1] = (start, end, word + text)
        else:
            before += text
    words: list[Word] = []
    for index, (start, end, text) in enumerate(timed):
        if end is None:
            following = timed[index + 1][0] if index + 1 < len(timed) else line_end
            end = start + _LAST_WORD_MS if following is None else following
        if text.startswith(" ") and words and not words[-1].text.endswith(" "):
            words[-1] = Word(words[-1].start_ms, words[-1].end_ms, words[-1].text + " ")
        clean = _SPACE_RE.sub(" ", text).lstrip(" ")
        if index + 1 == len(timed):
            clean = clean.rstrip(" ")
        words.append(Word(start, max(start, end), clean))
    return tuple(words)


def _times(element: ET.Element) -> tuple[int | None, int | None]:
    start, end = _ms(element.get("begin")), _ms(element.get("end"))
    if start is not None and end is None:
        length = _ms(element.get("dur"))
        end = None if length is None else start + length
    return start, end


def _ms(value: str | None) -> int | None:
    """A time expression in milliseconds; ``None`` for frames and nonsense."""
    value = (value or "").strip()
    if match := _CLOCK_RE.fullmatch(value):
        hours, minutes, seconds, fraction = match.groups()
        whole = int(hours or 0) * 3600 + int(minutes or 0) * 60 + int(seconds)
        return whole * 1000 + round(
            int(fraction or 0) * 1000 / 10 ** len(fraction or "")
        )
    if match := _OFFSET_RE.fullmatch(value):
        return round(float(match[1]) * _UNIT_MS[match[2]])
    return None


# ─── Writing ──────────────────────────────────────────────────────────────────


def serialize_ttml(
    lines: Sequence[WordLine],
    *,
    language: str | None = None,
    translation_language: str | None = None,
    length_ms: int | None = None,
) -> str:
    """The document of these lines; ``length_ms`` is that of the song."""
    ends = _ends(lines, length_ms)
    keys = [f"L{number}" for number in range(1, len(lines) + 1)]
    # one line may have no kana: together they tell Japanese from Chinese
    signs = "\n".join(line.text for line in lines if line.reading)
    blocks = (
        _written_block(
            _TRANSLATION,
            _checked(translation_language) or _UNKNOWN_LANGUAGE,
            [(key, line.translation) for key, line in zip(keys, lines, strict=True)],
        ),
        _written_block(
            _READING,
            f"{detect_cjk_script(signs) or _UNKNOWN_LANGUAGE}-Latn",
            [(key, line.reading) for key, line in zip(keys, lines, strict=True)],
        ),
    )
    metadata = "".join(blocks)
    if metadata:
        metadata = (
            f"\n      <iTunesMetadata xmlns={quoteattr(_APPLE)}>{metadata}"
            "\n      </iTunesMetadata>\n    "
        )
    spoken = _checked(language)
    timing = "Word" if any(line.words for line in lines) else "Line"
    paragraphs = "".join(
        f"\n      <p begin={_time(line.time_ms)} end={_time(end)}"
        f" itunes:key={quoteattr(key)}>{_written_line(line)}</p>"
        for line, end, key in zip(lines, ends, keys, strict=True)
    )
    total = max([length_ms or 0, *ends])
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<tt xmlns={quoteattr(_TT)} xmlns:itunes={quoteattr(_APPLE)}"
        f' itunes:timing="{timing}"'
        + (f" xml:lang={quoteattr(spoken)}" if spoken else "")
        + f">\n  <head>\n    <metadata>{metadata}</metadata>\n  </head>\n"
        f"  <body dur={_time(total)}>\n    <div>{paragraphs}\n    </div>\n  </body>\n"
        "</tt>\n"
    )


def _checked(language: str | None) -> str | None:
    return language if language and _LANGUAGE_RE.fullmatch(language) else None


def _ends(lines: Sequence[WordLine], length_ms: int | None) -> list[int]:
    """When each line is over: with its last word, or when the next one begins."""
    ends: list[int] = []
    following: int | None = None
    for index in range(len(lines) - 1, -1, -1):
        line = lines[index]
        if index + 1 < len(lines) and lines[index + 1].time_ms > line.time_ms:
            following = lines[index + 1].time_ms
        last = following
        if last is None:
            known = length_ms is not None and length_ms > line.time_ms
            last = length_ms if known else line.time_ms + _LAST_LINE_MS
        if line.words:
            last = max(word.end_ms for word in line.words)
        elif line.end_ms is not None:
            last = min(last, line.end_ms)
        ends.append(max(line.time_ms, last))
    return ends[::-1]


def _written_block(
    kind: str, language: str, entries: Sequence[tuple[str, str | None]]
) -> str:
    texts = "".join(
        f"\n            <text for={quoteattr(key)}>{_text(text)}</text>"
        for key, text in entries
        if text
    )
    if not texts:
        return ""
    of_kind = ' type="subtitle"' if kind == _TRANSLATION else ""
    return (
        f"\n        <{kind}s>\n          <{kind} xml:lang={quoteattr(language)}"
        f"{of_kind}>{texts}\n          </{kind}>\n        </{kind}s>"
    )


def _written_line(line: WordLine) -> str:
    if not line.words:
        return _text(line.text)
    parts = []
    for word, start, end in _in_order(line.words, line.time_ms):
        text = word.text.strip()
        space = " " if word.text[-1:].isspace() else ""
        parts.append(
            f"<span begin={_time(start)} end={_time(end)}>{_text(text)}</span>{space}"
        )
    return "".join(parts).rstrip()


def _in_order(words: Sequence[Word], start_ms: int) -> Iterator[tuple[Word, int, int]]:
    """The words with times that never go backwards nor overlap."""
    at = start_ms
    for index, word in enumerate(words):
        at = max(at, word.start_ms)
        end = max(at, word.end_ms)
        if index + 1 < len(words):
            end = min(end, max(at, words[index + 1].start_ms))
        yield word, at, end


def _text(text: str) -> str:
    return escape(_NOT_XML_RE.sub("", " ".join(text.split())))


def _time(time_ms: int) -> str:
    return f'"{format_time(time_ms)}"'


def format_time(time_ms: int) -> str:
    """``mm:ss.mmm``, with hours in front when there are some."""
    seconds, millis = divmod(max(0, time_ms), 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    clock = f"{minutes:02d}:{seconds:02d}.{millis:03d}"
    return f"{hours:02d}:{clock}" if hours else clock


# ─── Changing ─────────────────────────────────────────────────────────────────


def _written(root: ET.Element) -> str:
    """The document of a changed tree, its metadata written as Apple does."""
    text = ET.tostring(root, encoding="unicode")
    text = re.sub(r"<(/?)itunes:", r"<\1", text)
    text = text.replace(
        "<iTunesMetadata", f"<iTunesMetadata xmlns={quoteattr(_APPLE)}", 1
    )
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{text.rstrip()}\n'


def shift_ttml(content: str, start_ms: int, length_ms: int | None = None) -> str:
    """The document for a song without its first ``start_ms``, ``length_ms`` long.

    Lines outside the song go; one that begins up to
    :data:`~app.lyrics.lrc_shift.GRACE_MS` before it moves to its beginning. A
    negative ``start_ms`` moves the lines back.

    Raises:
        ValueError: it is not TTML, or broken.
    """
    root = _tree(content)
    _drop_outside(root, start_ms, length_ms)
    for element in root.iter():
        for name in ("begin", "end"):
            time = _ms(element.get(name))
            if time is not None:
                time = max(0, time - start_ms)
                time = time if length_ms is None else min(time, length_ms)
                element.set(name, format_time(time))
        if _name(element) == "body" and element.get("dur"):
            if length_ms is None:
                del element.attrib["dur"]
            else:
                element.set("dur", format_time(length_ms))
    return _written(root)


def _drop_outside(root: ET.Element, start_ms: int, length_ms: int | None) -> None:
    """Remove the lines that are not heard any more, and what was said of them."""
    gone: set[str | None] = set()
    for parent in list(root.iter()):
        for p in [child for child in parent if _name(child) == "p"]:
            begin = _line(p, {}, {}).time_ms
            moved = begin - start_ms
            if begin >= 0 and (
                moved < -GRACE_MS or (length_ms is not None and moved >= length_ms)
            ):
                gone.add(_attribute(p, "key"))
                parent.remove(p)
    blocks = [one for one in root.iter() if _name(one) in (_TRANSLATION, _READING)]
    for block in blocks:
        for text in [one for one in block if _attribute(one, "for") in gone]:
            block.remove(text)


def replace_ttml_line(
    content: str, place: int, text: str, translation: str | None
) -> str:
    """The document with another text, reading and translation in one line.

    ``text`` has the reading in brackets where the document has readings. The
    words keep their times; ``translation`` counts only where the document has
    translations.

    Raises:
        ValueError: it is not TTML, or has no such line.
    """
    root = _tree(content)
    paragraphs = _paragraphs(root)
    if not 0 <= place < len(paragraphs):
        raise ValueError("there is no such line")
    p = paragraphs[place]
    document = parse_ttml(content)
    if document.timed and place not in document.places:
        raise ValueError("the line has no time")
    old = document.lines[document.places.index(place)]
    reading = None
    if any(line.reading for line in document.lines):
        text, reading = parted(text)
    if text != old.text:
        _fill(p, old.time_ms, respread(old.words, text), text)
    key = _attribute(p, "key")
    if not key:
        key = f"line{place + 1}"
        p.set(f"{{{_APPLE}}}key", key)
    if document.bilingual:
        _say(root, p, _TRANSLATION, key, translation or None)
    if reading != old.reading:
        _say(root, p, _READING, key, reading)
    return _written(root)


def _fill(p: ET.Element, start_ms: int, words: Sequence[Word], text: str) -> None:
    for child in list(p):
        p.remove(child)
    p.text = None if words else _NOT_XML_RE.sub("", text)
    span = str(p.tag).removesuffix("p") + "span"
    for word, start, end in _in_order(words, start_ms):
        child = ET.SubElement(
            p, span, {"begin": format_time(start), "end": format_time(end)}
        )
        child.text = _NOT_XML_RE.sub("", word.text.strip())
        child.tail = " " if word.text[-1:].isspace() else None


def _say(
    root: ET.Element, p: ET.Element, kind: str, key: str, text: str | None
) -> None:
    """Put a translation or a reading of a line where it belongs, or remove it."""
    for span in [one for one in p if _is_aside(one)]:
        if (_attribute(span, "role") or "").startswith(
            "x-translation" if kind == _TRANSLATION else "x-roman"
        ):
            p.remove(span)
    block = _block(root, kind)
    if block is None:
        if text is None:
            return
        block = _new_block(root, kind)
    entry = next((one for one in block if _attribute(one, "for") == key), None)
    if text is None:
        if entry is not None:
            block.remove(entry)
        return
    if entry is None:
        entry = ET.SubElement(block, f"{{{_APPLE}}}text", {"for": key})
        entry.tail = "\n"
    for child in list(entry):
        entry.remove(child)
    entry.text = _NOT_XML_RE.sub("", text)


def _new_block(root: ET.Element, kind: str) -> ET.Element:
    parent = root
    for name, space in (("head", _TT), ("metadata", _TT), ("iTunesMetadata", _APPLE)):
        found = next((one for one in parent if _name(one) == name), None)
        if found is None:
            found = ET.Element(f"{{{space}}}{name}")
            parent.insert(0, found)
        parent = found
    group = ET.SubElement(parent, f"{{{_APPLE}}}{kind}s")
    return ET.SubElement(group, f"{{{_APPLE}}}{kind}", {_LANG: _UNKNOWN_LANGUAGE})
