"""R69. Keep only bounded observations from the public synthetic commands."""
from hashlib import sha256

from neat.core import ID, canonical, matches, require, shape


# Independent of the PDF generator. SHA-256 mirrors tests.relay_gate.PINS["stage"]["r1"][None].
STAGE = dict(id="stage", edition="r1", size=23112,
             sha256="dba1b67b79a2e8e3a16b44d108e7a283cf5e8adc08af082b0c2f2c7d182baaf5")


def _integer(value, limit, minimum=1):
    require(type(value) is int and minimum <= value <= limit)
    return value


def _input(item, name, edition):
    shape(item, "id edition size sha256")
    require((name, edition) in (("stage", "r1"), ("pavilion/manual", "r1"), ("pavilion/manual", "r2")))
    require(item["id"] == name and item["edition"] == edition and matches(ID, item["sha256"]))
    _integer(item["size"], 64 * 1024 * 1024)
    return item


def observe(name: str, edition: str, raw: bytes) -> dict:
    item = dict(id=name, edition=edition, size=len(raw), sha256=sha256(raw).hexdigest())
    return _input(item, name, edition)


def _fixed(row, expected):
    # JSON types must match too. Python alone treats True, 1 and 1.0 as equal.
    require(canonical(row) == canonical(expected))
    return row


def _benchmark(row, passed):
    item = _input(row["input"], "stage", "r1")
    require((item == STAGE) is passed and row["matches_pin"] is passed and row["passed"] is passed)
    require(row["stage"] == "done")
    keys = "cold_us warm_n warm_p50_us warm_p95_us process_peak_rss_kib readbacks"
    result = {k: _integer(row[k], 2**53 - 1) for k in keys.split()}
    rate = row["warm_searches_per_second"]
    require(type(rate) in (int, float) and 0 < rate <= 1e9)
    require(result["warm_n"] == 20 and result["readbacks"] == 42
            and result["warm_p50_us"] <= result["warm_p95_us"])
    return dict(result, warm_searches_per_second=rate, input=item, matches_pin=passed)


def benchmark_mismatch(row):
    """Exit 1 can still document a completed run on mismatched bytes."""
    return _benchmark(row, False)


def _edition(row, edition, pages):
    expected = dict(complete=True, coverage_complete=True, relations_complete=True,
                    pages=pages, expected_pages=pages, page_pixels=pages, matched=11,
                    discovered=11, expected=11, verified_crops=9, fallbacks=2,
                    continuations=1, wrong_boxes=0)
    result = _fixed({k: row[k] for k in expected}, expected)
    result["input"] = _input(row["input"], "pavilion/manual", edition)
    for key in ("inventory_ms", "verification_ms"):
        result[key] = _integer(row[key], 86400000, minimum=0)
    for key in ("min_iou", "mean_iou"):
        require(type(row[key]) in (int, float) and .90 <= row[key] <= 1)
        result[key] = row[key]
    require(result["min_iou"] <= result["mean_iou"])
    return result


def aggregate(name, row):
    """Validate the named CLI response before admitting it to the receipt."""
    name = name.removesuffix("-O")
    if name == "benchmark":
        return _benchmark(row, True)
    if name == "smoke":
        history = [dict(generation=n, edition=e, pages=p, labels=["B-1", "B-2"])
                   for n, e, p in ((1, "r1", [3, 4]), (2, "r2", [4, 5]), (3, "r1", [3, 4]))]
        _fixed(row, dict(status="passed", graph_off_abstained=2, stale_links_withheld=2,
                         history=history, verified=dict(SEE_ALSO=2, REFERENCES=3, B16A=1, B16B=1,
                                                        B16C=1, T4=2, I4=1, marker=1)))
        return dict(generations=len(row["history"]), stale_links_withheld=row["stale_links_withheld"])
    if name == "synthetic":
        require(row["command"] == name and row["complete"] is True)
        shape(row["editions"], "r1 r2")
        editions = {e: _edition(row["editions"][e], e, n) for e, n in (("r1", 9), ("r2", 10))}
        return dict(command=name, complete=True, editions=editions)
    if name == "portable":
        item = _input(row["input"], "pavilion/manual", "r1")
        return _fixed(row, dict(command=name, input=item, pages=2, assets=2, relations=3,
                                pointer_bytes=_integer(row["pointer_bytes"], 2048),
                                validated_retry=True, single_page=True))
    require(name == "reader")
    calls = _integer(row["lanes"]["e5"]["scorer_calls"], 2**31 - 1)
    lane = dict(searches=3, reopened=6, regions=6, scorer_calls=0)
    return _fixed(row, dict(lanes=dict(lexical=lane, e5=dict(lane, scorer_calls=calls)),
                            denied=5, rollback=True, revoked=True, command="reader"))
