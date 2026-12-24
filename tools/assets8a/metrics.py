"""R61/R62/R66. Check planned physical pages, exact relations and original pixels."""
from collections import Counter
from contextlib import closing
from hashlib import sha256
from io import BytesIO
from math import ceil, floor
from time import perf_counter

from PIL import Image
import pypdfium2 as pdfium

from neat.core import canonical, require
from .contract import PROFILE, SCHEMA, identity, parse
from .geometry import envelope, size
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


def _truth_rect(page, box, frame_size=None):
    # Independently map into the rendered frame. PDFium rounds positive
    # half-pixel edges up, including when the bitmap dimensions rounded up.
    l, b, r, t = page.get_bbox()
    rot = page.get_rotation()
    w, h = (r-l, t-b) if rot in (0, 180) else (t-b, r-l)
    width, height = frame_size or (ceil(w*2), ceil(h*2))
    coords = []
    for x in (box[0], box[2]):
        for y in (box[1], box[3]):
            u, v = {0: (x-l, t-y), 90: (y-b, x-l), 180: (r-x, y-b), 270: (t-y, r-x)}[rot]
            coords.append((floor(u*width/w + .5), floor(v*height/h + .5)))
    xs, ys = zip(*coords)
    return min(xs), min(ys), max(xs), max(ys)


def _coverage(manifest: dict, total: int, pages: list[int] | None, page_count: int | None) -> dict:
    require(1 <= total <= 1024)
    planned = list(range(1, total+1)) if pages is None else pages
    require(type(planned) is list and 1 <= len(planned) <= 16
            and all(type(p) is int and 1 <= p <= total for p in planned)
            and planned == sorted(set(planned)))
    observed = [(p["page"], p["index"]) for p in manifest["pages"]]
    actual = Counter(n for n, _ in observed)
    named = {a["page"] for a in manifest["assets"]}
    valid = (canonical(observed) == canonical([(n, n-1) for n in planned])
             and canonical(manifest["plan"]) == canonical(dict(page_count=total, pages=planned))
             and canonical(manifest["page_count"]) == canonical(total)
             and (page_count is None or canonical(page_count) == canonical(total))
             and named <= set(planned))
    return dict(coverage_complete=valid, expected_pages=len(planned),
                missing_pages=(Counter(planned)-actual).total(),
                surplus_pages=(actual-Counter(planned)).total(),
                processed_empty=len(set(actual)-named))


def _compare(actual: Counter, wanted: dict[str, str], expected: int) -> dict:
    # Each source can have at most one outgoing edge of each kind.
    matched = sum(pair in actual for pair in wanted.items())
    return dict(matched=matched, expected=expected, missing=expected-matched,
                surplus=actual.total()-matched, duplicate=actual.total()-len(actual),
                wrong_target=sum(n for (s, t), n in actual.items() if s in wanted and wanted[s] != t))


def _links(manifest: dict, truth: list[dict], found: dict) -> dict:
    pages = manifest["pages"]
    refs = Counter(line["ref"] for p in pages for line in p["lines"])
    lines = {p["page"]: [row for row in p["lines"] if row["kind"] == "caption"] for p in pages}
    caption, continues, placed = {}, {}, {}
    for item, g in found.values():
        n, i = item["page"], item["occurrence"]
        if type(i) is not int or not 0 <= i < len(lines.get(n, ())):
            continue
        line = lines[n][i]
        if (line["text"] != g["caption"] or line["text"] != item["caption"]
                or parse(line["text"]) != (g["kind"], g["name"], g["continued"])
                or line["ref"] != item["caption_ref"] or refs[line["ref"]] != 1
                or line["box"] != item["caption_box"] or identity(manifest, item) != item["id"]):
            continue
        caption[item["id"]] = line["ref"]
        if item["status"] == "candidate" and item["reason"] == "unique" and item["box"] and g["box"]:
            placed[n, g["kind"], g["name"]] = item["id"]
    for g in truth:
        n, kind, name = g["page"], g["kind"], g["name"]
        if g["continued"] and (n, kind, name) in placed and (n-1, kind, name) in placed:
            continues[placed[n, kind, name]] = placed[n-1, kind, name]
    actual = {"caption": Counter(), "continues": Counter()}
    invalid = 0
    for edge in manifest["relations"]:
        if (type(edge) is dict and edge.keys() == {"kind", "source", "target"}
                and all(type(v) is str for v in edge.values()) and edge["kind"] in actual):
            actual[edge["kind"]][edge["source"], edge["target"]] += 1
        else:
            invalid += 1
    cap = _compare(actual["caption"], caption, len(truth))
    cont = _compare(actual["continues"], continues, sum(g["continued"] for g in truth))
    valid = not invalid and len(caption) == len(manifest["assets"]) and all(
        not row["missing"] and not row["surplus"] for row in (cap, cont))
    return dict(relations=dict(caption=cap, continues=cont, invalid=invalid), relations_complete=valid,
                continuations=cont["matched"], expected_continuations=cont["expected"])


