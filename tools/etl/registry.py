"""R61–R67. Reconcile page-local Docling references in one complete original."""
from copy import deepcopy

from neat import core
from tools.assets8a import portable


def reader_pages(checked: dict) -> list[dict]:
    """Carry the inventory's native folio observation without changing any line."""
    pages = []
    for page in checked["pages"]:
        lines = [row["text"] for row in page["lines"]]
        item = dict(method=page["method"], lines=lines)
        label = page["label"]
        if label is not None and "Page " + label not in lines:
            core.require(lines.count(label) == 1)
            i = lines.index(label)
            geo = page["geometry"]
            item["footer"] = core.Footer(line=i+1, box=page["lines"][i]["box"],
                                         visible=geo["visible"], rotation=geo["rotation"])
        pages.append(item)
    return pages


def _append_page(doc: dict, part: dict, counts: dict[str, int]) -> None:
    from tools.assets8a.inventory import _append

    def rebase(ref: str) -> str:
        collection = ref.split("/")[1]
        index = counts[collection]
        counts[collection] += 1
        return f"#/{collection}/{index}"

    page, = part["pages"]
    refs = {line["ref"]: rebase(line["ref"]) for line in page["lines"]}
    for line in page["lines"]:
        line["ref"] = refs[line["ref"]]
    doc["pages"].append(page)
    for row in part["assets"]:
        row["caption_ref"] = refs[row["caption_ref"]]
        if "layout_ref" in row:
            row["layout_ref"] = rebase(row["layout_ref"])
        # A validated singleton cannot see the preceding page. Replay only
        # that decision with the inventory's original ambiguity rules.
        if row["reason"] == "missing_predecessor":
            row["reason"] = "unique"
        _append(doc, row)


def join(parts: list[dict]) -> dict:
    """Require all singleton inventories in order. Caller pins source and run."""
    core.require(type(parts) is list and 1 <= len(parts) <= 16)
    for part in parts:
        core.shape(part, portable.HEADER + " pages assets relations")
    head = {key: parts[0][key] for key in portable.HEADER.split()}
    scope = head["scope"]
    key = f"sources/{scope}/{head['edition']}/{head['document']}.pdf"
    source = portable.Ref(key=key, version=head["version"], sha256=head["sha256"])
    count = len(parts)
    head["plan"] = dict(page_count=count, pages=list(range(1, count+1)))
    portable._header(head, scope, source, portable.DEFAULT_PROFILE, None)
    doc = dict(head, pages=[], assets=[], relations=[])
    counts = dict(texts=0, tables=0, pictures=0)
    for n, part in enumerate(parts, 1):
        expected = dict(head, plan=dict(page_count=count, pages=[n]))
        actual = {k: part[k] for k in expected}
        core.require(portable._same(actual, expected))
        portable._split(part, expected, core.identify(portable.SCHEMA, source, part))
        _append_page(doc, deepcopy(part), counts)
    portable._split(doc, head, core.identify(portable.SCHEMA, source, doc))
    return doc
