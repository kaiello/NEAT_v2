"""R01/R02/R03. Page-only native evidence from a separately approved local PDF."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import re

from neat import core
from neat.core import canonical, require
from tools.assets8a import contract
from . import local_pdf


def profile(item: dict) -> None:
    proof = item["page_proof"]
    core.shape(proof, "schema security padding quarantined")
    require(proof["schema"] == "local-pages/v1" and core.matches(r"plain|standard-r[2-6]", proof["security"])
            and type(proof["padding"]) is int and 0 <= proof["padding"] <= local_pdf.MAX_PADDING
            and type(proof["quarantined"]) is int and 0 <= proof["quarantined"] <= 4096*item["pages"])
    for asset in item["assets"]:
        require(asset["kind"] in ("definition", "text"))
        # Bind one passage independently. A local page identifier is
        # navigation metadata, never a synthetic definition or alias.
        require(len(asset["parts"]) == 1)
        p, = asset["parts"]
        key, quote = asset["key"], p["quote"]
        printed = quote.startswith(key + ": ") and bool(quote[len(key)+2:].strip())
        require(printed or (asset["kind"] == "text" and key in
                            (quote, f"page-{p['page']}-line-{p['line']}")))
        require(p["method"] == "native" and p["role"] == "passage"
                and p["occurrence"] is None and p["region"] is None)


def _visible(page):
    from pypdfium2 import raw

    with closing(page.get_textpage()) as tp:
        require(tp.count_chars() <= 128_000)
        # An invisible scan layer, clipping path or unknown rendering
        # mode cannot establish visible passage evidence on this page.
        for i in range(tp.count_chars()):
            if not chr(raw.FPDFText_GetUnicode(tp, i)).isspace():
                if raw.FPDFText_GetTextRenderMode(tp, i) not in (0, 1, 2, 4, 5, 6):
                    return []
        return [s.strip() for s in tp.get_text_bounded().splitlines() if s.strip()]


def _label(page, parsed, visible):
    from tools.assets8a.inventory import LABEL
    from tools.assets8a.layout import footer

    marks = [[s for s in rows if LABEL.fullmatch(s)] for rows in (parsed, visible)]
    label = footer(page)
    if any(marks):
        if marks[0] != marks[1] or len(marks[0]) != 1:
            return None, None, False
        marker, = marks[0]
        explicit = LABEL.fullmatch(marker)[1]
        return explicit, marker, not label or label == explicit
    if label and parsed.count(label) == visible.count(label) == 1:
        return label, label, True
    return None, None, True


def _page(page, lines: list[str]):
    visible = _visible(page)
    for sequence in (lines, visible):
        require(len(sequence) <= 2048 and sum(map(len, sequence)) <= 64_000)
    label, marker, agreed = _label(page, lines, visible)
    left, right = Counter(lines), Counter(visible)
    accepted, excluded = {}, {}
    for i, line in enumerate(lines, 1):
        if not agreed or left[line] != 1 or right[line] != 1:
            excluded[i] = "conflict"
        elif line == marker or line == label:
            continue
        elif contract.parse(line) or re.match(r"(?i)^(?:fig\.?|figure|image|table|plate)\b", line):
            excluded[i] = "caption"
        elif not line.isprintable() or "\ufffd" in line or len(line) > 2048:
            excluded[i] = "unusable"
        else:
            accepted[i] = line
    unmatched = sum((right-left).values())
    if not accepted and not excluded:
        excluded[0] = "no_native_passage"
    return label, accepted, excluded, unmatched, visible


def recheck(data: bytes, item: dict) -> None:
    """Reconfirm the original policy without re-extracting immutable pages."""
    try:
        with local_pdf.opened(data, item["source"], item["pages"]) as (_, proof):
            require(all(item["page_proof"][k] == value for k, value in proof.items()))
    except Exception:
        raise ValueError("local_pdf_policy_failed") from None


def review(data: bytes, ref: dict, pages: int, *, observe=None, _inspect=None) -> dict:
    """Trusted offline review. Stream one page at a time. Never log the input."""
    try:
        with local_pdf.opened(data, ref, pages) as (pdf, proof):
            from docling_parse.pdf_parser import DoclingPdfParser
            from tools.assets8a.geometry import size

            transcript = sha256(canonical([proof, ref, len(data), pages]) + b"\n")
            quarantine = 0
            parser = DoclingPdfParser().load(BytesIO(data))
            try:
                require(parser.number_of_pages() == pages)
                for n in range(1, pages+1):
                    with closing(pdf[n-1]) as page:
                        size(page)
                        parsed = parser.get_page(n, keep_bitmaps=False, keep_chars=False,
                                                 keep_lines=False, create_words=False)
                        lines = [c.text.strip() for c in parsed.textline_cells if c.text.strip()]
                        label, accepted, excluded, extra, visible = _page(page, lines)
                        quarantine += len(excluded)+extra
                        transcript.update(canonical([n, label, lines, visible, list(excluded.items())]) + b"\n")
                        if _inspect:
                            _inspect(n, label, accepted, excluded, extra, lines, visible)
                        if observe:
                            observe(n, label, accepted, excluded, extra)
                        parser.unload_pages((n, n+1))
            finally:
                parser.unload()
            return dict(page_proof=dict(proof, quarantined=quarantine), transcript=transcript.hexdigest())
    except Exception:
        # Parser and observer exceptions may contain source content.
        raise ValueError("local_pdf_review_failed") from None


def verify(data: bytes, item: dict) -> None:
    """A human-approved manifest can select eligible lines, never invent them."""
    profile(item)
    pending = {(p["page"], p["line"]): p for a in item["assets"] for p in a["parts"]}
    require(pending)

    def match(n, label, accepted, excluded, extra):
        for i, line in accepted.items():
            part = pending.pop((n, i), None)
            if part:
                require(part["label"] == label and part["quote"] == line)

    result = review(data, item["source"], item["pages"], observe=match)
    require(not pending and canonical(result) == canonical({k: item[k] for k in result}))
