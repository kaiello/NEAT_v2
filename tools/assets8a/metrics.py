"""R61/R62. Compare independent annotations to a previously built manifest."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from time import perf_counter

from PIL import Image
import pypdfium2 as pdfium

from neat.core import canonical, require
from .inventory import inventory
from .preview import preview, review


def iou(a, b) -> float:
    if not a or not b:
        return 0.
    area = lambda x: max(0, x[2]-x[0]) * max(0, x[3]-x[1])
    overlap = area([max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])])
    return overlap / (area(a) + area(b) - overlap)


def key(row: dict) -> tuple:
    return tuple(row[k] for k in ("page", "name", "kind", "continued"))


def _truth_rect(page, box):
    # Independent right-angle transform in the effective visible page.
    l, b, r, t = page.get_bbox()
    rot = page.get_rotation()
    coords = []
    for x in (box[0], box[2]):
        for y in (box[1], box[3]):
            u, v = {0: (x-l, t-y), 90: (y-b, x-l), 180: (r-x, y-b), 270: (t-y, r-x)}[rot]
            coords.append((round(u*2), round(v*2)))
    xs, ys = zip(*coords)
    return min(xs), min(ys), max(xs), max(ys)


def score(raw: bytes, manifest: dict, truth: list[dict]) -> dict:
    start = perf_counter()
    expected = {key(g): g for g in truth}
    require(len(expected) == len(truth))
    assets = manifest["assets"]
    counts = Counter(discovered=len(assets), expected=len(expected), matched=0, caption=0,
                     label=0, localized=0, approved=0, verified_crops=0, wrong_boxes=0,
                     pages=len(manifest["pages"]), page_pixels=0, fallbacks=0, unresolved=0,
                     localizable=sum(g["box"] is not None for g in truth),
                     placement_matches=0, false_placements=0, ambiguous_locators=0)
    pin = sha256(canonical(manifest)).hexdigest()
    overlap = []
    seen = set()
    with closing(pdfium.PdfDocument(raw)) as pdf:
        for info in manifest["pages"]:
            with closing(pdf[info["page"]-1]) as page:
                with closing(page.render(scale=2, draw_annots=False, may_draw_forms=False)) as bitmap:
                    with bitmap.to_pil() as view:
                        image = view.convert("RGB")
                buffer = BytesIO()
                image.save(buffer, format="PNG")
                require(sha256(buffer.getvalue()).hexdigest() == info["png_sha256"])
                counts["page_pixels"] += 1
                for item in (a for a in assets if a["page"] == info["page"]):
                    g = expected.get(key(item))
                    if key(item) in seen:
                        g = None
                    seen.add(key(item))
                    counts["unresolved"] += int(not item["box"])
                    counts["ambiguous_locators"] += int(item["reason"] == "ambiguous")
                    counts["matched"] += int(bool(g))
                    caption = bool(g and item["caption"] == g["caption"])
                    label = bool(g and g["label"] == item["label"])
                    counts.update(caption=int(caption), label=int(label))
                    allowed = None
                    if item["box"]:
                        counts["localized"] += 1
                        ratio = iou(item["box"], g["box"] if g else None)
                        overlap.append(ratio)
                        counts["wrong_boxes"] += int(ratio < .90)
                        counts["placement_matches"] += int(ratio >= .90)
                        counts["false_placements"] += int(not g or g["box"] is None)
                        if caption and label and ratio >= .90:
                            allowed = review(manifest, pin, [item["id"]])
                            counts["approved"] += 1
                    got = preview(raw, manifest, pin, item["id"], allowed)
                    require(got.asset_id == item["id"] and got.page == info["page"]
                            and got.sha256 == sha256(got.png).hexdigest())
                    with Image.open(BytesIO(got.png)) as actual:
                        if not allowed:
                            require(got.mode == "page" and actual.tobytes() == image.tobytes())
                            counts["fallbacks"] += 1
                        else:
                            # IoU uses gold. Pixel equality tests exactly the proposed rectangle
                            # through an independent transform, including rotated and cropped pages.
                            target = _truth_rect(page, item["box"])
                            require(got.mode == "region" and got.pixels == target)
                            with image.crop(target) as expected_crop:
                                require(actual.size == expected_crop.size
                                        and actual.tobytes() == expected_crop.tobytes())
                            counts["verified_crops"] += 1
                image.close()
    counts["continuations"] = sum(e["kind"] == "continues" for e in manifest["relations"])
    counts["expected_continuations"] = sum(g["continued"] for g in truth)
    counts["pictures"] = len(manifest["layout"]["pictures"])
    counts["tables"] = len(manifest["layout"]["tables"])
    return dict(counts, min_iou=round(min(overlap), 4) if overlap else None,
                mean_iou=round(sum(overlap)/len(overlap), 4) if overlap else None,
                verification_ms=round((perf_counter()-start)*1000))


def measure(raw, scope, edition, document, pages, truth):
    start = perf_counter()
    manifest = inventory(raw, scope, edition, document, sha256(raw).hexdigest(), pages)
    elapsed = round((perf_counter()-start)*1000)
    return dict(score(raw, manifest, truth), inventory_ms=elapsed)
