"""R01–R04/R70. Opt-in local native inventory and reviewed span projection."""
from collections import Counter, defaultdict
from hashlib import sha256
import re

from neat import core, rank
from neat.core import canonical, identify, require
from tools.assets8a import contract
from . import embeddings, legacy_spans, local_manifest, local_pages, source_blocks

SCHEMA = "native-spans/v1"
COLLECTION = "editions/spans-v1"
MEMBER = 8192
TOTAL = 32768
# A v1 seal can still classify ordinary fragments as support on replay.
_POLICY = "outer-strip-join-space/v2"
_KEY = re.compile(r"([A-Za-z][A-Za-z0-9._-]{0,78}[0-9]): (?=\S)")


def tokens(text: str) -> int:
    tokenizer, _ = embeddings._load(rank.model_dir())
    return len(tokenizer.encode(embeddings.profile()["prefix"] + text).ids)


def _pieces(line: str):
    # Split an oversized line at whitespace. Fail if it has no safe boundary.
    start = 0
    while tokens(line[start:]) > 512:
        ends = [start+m.start() for m in re.finditer(r" +", line[start:])]
        lo, hi = -1, len(ends)
        while hi-lo > 1:
            i = (lo+hi)//2
            if tokens(line[start:ends[i]]) <= 512:
                lo = i
            else:
                hi = i
        require(lo >= 0)
        yield start, ends[lo]
        start = ends[lo]+1
        while line[start] == " ":
            start += 1
    yield start, len(line)


def chunks(run):
    """Join complete literal fragments, never cross a page or a disputed gap."""
    quote, coords = "", []
    for i, line in run:
        for start, stop in _pieces(line):
            piece = line[start:stop]
            merged = quote + " " + piece if quote else piece
            if quote and (len(merged) > 2048 or len(coords) >= 32 or tokens(merged) > 512):
                yield quote, coords
                merged, coords = piece, []
            quote = merged
            coords.append((i, start, stop))
    if quote:
        yield quote, coords


def _caption(text: str) -> bool:
    return bool(contract.parse(text) or re.match(r"(?i)^(?:fig\.?|figure|image|table|plate)\b", text))


def _record(ref, n, label, accepted, excluded, extra, lines, visible):
    pid = identify("original-page/v1", ref, n)
    states, candidates = [], []
    for i, text in enumerate(lines, 1):
        if _caption(text):
            candidates.append(dict(line=i, id=identify("native-line/v1", pid, i, text)))
        states.append("t" if i in accepted else "c" if excluded.get(i) == "caption"
                      else "x" if i in excluded else "m")
    surplus, remaining = [], Counter(lines)
    if extra:
        for j, text in enumerate(visible, 1):
            if remaining[text]:
                remaining[text] -= 1
            elif _caption(text):
                surplus.append(identify("unmatched-pdfium-caption/v1", pid, j, text))
    return dict(page=n, index=n-1, id=pid, label=label, states="".join(states),
                captions=candidates, extra=extra, unmatched_captions=surplus, empty=0 in excluded)


def inventory(data: bytes, ref: dict, pages: int) -> dict:
    """Source-bound physical registry only. This contract has no answer assets."""
    rows = []
    size = 0

    def observe(n, label, accepted, excluded, extra, lines, visible):
        nonlocal size
        row = _record(ref, n, label, accepted, excluded, extra, lines, visible)
        size += len(canonical(row))
        require(size <= local_manifest.LIMIT)
        rows.append(row)

    proof = local_pages.review(data, ref, pages, _inspect=observe)
    return dict(schema="page-inventory/v1", source=ref, edition=None, size=len(data), pages=rows, **proof)


def stage_inventory(store, ref: dict, size: int, receipt: dict, pages: int) -> dict:
    """Seal an edition-unverified inventory separately, never change a release."""
    observed, data = source_blocks.load(store, ref, size, receipt)
    slot = "RAW-PAGES#" + identify("page-inventory/v1", observed, pages)
    prior = store.read(slot)
    record = inventory(data, observed, pages)
    raw = canonical(record)
    pin = local_manifest.put(store, "volumes/" + sha256(raw).hexdigest() + ".json", raw, prior is None)
    if prior is None:
        store.checkpoint(slot, pin)
    require(store.read(slot) == dict(generation=1, ref=pin))
    return record


