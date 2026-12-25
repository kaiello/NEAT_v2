"""Synthetic application acceptance. Never read input paths or external questions."""
from base64 import b64decode
from collections import Counter
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import logging
from time import perf_counter
from urllib.parse import urlsplit, parse_qs

from neat import core
from neat.core import require
from neat.local_client import ask, open_source
from tools.etl import embeddings
from tools.etl.hybrid.standalone import sandbox
from . import reader, sample
from .contract import Review, compile_review


def _pair(rt, link, pdf, page):
    url = urlsplit(link)
    require(url.fragment == f"page={page}" and parse_qs(url.query)["page"] == [str(page)])
    for code, value, expected in ((200, None, pdf), (206, "bytes=23-77", pdf[23:78])):
        result = open_source(rt, link, value)
        require(result["statusCode"] == code and b64decode(result["body"], validate=True) == expected)
        if value:
            require(result["headers"]["Content-Range"] == f"bytes 23-77/{len(pdf)}")


def _deny(rt, link, who="reader"):
    for value in (None, "bytes=23-77"):
        result = open_source(rt, link, value, who)
        require(result["statusCode"] == 404 and not result.get("isBase64Encoded"))


def _verify(s, rt, result, key, page, i, j, expected):
    from . import fixture as f
    require(result["status"] == "verified" and result["candidates"] == [key])
    require(all(result[k] == s.head[k] for k in ("scope", "edition", "generation", "build")))
    require(result["sources"] == {"ledger": dict(version="v1", sha256=sha256(s.pdf).hexdigest())})
    row, = result["evidence"]
    p = row["proof"]
    cell = p["cell"]
    span = f.MERGED.get((page, i, j), (i, i+1, j, j+1))
    require(tuple(cell["span"]) == span and (row["quote"], tuple(cell["box"])) == f.truth(page)[span])
    require(row["quote"] == expected == cell["text"] and row["line"] == span[0]+1)
    require(row["kind"] == "table" and row["part_role"] == "cell" and row["role"] == "support")
    require(row["asset"] == key and row["document"] == "ledger" and row["page"] == page
            and row["index"] == page-1 and row["label"] == f"S-{page}")
    require(result["path"] == [dict(id=row["asset_id"], via="DIRECT", evidence=[row["id"]])])
    require(p["review"] == s.review.digest and p["unit"] == "kg")
    require(p["row"]["position"] == i and tuple(p["row"]["path"]) == f.ROWS[page][i-2])
    require(p["column"]["position"] == j and tuple(p["column"]["path"]) == f.COLS[j-2])
    for h, (u, v) in zip(p["row"]["headers"] + p["column"]["headers"],
                         ((i, 0), (i, 1), (0, j), (1, j)), strict=True):
        a, b, c, d = h["span"]
        require(a <= u < b and c <= v < d and (h["text"], tuple(h["box"])) == f.truth(page)[a, b, c, d])
    require((p["footnote"] or {}).get("text") == (f.NOTE if expected == "22*" else None))
    require(p["condition"] == ("blue bins" if expected == "22*" else None))
    require((p["span_scope"] or {}).get("text") == (f.SPAN_RULE if (page, i, j) in f.MERGED else None))
    require(p["state"] == ("range" if expected == "30-35" else "value"))
    require(bool(p["previous"]) == (page == 5) and p["caption"] != row["id"])
    require(urlsplit(row["link"]).path.endswith("/" + row["id"]))
    _pair(rt, row["link"], s.pdf, page)
    return cell["id"], row["link"]


def _exercise(s, rt):
    from .cases import cases, NEGATIVES
    counts, ids, links = Counter(), {}, set()
    for key, n, i, j, expected, questions in cases():
        results = [ask(rt, q, edition="r1", generation=1) for q in questions]
        require(results[0] == results[1])
        for result in results:
            if expected in (None, "blank", "-"):
                state = {None: "absent", "blank": "blank", "-": "dash"}[expected]
                require(result == dict(status="abstained", disposition=state))
                counts[state] += 1
            else:
                cell, link = _verify(s, rt, result, key, n, i, j, expected)
                ids[n, i, j] = cell
                links.add(link)
                counts["pairs"] += 1
    require(counts == dict(absent=2, blank=4, dash=4, pairs=86))
    require(len(links) == 43 and len(set(ids.values())) == 41)
    require(ids[4, 4, 2] == ids[4, 4, 3] and ids[4, 4, 5] == ids[4, 5, 5])
    for q in NEGATIVES:
        result = ask(rt, q)
        require(result["status"] == "abstained" and result.keys() <= {"status", "disposition"})
        counts["negatives"] += 1
    for x in ("Dry (kg)/Low", "Dry (kg)/High", "Wet (kg)/Low", "Wet (kg)/High"):
        result = ask(rt, f"XY T8 | X {x} | Y North/Oak | page 5")
        require(result["status"] == "ambiguous" and result["clarification"] is True
                and set(result) == {"status", "clarification", "prompt"})
        counts["duplicates"] += 1
    return counts, sorted(links)


