"""R61/R62/R67. Shared caption and artifact semantics without a PDF dependency."""
import re

from neat import core

SCHEMA = "assets8a/v1"
PROFILE = "docling47-pdfium430-en240-v7"
STABLE = "page occurrence label kind name caption caption_box continued geometry box"
_DASHES = str.maketrans("‐‑–—", "----")
_HEADER = re.compile(r"(Figure|Fig\.|Table) ([a-z]*[0-9]+(?:[.-][0-9]+)*[a-z]?"
                     r"(?:-[a-z])?(?:\([a-z]\))?)", re.I | re.ASCII)
_MARKER = re.compile(r"(?: ?\(\s*continued\.?\s*\)|(?: -)? continued(?=$|[.:]))", re.I)
_TITLE = re.compile(r"(?::.*|\.(?: .+)?|(?: -)? \w.*)")
_UNCERTAIN = re.compile(r"^(?: -)? continued\b|\(\s*continued\.?\s*\)", re.I)


def fold(text: str) -> str:
    """Normalize typography for matching only. Preserve the original caption as evidence."""
    return " ".join(text.translate(_DASHES).split())


def parse(text: str) -> tuple[str, str, bool] | None:
    parsed = caption(text)
    return parsed[:3] if parsed else None


def caption(text: str) -> tuple[str, str, bool, str] | None:
    """Return the same inventory identity plus its title for lookup only."""
    # Consume a maximal ID once. Never retry a shorter parent to fit a
    # qualifier into the title. A colon starts the literal title.
    line = fold(text)
    header = _HEADER.match(line)
    if not header:
        return None
    kind = "table" if header[1].lower() == "table" else "figure"
    rest = line[header.end():]
    marker = _MARKER.match(rest)
    if marker:
        rest = rest[marker.end():]
    # Withhold malformed, misplaced or repeated markers instead of
    # silently reinterpreting the whole suffix as an ordinary title.
    if rest and (not _TITLE.fullmatch(rest) or _UNCERTAIN.search(rest)):
        return None
    title = re.sub(r"^(?::|\.| -)? ?", "", rest)
    return kind, header[2], marker is not None, title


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