def _by_page(rows, pages):
    require(type(rows) in (list, tuple) and len(rows) <= MEMBER)
    grouped = defaultdict(list)
    for row in rows:
        require(type(row) is dict and type(row.get("page")) is int and 1 <= row["page"] <= pages)
        require(len(grouped[row["page"]]) < 2048)
        grouped[row["page"]].append(row)
    return grouped


def _dispositions(row, accepted, excluded, lines, captions, holds):
    states = list(row["states"])
    for item in holds:
        core.shape(item, "page line")
        i = item["line"]
        require(type(i) is int and i in accepted and states[i-1] == "t")
        states[i-1] = "h"
    for cap in captions:
        core.shape(cap, "page line quote")
        i, quote = cap["line"], cap["quote"]
        require(type(i) is int and excluded.get(i) == "caption" and states[i-1] == "c")
        require(lines[i-1] == quote and quote.isprintable() and "\ufffd" not in quote
                and len(quote) <= 2048 and tokens(quote) <= 512)
        states[i-1] = "n"
    row["states"] = "".join(states)


def _runs(row, lines, visible):
    positions = {s: i for i, s in enumerate(visible)}
    run = []
    for i, (line, status) in enumerate(zip(lines, row["states"], strict=True), 1):
        if run and (status != "t" or positions[line] != positions[run[-1][1]]+1 or _KEY.match(line)):
            yield False, run
            run = []
        if status == "t":
            run.append((i, line))
        elif status == "n":
            yield True, [(i, line)]
    if run:
        yield False, run


def _passages(row, lines, visible, matches):
    n, pid = row["page"], row["id"]
    by_line = defaultdict(list)
    required = {m["record"]["id"]: len(m["lines"]) for m in matches}
    for record in matches:
        for part in record["lines"]:
            by_line[part["line"]].append((part, record["record"]["id"]))
    for nav, run in _runs(row, lines, visible):
        pieces = list(chunks(run))
        split = len(pieces) > 1
        for quote, coords in pieces:
            i, start, _ = coords[0]
            old, fragments = Counter(), []
            for j, a, b in coords:
                fragments.append(dict(line=j, start=a, stop=b,
                                      id=identify("native-line/v1", pid, j, lines[j-1])))
                old.update(key for p, key in by_line[j] if a <= p["start"] and b >= p["stop"])
            complete = sorted(k for k in old if old[k] == required[k])
            binding = dict(page_id=pid, lines=fragments, legacy=complete,
                           kind="caption-navigation" if nav else "fragment-navigation" if split else "native")
            key = f"page-{n}-line-{i}" + (f"-at-{start}" if start else "")
            part = dict(page=n, label=row["label"], line=i, method="native", quote=quote,
                        role="passage", occurrence=None, region=None)
            yield dict(key=key, kind="text", parts=[part]), binding


