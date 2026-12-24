"""R71. An independent parser hands off one synthetic book and its checked manifest."""
from copy import deepcopy
from hashlib import sha256
from itertools import batched

from neat import core
from neat.core import require
from tools.etl import pipeline
from tools.etl.hybrid import native, qualified
from tools.etl.hybrid.test_import import fixture
from .normalized import Adapter


def _extract() -> tuple[bytes, bytes]:
    from neat.fixtures import _draw
    from tools.assets8a.inventory import inventory

    doc = fixture()
    assets = doc["assets"]
    for n in range(1, 101):
        assets.append(dict(key=f"cabinet {n}", kind="text",
                           parts=[dict(quote=f"Cabinet {n} stores paper cards.")]))
    assets.append(dict(key="beacon note", kind="text",
                       parts=[dict(quote="The amber lamp stays on before startup.")]))
    groups = list(batched(assets, 4))
    sheets = [(f"P-{n}", [a["parts"][0]["quote"] for a in group])
              for n, group in enumerate(groups, 1)]
    pdf = _draw(sheets)
    doc["pages"] = len(sheets)
    ref = doc["source"]
    ref["sha256"] = sha256(pdf).hexdigest()
    # Check every page in bounded parser windows, including both captions on page one.
    for window in batched(range(1, len(sheets) + 1), 16):
        data = inventory(pdf, doc["scope"], doc["edition"], doc["document"], ref["version"], list(window))
        require(data["sha256"] == ref["sha256"] and data["page_count"] == len(sheets))
        occurrences = {a["caption"]: a["id"] for a in data["assets"]}
        for n, page in zip(window, data["pages"], strict=True):
            label, lines = sheets[n-1]
            require(page["page"] == n and page["label"] == label and page["method"] == "native")
            require([r["text"] for r in page["lines"]] == ["Page " + label] + lines)
            for i, asset in enumerate(groups[n-1], 2):
                part, = asset["parts"]
                part.update(page=n, label=label, line=i, method="native",
                            occurrence=occurrences.get(part["quote"]))
    return core.canonical(doc), pdf


def build(graph) -> tuple[Adapter, bytes]:
    """Use the caller's initialized E5 process. The parser exits before indexing."""
    with pipeline.processes(1) as worker:
        raw, pdf = worker.submit(_extract).result()
    approved = core.decode(raw)
    digest = sha256(raw).hexdigest()
    head = dict(scope="test", edition="r1", generation=1, build=core.identify("qualified/v1", digest),
                access=dict(read=["reader", "limited"], source=["reader"]))
    head["ticket"] = core.identify("ticket", head)

    def current(who):
        require(who in head["access"]["read"])
        return deepcopy(head)

    def verify(doc):
        return doc == approved and sha256(pdf).hexdigest() == approved["source"]["sha256"]

    def original(who, ref):
        native.check(head, current(who), who)
        require(ref == approved["source"])
        return dict(approved["source"]), pdf

    engine, index = qualified.load(graph, current, "reader", digest, lambda: raw, verify)
    counts = engine.build()
    require((counts["pages"], counts["assets"], counts["passages"]) == (27, 105, 105))
    adapter = Adapter(engine, digest, lambda: raw, verify, original)
    require(adapter.snapshot("reader") == index)
    return adapter, pdf
