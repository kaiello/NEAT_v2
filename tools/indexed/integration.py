"""R71. Synthetic handler checks for a sealed ticket and its separate v2 import."""
from base64 import b64decode
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from unittest.mock import patch

from neat import core, handlers, query
from neat.core import require
from neat.local_client import ask, open_source
from tools.etl import pipeline, release
from tools.etl.hybrid import qualified
from . import __main__ as cli
from .cases import BENCH, DOCUMENTS, REVIEW
from .grading import grade
from .normalized import Adapter
from .reader import Reader


def _read(rt, originals, question, expected, who="reader"):
    result = ask(rt, question, who=who)
    require(result["status"] in ("verified", "sources"))
    rows = result["evidence"]
    require([(p["document"], p["page"], p["quote"]) for p in rows] == expected)
    for part in rows:
        doc, link = part["document"], part["link"]
        raw = originals[doc]
        require(result["sources"][doc]["sha256"] == sha256(raw).hexdigest())
        for span, code, data in ((None, 200, raw), ("bytes=5-23", 206, raw[5:24])):
            response = open_source(rt, link, span, who)
            require(response["statusCode"] == code and b64decode(response["body"], validate=True) == data)
        other = "guide" if doc == "atlas" else "atlas"
        wrong = link.replace("document=" + doc, "document=" + other)
        require(open_source(rt, wrong, who=who)["statusCode"] == 404)
    return result


def _alterations(result):
    # Rekey the evidence, its path and URL consistently. The independently
    # pinned public locator must still reject the changed offset.
    case = BENCH[7]
    require(grade(case, result, indexed=True)["matched"])
    for change in (dict(header="d"*64), dict(part_role="caption"), dict(origin="printed_caption"),
                   dict(region=[0, 0, 1, 1]), dict(occurrence=None), dict(cells=["Lens caps", "2"])):
        wrong = deepcopy(result)
        wrong["evidence"][1].update(change)
        require(not grade(case, wrong, indexed=True)["matched"])
    wrong = deepcopy(result)
    row = wrong["evidence"][1]
    old = row["id"]
    row["start"] += 1
    row["end"] += 1
    anchor = {k: row[k] for k in ("page", "label", "line", "method", "quote", "index", "start", "end",
                                  "text_sha256", "document")}
    row["id"] = core.identify("evidence", row["asset_id"], anchor)
    row["link"] = row["link"].replace(old, row["id"])
    wrong["hits"][0]["path"][0]["evidence"][1] = row["id"]
    require(not grade(case, wrong, indexed=True)["matched"])


def _import(rt, registry, originals):
    # The approved input is the verified synthetic release. Imported IDs and
    # grant checks stay in their own build domain.
    raw = core.canonical(registry.bundle)
    digest = sha256(raw).hexdigest()
    head = dict(scope=rt.scope, edition="r1", generation=1, build=core.identify("qualified/v2", digest),
                access=dict(read=["reader", "limited"], source=["reader"]))
    head["ticket"] = core.identify("ticket", head)
    refs = registry.index["sources"]

    def current(who):
        require(query.current(rt, who) == registry.head)
        return deepcopy(head)

    def verify(doc):
        return doc == registry.bundle and all(sha256(originals[k]).hexdigest() == v["sha256"]
                                              for k, v in refs.items())

    def original(who, ref):
        require(query.current(rt, who, source=True) == registry.head)
        key, = [k for k, pinned in refs.items() if pinned == ref]
        return dict(refs[key]), originals[key]

    engine, _ = qualified.load(rt.graph, current, "reader", digest, lambda: raw, verify)
    engine.build()
    return replace(rt, indexed=Reader(Adapter(engine, digest, lambda: raw, verify, original)))


def run(rt):
    from .reader import attach

    base = rt.indexed.adapter.runtime
    require(base.indexed is None)
    originals = {k: v[0] for k, v in pipeline._fixture("r1").items()}
    registry = release.registry(base, "first", "reader", edition="r1", generation=1)
    require(len(registry.entries) == 17)
    table = [("atlas", 4, "Table T7: Service kit."), ("atlas", 4, "Foam pads 3")]
    question = BENCH[7].question
    result = _read(rt, originals, question, table)
    _alterations(result)
    caption, pads = result["evidence"]
    require(pads["header"] == caption["id"] and pads["occurrence"] == caption["occurrence"])
    engine = rt.indexed.adapter.engine
    row = engine.rows[registry.head["ticket"] + ":" + pads["id"]]
    with patch.dict(row, header=pads["id"]):
        require(open_source(rt, pads["link"])["statusCode"] == 404)
    route = [("guide", 1, "latch service: See F21A."), ("atlas", 1, "Figure F21A: Closed latch."),
             ("atlas", 2, "Figure F21A (continued): Locking pin on the closed latch.")]
    direct = _read(rt, originals, DOCUMENTS[0].question, route)
    require(grade(DOCUMENTS[0], direct, indexed=True)["matched"])
    imported = _import(base, registry, originals)
    routed = _read(imported, originals, DOCUMENTS[0].question, route)
    require([p["part_role"] for p in routed["evidence"]] == ["passage", "caption", "continuation"])
    require([n["via"] for n in routed["hits"][0]["path"]] == ["DIRECT", "REDIRECT"])
    require(open_source(imported, direct["evidence"][0]["link"])["statusCode"] == 404)
    imported_link = routed["evidence"][0]["link"]
    require(open_source(rt, imported_link)["statusCode"] == 404)
    for case in (DOCUMENTS[1], DOCUMENTS[2], REVIEW[3], BENCH[7]):
        require(ask(imported, case.question) == dict(status="abstained"))
    require(ask(imported, "Find F21") == dict(status="ambiguous", candidates=["F21A", "F21B"]))
    mixed = _read(imported, originals, "Open image I8 and table T7", [
        ("atlas", 3, "Image I8: Alignment target."), table[0], ("atlas", 4, "Lens caps 2"), table[1]])
    require([p["part_role"] for p in mixed["evidence"]] == ["caption", "caption", "row", "row"])
    require(not any("cells" in p for p in mixed["evidence"]))
    old = pads["link"]
    for generation, who, denied in ((2, "reader", "limited"), (3, "next", "reader")):
        handlers.index(dict(build=registry.head["build"], expected=generation-1,
                            access=dict(read=[who], source=[who])), None, runtime=rt)
        require(ask(rt, question) == dict(status="withheld"))
        require(open_source(rt, old)["statusCode"] == 404)
        require(open_source(imported, imported_link)["statusCode"] == 404)
        rt = attach(base, "first", operator=who)
        fresh = _read(rt, originals, question, table, who)
        require(fresh["generation"] == generation and open_source(rt, old, who=who)["statusCode"] == 404)
        old = fresh["evidence"][1]["link"]
        require(ask(rt, question, who=denied) == dict(status="withheld"))
        require(open_source(rt, old, who=denied)["statusCode"] == 404)
    return dict(owners=17, supported=6, reopened=16, ranges=16, altered=7, rotations=2)


if __name__ == "__main__":
    with cli.session(True, False) as reader:
        print(core.canonical(run(reader)).decode())
