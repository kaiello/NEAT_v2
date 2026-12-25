"""R42/R52. Parse a single labeled intersection without interpreting its value."""
import re


_NAME = r"[\w][\w.()-]*"
_REQUEST = r"(?:what is|show|find) (?:the )?(?:printed )?(?:value|entry)"
_ENGLISH = re.compile(
    rf"(?:{_REQUEST} in table ({_NAME})|in table ({_NAME}), {_REQUEST}) "
    r"for (?:the )?row (?P<row>.+?) and (?:the )?column (?P<literal>(?P<column>.+?)\??)", re.I)
_SUFFIX = re.compile(r" +(on page|at ordinal|at column ordinal|in|for) +", re.I | re.ASCII)
_FIELDS = {"page": "page", "ordinal": "ordinal", "column": "column", "unit": "unit", "for": "condition"}
_MARKERS = {"on page": "page", "at ordinal": "ordinal", "at column ordinal": "column",
            "in": "unit", "for": "for"}
_OPERATION = re.compile(r"\b(?:plus|minus|times|divided by|multiplied by|and (?:the )?(?:column|row))\b"
                        r"|(?:[+*=×÷]| - ) *[0-9]", re.I)


def _path(text: str) -> list[str]:
    # A slash in a parenthesized unit or explicitly escaped label is literal.
    labels = re.split(r"(?<!\\)/(?![^()]*\))", text)
    return [label.strip().replace(r"\/", "/") for label in labels]


def parse(text: str) -> dict | None:
    """Keep spelling, units and all qualifiers. Only the reviewed graph resolves paths."""
    if type(text) is not str or not text.isprintable() or len(text) > 240:
        return None
    text = text.strip()
    if "|" in text:
        parts = [part.strip() for part in text.split("|")]
        if len(parts) < 3:
            return None
        table = re.fullmatch(rf"xy +({_NAME})", parts[0], re.I)
        col = re.fullmatch(r"x +(.+)", parts[1], re.I)
        row = re.fullmatch(r"y +(.+)", parts[2], re.I)
        if not table or not col or not row:
            return None
        key, x, y = table[1], col[1], row[1]
        qualifiers = parts[3:]
    else:
        match = _ENGLISH.fullmatch(text)
        if not match or _OPERATION.search(match["row"]) or _OPERATION.search(match["column"]):
            return None
        key, y = match[1] or match[2], match["row"]
        x, *tail = _SUFFIX.split(match["column"])
        qualifiers = [_MARKERS[field.lower()] + " " + value
                      for field, value in zip(tail[::2], tail[1::2], strict=True)]
    result = dict(table=key, x=_path(x), y=_path(y), page=None,
                  ordinal=None, unit=None, condition=None)
    if not all(result["x"] + result["y"]):
        return None
    # An optional field can occur once, in the same order in either syntax.
    remaining = iter(_FIELDS)
    for qualifier in qualifiers:
        field, _, value = qualifier.partition(" ")
        field, value = field.lower(), value.strip()
        if field not in remaining or not value:
            return None
        if field in ("page", "ordinal", "column"):
            if not re.fullmatch("[1-9][0-9]{0,8}", value):
                return None
            value = int(value)
        result[_FIELDS[field]] = value
    return result


def longer_headers(text: str, parsed: dict):
    """Veto-only readings of both English axes. Delimited X/Y is always literal."""
    if "|" in text:
        return
    match = _ENGLISH.fullmatch(text.strip())
    if not match:
        return
    # First retain the entire printed pair, including any sentence punctuation.
    # A literal reading of the full tail absorbs all optional selectors.
    y, x = _path(match["row"]), _path(match["literal"])
    if (y, x) != (parsed["y"], parsed["x"]):
        yield dict(parsed, y=y, x=x, **dict.fromkeys(_FIELDS.values()))

    label = match["column"]
    markers = list(_SUFFIX.finditer(label))
    # A valid request has at most one marker per field. Preserve the printed prefix
    # and remove only the qualifiers that the longer literal label has absorbed.
    probe = dict(parsed, y=y)
    for i, m in enumerate(markers):
        probe[_FIELDS[_MARKERS[m[1].lower()]]] = None
        stop = markers[i+1].start() if i+1 < len(markers) else len(label)
        prefix = _path(label[:stop])
        if prefix != x:
            yield dict(probe, x=prefix)
