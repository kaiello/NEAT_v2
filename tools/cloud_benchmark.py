"""R69. Time the default exact-key Search handler on synthetic stage r1."""
import json
from math import ceil
import os
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


def measure(report: dict) -> None:
    if sys.platform != "linux" or len(sys.argv) != 1:
        raise ValueError("expected Linux and no arguments")
    import resource
    from neat import core, demo, handlers
    from neat.connection import local_graph
    from neat.local_client import request
    from neat.store import LocalStore
    from tools.cloud_evidence import STAGE, observe

    event = dict(request("reader"), httpMethod="POST", body=json.dumps({"question": "Show B23(J)"}))
    report["stage"] = "graph"
    with TemporaryDirectory() as root, local_graph() as graph:
        report["stage"] = "publish"
        rt = handlers.Runtime(LocalStore(root), "stage", graph, "local", "local")
        build = demo.build(rt, "r1")
        pins = demo.promote(rt, build, 0, access={"read": ["reader"], "source": ["reader"]})
        demo.check(pins == dict(edition="r1", generation=1, build=build))
        report["stage"] = "search"
        calls = []
        for _ in range(21):
            start = perf_counter_ns()
            response = handlers.search(event, None, runtime=rt)
            calls.append((start, perf_counter_ns(), response))

        # Verify all responses after timing, including both full Source reads per request.
        report["stage"] = "readback"
        index, raw = core.load(rt.store, rt.scope, build)
        item = observe(index["scope"], index["edition"], raw)
        demo.check(index["source"]["sha256"] == item["sha256"])
        reads = 0
        for _, _, response in calls:
            demo.check(response["statusCode"] == 200)
            got = json.loads(response["body"])
            demo.check(got["status"] == "verified" and got["candidates"] == ["B23(J)"])
            demo.check([hop["via"] for hop in got["path"]] == ["DIRECT"])
            demo.check(all(got[k] == v for k, v in pins.items()) and got["scope"] == rt.scope)
            demo.check(got["source"] == {k: index["source"][k] for k in ("version", "sha256")})
            demo.check([(p["asset"], p["page"], p["label"]) for p in got["evidence"]]
                       == [("B23(J)", 3, "B-1"), ("B23(J)", 4, "B-2")])
            reads += len(demo.inspect(rt, got))
        report["stage"] = "cleanup"

    warm = sorted((end - start) // 1000 for start, end, _ in calls[1:])
    report.update(stage="done", passed=item == STAGE, input=item, matches_pin=item == STAGE,
                  readbacks=reads, warm_n=len(warm),
                  cold_us=(calls[0][1] - calls[0][0]) // 1000,
                  warm_p50_us=int(median(warm)), warm_p95_us=warm[ceil(0.95 * len(warm)) - 1],
                  warm_searches_per_second=round(len(warm) * 1e9 / (calls[-1][1] - calls[1][0]), 2),
                  process_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == "__main__":
    report = dict(stage="setup", passed=False)
    with os.fdopen(os.dup(1), "w", encoding="ascii") as output, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            measure(report)
        except Exception:
            raise SystemExit(2) from None
        finally:
            print(json.dumps(report, sort_keys=True), file=output)
    raise SystemExit(0 if report["passed"] else 1)