def _controls(s, rt, links):
    q = "XY T8 | X Dry (kg)/Low | Y West/Lime"
    a = ask(rt, q)
    link = a["evidence"][0]["link"]
    require(a == ask(rt, "In table T8, what is the value for row West/Lime and column Dry (kg)/Low?"))
    require(ask(s.rt, "How many items in table T8?")["status"] == "abstained")
    require(ask(rt, q, review=True) == dict(status="invalid"))
    withheld = dict(status="withheld")
    before = s.fetches
    for pins in (dict(edition="r2"), dict(generation=2), dict(who="unknown"), dict(who="limited")):
        require(ask(rt, q, **pins) == withheld)
    _deny(rt, link, "limited")
    require(s.fetches == before)
    for field, value in (("edition", "r2"), ("page", "5"), ("document", "other"),
                         ("generation", "2"), ("build", "d"*64)):
        old, = parse_qs(urlsplit(link).query)[field]
        _deny(rt, link.replace(f"{field}={old}", f"{field}={value}"))
    _deny(rt, link.replace(a["evidence"][0]["id"], "0"*64))
    require(open_source(rt, link, "bytes=9900000-")["statusCode"] == 416)
    for field, value in (("allowed", False), ("ref", dict(s.ref, version="v2")),
                         ("pdf", s.pdf+b"changed"), ("memo", s.memo+b" ")):
        original = getattr(s, field)
        setattr(s, field, value)
        require(ask(rt, q) == withheld)
        _deny(rt, link)
        setattr(s, field, original)
    # A less permissive, separately pinned review exercises blocked competitors.
    doc = core.decode(s.memo)
    p4, p5, p6 = doc["fragments"]
    p4["cells"]["r2c2"]["state"] = p5["cells"]["r2c2"]["state"] = "blocked"
    p6["cells"]["r0c4"]["state"] = "unresolved"
    raw = core.canonical(doc)
    pin = "047c973692b3ca0855f95a3692e7dc680daf730507bdd65f471012eff9ad6ca8"
    proposed = replace(s.review, read=lambda: raw, digest=pin)
    require(ask(reader.enable(s.rt, review=proposed), q) == withheld)
    stricter = Review(pin, lambda: raw, lambda ticket, h: ticket == s.head["ticket"] and h == pin)
    reader.stage(s.rt, stricter, operator="reader")
    limited = reader.enable(s.rt, review=stricter)
    require(ask(limited, q) == dict(status="abstained", disposition="blocked"))
    require(ask(limited, "XY T9 | X Wet (kg)/Low | Y Bay/Birch") ==
            dict(status="abstained", disposition="unresolved"))
    require(ask(limited, "XY T8 | X Dry (kg)/Low | Y North/Oak")["status"] == "ambiguous")
    _deny(limited, link)
    page = ask(limited, "Show table T8")
    require(page == ask(s.rt, "Show table T8") and page["status"] == "sources")
    require([p["page"] for p in page["evidence"]] == [4, 5])
    for part in page["evidence"]:
        _pair(limited, part["link"], s.pdf, part["page"])
    s.active["access"]["source"] = []
    s.active["generation"] += 1
    del s.active["ticket"]
    s.active["ticket"] = core.identify("ticket", s.active)
    require(ask(rt, q) == withheld)
    for prior in links:
        _deny(rt, prior)
    return dict(revoked=len(links), page_pairs=len(page["evidence"]))


def run() -> dict:
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    embeddings.initialize()
    with sandbox() as graph:
        s = sample.Sample(graph)
        for _ in range(2):
            reader.stage(s.rt, s.review, operator="reader")
        rt = reader.enable(s.rt, review=s.review)
        start = perf_counter()
        stats, links = _exercise(s, rt)
        elapsed = perf_counter() - start
        return dict(stats, **_controls(s, rt, links), exercise_ms=round(1000 * elapsed))


if __name__ == "__main__":
    print(core.canonical(run()).decode())
