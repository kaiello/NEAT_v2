"""R61/R62/R67. Shared caption and artifact semantics without a PDF dependency."""
import re

from neat import core

SCHEMA = "assets8a/v1"
PROFILE = "docling47-pdfium430-en240-v4"
STABLE = "page occurrence label kind name caption caption_box continued geometry box"
_DASHES = str.maketrans("‐‑–—", "----")
_HEADER = re.compile(r"(Figure|Fig\.|Table) ([a-z]*[0-9]+(?:[.-][0-9]+)*[a-z]?)", re.I | re.ASCII)
_MARKER = re.compile(r"(?:\(\s*continued\.?\s*\)|continued\b)", re.I)
_SEPARATOR = re.compile(r"\s*[:.\u2013\u2014-]\s*|\s+")


def fold(text: str) -> str:
    """Normalize typography for matching only. Preserve the original caption as evidence."""
    return " ".join(text.translate(_DASHES).split())


def parse(text: str) -> tuple[str, str, bool] | None:
    # Match the entire identifier independently. A missing title must never
    # force a numeric suffix or continuation marker into the title.
    line = fold(text)
    header = _HEADER.match(line)
    if not header:
        return None
    kind = "table" if header[1].lower() == "table" else "figure"
    rest = line[header.end():]
    separator = _SEPARATOR.match(rest)
    if rest and not separator and not rest.startswith("("):
        return None
    tail = rest[separator.end():] if separator else rest
    marker = _MARKER.match(tail)
    if marker:
        tail = tail[marker.end():]
        if tail and not _SEPARATOR.match(tail):
            return None
    return kind, header[2], marker is not None


def identity(manifest: dict, item: dict) -> str:
    pins = {k: manifest[k] for k in ("schema", "scope", "edition", "document", "version",
                                     "sha256", "profile")}
    # Window-local Docling indices and predecessor availability are not identity.
    return core.identify("original-asset-v2", pins, {k: item[k] for k in STABLE.split()})


def predecessor(assets: list[dict], item: dict) -> dict | None:
    if not (item["continued"] and item["box"] and item["reason"] in ("unique", "missing_predecessor")):
        return None
    rows = [a for a in assets if a["name"] == item["name"] and a["kind"] == item["kind"]
            and a["page"]+1 == item["page"]]
    if len(rows) == 1 and rows[0]["status"] == "candidate" and rows[0]["reason"] == "unique":
        return rows[0]
    return None