def project(data: bytes, ref: dict, pages: int, *, edition: str, captions=(), holds=(), legacy=()) -> dict:
    """Build a candidate for independent review. Only a separate pinned approval may stage it."""
    require(core.matches(core.SLUG, edition) and edition not in ("unknown", "unverified", "latest", "null"))
    require(type(pages) is int and 1 <= pages <= 1024)
    require(type(ref) is dict and core.matches(rf"sources/{core.SLUG}/{edition}/{core.SLUG}\.pdf", ref.get("key")))
    _, scope, _, name = ref["key"].removesuffix(".pdf").split("/")
    approved, withheld, prior = [_by_page(rows, pages) for rows in (captions, holds, legacy)]
    embeddings.initialize()  # Before the lazy PDF and PyArrow imports in review.
    records, assets, bindings, crosswalk = [], [], [], []
    ids, names, independent = set(), Counter(), Counter()
    size = 0

    def observe(n, label, accepted, excluded, extra, lines, visible):
        nonlocal size
        row = _record(ref, n, label, accepted, excluded, extra, lines, visible)
        # Count every observed competitor, including held and one-reader-only lines.
        for counts, stream in ((names, lines), (independent, visible)):
            counts.update(m[1].lower() for t in stream if (m := _KEY.match(t)))
        _dispositions(row, accepted, excluded, lines, approved[n], withheld[n])
        records.append(row)
        eligible = {i for i, status in enumerate(row["states"], 1) if status == "t"}
        matches = []
        size += len(canonical(row))
        for evidence in prior[n]:
            fragments = legacy_spans.match(evidence, ref, n, label, lines, visible, eligible)
            require(evidence["id"] not in ids)
            ids.add(evidence["id"])
            matched = dict(record=evidence, lines=fragments)
            size += len(canonical(matched))
            require(size <= local_manifest.LIMIT)
            matches.append(matched)
        crosswalk.extend(matches)
        require(size <= local_manifest.LIMIT)
        for asset, binding in _passages(row, lines, visible, matches):
            size += len(canonical(asset)) + len(canonical(binding))
            require(len(assets) < MEMBER and size <= local_manifest.LIMIT)
            assets.append(asset)
            bindings.append(binding)

    proof = local_pages.review(data, ref, pages, _inspect=observe)
    require(assets)
    for asset, binding in zip(assets, bindings, strict=True):
        match = _KEY.match(asset["parts"][0]["quote"])
        if match and binding["kind"] == "native" and not binding["lines"][0]["start"]:
            if names[match[1].lower()] == independent[match[1].lower()] == 1:
                asset.update(key=match[1], kind="definition")
            else:
                binding["kind"] = "contested-navigation"
    projection = dict(schema=SCHEMA, policy=_POLICY, e5=identify("E5", embeddings.profile()),
                      edition=edition, pages=records, bindings=bindings,
                      legacy=crosswalk, captions=list(captions), holds=list(holds))
    doc = dict(source=ref, size=len(data), pages=pages, assets=assets, projection=projection, **proof)
    member = dict(schema="qualified/v3", scope=scope, edition=edition, documents={name: doc}, links=[])
    require(len(canonical(member)) <= local_manifest.LIMIT)
    return member


def profile(doc: dict, edition: str) -> None:
    """Cheap structure check. The first seal independently reproduces every byte."""
    local_pages.profile(dict(doc, assets=[]))
    plan = doc["projection"]
    core.shape(plan, "schema policy e5 edition pages bindings legacy captions holds")
    require(plan["e5"] == identify("E5", embeddings.profile()))
    require(plan["schema"] == SCHEMA and plan["policy"] == _POLICY and plan["edition"] == edition)
    require(type(plan["pages"]) is list and len(plan["pages"]) == doc["pages"])
    require(type(plan["bindings"]) is list and len(plan["bindings"]) == len(doc["assets"]))
    for asset, binding in zip(doc["assets"], plan["bindings"], strict=True):
        core.shape(binding, "page_id lines legacy kind")
        require(type(binding["lines"]) is list and 1 <= len(binding["lines"]) <= 32)
        require(asset["kind"] in ("text", "definition") and len(asset["parts"]) == 1)
        part = asset["parts"][0]
        require(part["method"] == "native" and binding["lines"][0]["line"] == part["line"])
        for i, row in enumerate(binding["lines"], part["line"]):
            core.shape(row, "line start stop id")
            require(type(row["line"]) is int and row["line"] == i and core.matches(core.ID, row["id"])
                    and type(row["start"]) is int and type(row["stop"]) is int
                    and 0 <= row["start"] < row["stop"] <= 2048)


def verify(data: bytes, doc: dict) -> None:
    plan = doc["projection"]
    member = project(data, doc["source"], doc["pages"], edition=plan["edition"],
                     captions=plan["captions"], holds=plan["holds"], legacy=[m["record"] for m in plan["legacy"]])
    expected, = member["documents"].values()
    require(canonical(doc) == canonical(expected))