def _observations(assets: list[dict], expected: dict, counts: Counter) -> tuple:
    # Keep discovery and fallback diagnostics even when the page or link
    # audit withholds all approvals. Emit only fixed reason names.
    found, unresolved, reasons, overlap = {}, Counter(), [], []
    for item in assets:
        k = key(item)
        g = expected.get(k) if k not in found else None
        if g:
            found[k] = item, g
        caption = bool(g and item["caption"] == g["caption"])
        label = bool(g and item["label"] == g["label"])
        counts.update(matched=int(bool(g)), caption=int(caption), label=int(label))
        ratio = iou(item["box"], g["box"] if g else None)
        if item["box"]:
            overlap.append(ratio)
            counts.update(localized=1, wrong_boxes=int(ratio < .90), placement_matches=int(ratio >= .90),
                          false_placements=int(not g or g["box"] is None))
        if item["status"] == "unresolved":
            reason = item["reason"]
            require(reason in ("missing_predecessor", "unlocated", "duplicate_caption",
                               "shared_placement", "ambiguous"))
            unresolved[reason] += 1
        else:
            require(item["status"] == "candidate" and item["reason"] == "unique" and item["box"])
            reason = "box" if ratio < .90 else None
            if not (caption and label):
                reason = "caption" if not caption else "label"
        reasons.append(reason)
    counts["unresolved"] = unresolved.total()
    counts["ambiguous_locators"] = unresolved["ambiguous"]
    return found, unresolved, reasons, overlap


def score(raw: bytes, manifest: dict, truth: list[dict], *, pages: list[int] | None = None,
          page_count: int | None = None) -> dict:
    start = perf_counter()
    envelope(raw)
    require(sha256(raw).hexdigest() == manifest["sha256"]
            and manifest["schema"] == SCHEMA and manifest["profile"] == PROFILE)
    expected = {key(g): g for g in truth}
    require(len(expected) == len(truth))
    assets = manifest["assets"]
    counts = Counter(discovered=len(assets), expected=len(expected), matched=0, caption=0,
                     label=0, localized=0, approved=0, verified_crops=0, wrong_boxes=0,
                     pages=len(manifest["pages"]), page_pixels=0, fallbacks=0, unresolved=0,
                     localizable=sum(g["box"] is not None for g in truth),
                     placement_matches=0, false_placements=0, ambiguous_locators=0)
    pin = sha256(canonical(manifest)).hexdigest()
    found, unresolved, reasons, overlap = _observations(assets, expected, counts)
    links = _links(manifest, truth, found)
    fallback = Counter()
    with closing(pdfium.PdfDocument(raw)) as pdf:
        coverage = _coverage(manifest, len(pdf), pages, page_count)
        approved_path = coverage["coverage_complete"] and links["relations_complete"]
        for info in manifest["pages"] if coverage["coverage_complete"] else ():
            with closing(pdf[info["page"]-1]) as page:
                size(page)
                with closing(page.render(scale=2, draw_annots=False, may_draw_forms=False)) as bitmap:
                    with bitmap.to_pil() as view:
                        image = view.convert("RGB")
                buffer = BytesIO()
                image.save(buffer, format="PNG")
                require(sha256(buffer.getvalue()).hexdigest() == info["png_sha256"])
                counts["page_pixels"] += 1
                for item, reason in zip(assets, reasons, strict=True):
                    if item["page"] != info["page"]:
                        continue
                    if approved_path and not reason:
                        allowed = review(manifest, pin, [item["id"]])
                        counts["approved"] += 1
                    elif reason and (approved_path or item["status"] == "unresolved"):
                        allowed = None
                        fallback[reason] += 1
                    else:
                        continue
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
                            target = _truth_rect(page, item["box"], image.size)
                            require(got.mode == "region" and got.pixels == target)
                            with image.crop(target) as expected_crop:
                                require(actual.size == expected_crop.size
                                        and actual.tobytes() == expected_crop.tobytes())
                            counts["verified_crops"] += 1
                image.close()
    counts["pictures"] = len(manifest["layout"]["pictures"])
    counts["tables"] = len(manifest["layout"]["tables"])
    complete = (approved_path and counts["page_pixels"] == coverage["expected_pages"]
                and counts["caption"] == counts["label"] == counts["expected"] == counts["matched"]
                == counts["discovered"] and counts["verified_crops"] == counts["localizable"]
                and counts["fallbacks"] == len(truth)-counts["localizable"] and not counts["wrong_boxes"])
    return dict(counts, **coverage, **links, complete=complete,
                unresolved_reasons=dict(unresolved), fallback_reasons=dict(fallback),
                min_iou=round(min(overlap), 4) if overlap else None,
                mean_iou=round(sum(overlap)/len(overlap), 4) if overlap else None,
                verification_ms=round((perf_counter()-start)*1000))


def measure(raw, scope, edition, document, pages, truth, *, page_count=None):
    start = perf_counter()
    manifest = inventory(raw, scope, edition, document, sha256(raw).hexdigest(),
                         None if pages is None else pages.copy())
    elapsed = round((perf_counter()-start)*1000)
    return dict(score(raw, manifest, truth, pages=pages, page_count=page_count), inventory_ms=elapsed)
