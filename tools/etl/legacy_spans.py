"""R01–R03/R70. Re-anchor approved legacy text without reusing its coordinates."""
from collections import Counter
from hashlib import sha256

from neat import core
from neat.core import require
from tools.assets8a import portable


def _text(value, limit):
    return type(value) is str and 0 < len(value) <= limit and value.isprintable() and value.strip()


def _find(lines: list[str], quote: str) -> list[tuple[int, str, int, int]]:
    require(type(lines) is list and 1 <= len(lines) <= 2048
            and all(type(t) is str and 0 < len(t) <= 64_000 for t in lines)
            and sum(map(len, lines)) <= 64_000 and all(t == t.strip() for t in lines))
    text = " ".join(lines)
    start = text.find(quote)
    stop = start + len(quote)
    require(start >= 0 and text.find(quote, start+1) == -1)
    for edge in (start-1, stop):
        if 0 <= edge < len(text):
            require(not text[edge].isalnum() and text[edge] not in "_-")
    counts = Counter(lines)
    result, offset = [], 0
    for i, line in enumerate(lines, 1):
        end = offset + len(line)
        if start < end and stop > offset:
            require(counts[line] == 1 and line.isprintable() and "\ufffd" not in line)
            result.append((i, line, max(0, start-offset), min(stop, end)-offset))
        offset = end + 1
    return result


def match(record: dict, ref: dict, page: int, label: str | None, lines: list[str],
          visible: list[str], eligible: set[int]) -> list[dict]:
    """Use only fresh native coordinates. The caller independently pins the reviewed receipt."""
    core.shape(record, "schema source id method line page index label quote sha256")
    core.shape(ref, "key version sha256")
    portable._ref(ref, ref["key"])
    require(core.matches(rf"sources/{core.SLUG}/{core.SLUG}/{core.SLUG}\.pdf", ref["key"]))
    require(record["schema"] == "legacy-span/v1" and record["source"] == ref
            and _text(record["id"], 128) and _text(record["method"], 64)
            and type(record["line"]) is int and 0 <= record["line"] < 2**63)
    require(type(page) is int and 1 <= page <= 1024
            and type(record["page"]) is int and record["page"] == page
            and type(record["index"]) is int and record["index"] == page-1)
    require((label is None or _text(label, 128))
            and (record["label"] is None or _text(record["label"], 133)))
    raw = record["quote"]
    require(type(raw) is str and 0 < len(raw) <= 64_000 and core.matches(core.ID, record["sha256"]))
    body = {k: v for k, v in record.items() if k != "sha256"}
    require(sha256(core.canonical(body)).hexdigest() == record["sha256"])
    raw = raw.replace("\r\n", "\n")
    require("\r" not in raw)
    quote = " ".join(t.strip() for t in raw.split("\n") if t.strip())
    require(_text(quote, 64_000))
    native, check = _find(lines, quote), _find(visible, quote)
    if record["label"] not in (None, label):
        printed = record["label"]
        require(label is not None and printed == "Page " + label and printed in lines and printed in visible)
    require(type(eligible) is set and len(eligible) <= len(lines)
            and all(type(i) is int and 1 <= i <= len(lines) for i in eligible))
    require(native and [r[1:] for r in native] == [r[1:] for r in check]
            and all(i in eligible for i, *_ in native))
    return [dict(line=i, start=start, stop=stop) for i, _, start, stop in native]
