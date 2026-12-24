"""R62. Local review and bounded original pixels. The reader has a separate grant gate."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import Image
import pypdfium2 as pdfium

from neat import core
from neat.core import require
from .geometry import envelope, geometry, pixels, render
from .contract import PROFILE, SCHEMA, identity, parse, predecessor
from .layout import Support, graphic_ink


@dataclass(frozen=True)
class Approval:
    manifest: str
    ids: tuple[str, ...]


@dataclass(frozen=True)
class Preview:
    asset_id: str
    page: int
    mode: str
    pixels: tuple[int, int, int, int]
    sha256: str
    png: bytes


def _check(manifest: dict, pin: str) -> None:
    require(core.matches(core.ID, pin) and sha256(core.canonical(manifest)).hexdigest() == pin)
    require(manifest["schema"] == SCHEMA and manifest["profile"] == PROFILE)
    require(core.canonical(manifest["plan"]) == core.canonical(dict(
        page_count=manifest["page_count"], pages=[p["page"] for p in manifest["pages"]])))


def _observation(manifest: dict, asset_id: str) -> tuple[dict, dict]:
    require(core.matches(core.ID, asset_id))
    items = [a for a in manifest["assets"] if a["id"] == asset_id]
    require(len(items) == 1)
    item, = items
    require(identity(manifest, item) == asset_id)
    pages = [p for p in manifest["pages"] if p["page"] == item["page"]]
    require(len(pages) == 1)
    page, = pages
    require(page["label"] == item["label"] and page["geometry"] == item["geometry"])
    captions = [line for line in page["lines"] if line["kind"] == "caption"]
    i = item["occurrence"]
    require(type(i) is int and 0 <= i < len(captions))
    line = captions[i]
    require(line["text"] == item["caption"] and line["ref"] == item["caption_ref"]
            and line["box"] == item["caption_box"] and type(item["continued"]) is bool
            and parse(line["text"]) == (item["kind"], item["name"], item["continued"]))
    require(sum(row["ref"] == line["ref"] for p in manifest["pages"] for row in p["lines"]) == 1)
    return item, page


def review(manifest: dict, pin: str, ids: list[str]) -> Approval:
    """Trusted offline operator supplies only separately inspected, approved IDs."""
    require(type(ids) is list and 1 <= len(ids) <= 128 and len(set(ids)) == len(ids))
    _check(manifest, pin)
    # Walk each requested chain to its root. Never promote an orphan just
    # because a submitted status or a re-pinned edge says it was reviewed.
    checked = set()
    pending = list(ids)
    while pending:
        asset_id = pending.pop()
        if asset_id in checked:
            continue
        item, page = _observation(manifest, asset_id)
        require(item["status"] == "candidate" and item["reason"] == "unique"
                and item["box"] and item["caption_box"])
        i = item["placement"]
        require(type(i) is int and 0 <= i < len(page["placements"]))
        shape = page["placements"][i]
        require(shape["box"] == item["box"] and shape["pixels"])
        require(sum(a["page"] == item["page"] and (a["placement"] == i or
                    (a["kind"], a["name"]) == (item["kind"], item["name"]))
                    for a in manifest["assets"]) == 1)
        links = [dict(kind="caption", source=asset_id, target=item["caption_ref"])]
        if item["continued"]:
            previous = predecessor(manifest["assets"], item)
            require(previous is not None)
            links.append(dict(kind="continues", source=asset_id, target=previous["id"]))
            pending.append(previous["id"])
        require([e for e in manifest["relations"] if e["source"] == asset_id] == links)
        checked.add(asset_id)
    return Approval(pin, tuple(ids))


def preview(raw: bytes, manifest: dict, pin: str, asset_id: str,
            approved: Approval | None = None) -> Preview:
    envelope(raw)
    require(sha256(raw).hexdigest() == manifest["sha256"])
    if approved is None:
        _check(manifest, pin)
    else:
        require(type(approved) is Approval and approved.manifest == pin)
        require(review(manifest, pin, list(approved.ids)) == approved)
    item, row = _observation(manifest, asset_id)
    with closing(pdfium.PdfDocument(raw)) as pdf:
        n = item["page"]
        require(type(n) is int and 1 <= n <= len(pdf) == manifest["page_count"] and row["index"] == n-1)
        with closing(pdf[n-1]) as page:
            geo = geometry(page)
            require(geo == item["geometry"])
            rect = (0, 0, *geo["pixel_size"])
            data = render(page)
            require(sha256(data).hexdigest() == row["png_sha256"])
            mode = "page"
            if approved and asset_id in approved.ids:
                bounds = pixels(page, item["box"])
                require(list(bounds) == row["placements"][item["placement"]]["pixels"])
                # Crop only the exact page frame whose digest passed above.
                with Image.open(BytesIO(data), formats=("PNG",)) as frame:
                    require(frame.mode == "RGB" and frame.size == tuple(geo["pixel_size"]))
                    with frame.convert("L") as grey, graphic_ink(page, grey) as ink:
                        support = Support(grey, ink)
                        # Only the requested rectangle can support its own crop.
                        levels = support.extent(bounds)
                        if levels and levels[0] < 248 and levels[0] != levels[1] and support.continuous(bounds):
                            with frame.crop(bounds) as region, BytesIO() as out:
                                region.save(out, format="PNG")
                                data, rect, mode = out.getvalue(), bounds, "region"
            return Preview(asset_id, n, mode, rect, sha256(data).hexdigest(), data)
