"""R70. Check raw native retrieval while a duplicate-heavy edition remains indexed."""
from hashlib import sha256
from itertools import batched

from neat import core
from neat.core import require
from tools.etl import pipeline as etl
from . import qualified


def _extract(edition: str) -> bytes:
    from neat.extract import extract
    from neat.fixtures import _draw

    filler = "Three unused shelves."
    quotes = (["Copper control panel."] * 36 + [filler] * 28 if edition == "r1" else
              ["Copper panel with a pair of amber switches.", filler])
    sheets = [(f"M-{n}", lines) for n, lines in enumerate(batched(quotes, 4), 1)]
    raw = _draw(sheets)
    assets = []
    for n, ((label, lines), page) in enumerate(zip(sheets, extract(raw), strict=True), 1):
        require(page == dict(method="native", lines=["Page " + label, *lines]))
        for i, quote in enumerate(lines, 2):
            part = dict(page=n, label=label, line=i, method="native", quote=quote, occurrence=None)
            assets.append(dict(key=f"{edition}-{len(assets) + 1}", kind="text", parts=[part]))
    source = dict(key=f"sources/panels/{edition}/book.pdf", version=edition, sha256=sha256(raw).hexdigest())
    return core.canonical(dict(schema="qualified/v1", scope="panels", edition=edition, document="book",
                               source=source, pages=len(sheets), assets=assets, links=[]))


def _measure(previous: tuple[dict, dict], current: tuple[dict, dict]) -> dict:
    old, neighbors = previous
    lexical, vector = current
    # Lucene scores depend on the edition. Only the identical E5 profiles share a scale.
    require(set(old) == {f"r1-{i}" for i in range(1, 37)})
    require(len(neighbors) == 32 and neighbors.keys() <= old.keys())
    require(set(lexical) == set(vector) == {"r2-1"})
    require(min(neighbors.values()) > vector["r2-1"])
    return dict(old_matches=len(old), stronger_vectors=len(neighbors),
                current_fulltext=True, current_vector=True)


def exercise(graph) -> dict:
    editions = ("r1", "r2")
    with etl.processes(1) as parser:
        manifests = list(parser.map(_extract, editions))

    def current(_):
        return head.copy()  # Both engines consult the same changing active head.

    engines, scores = [], []
    for generation, (edition, raw) in enumerate(zip(editions, manifests, strict=True), 1):
        digest = sha256(raw).hexdigest()
        head = dict(scope="panels", edition=edition, generation=generation,
                    build=core.identify("qualified/v1", digest), access=dict(read=["reader"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        engine, _ = qualified.load(graph, current, "reader", digest, lambda: raw,
                                   lambda m: core.canonical(m) == raw)
        engine.build()
        engines.append(engine)
        result = engine.compare("reader", "Copper control panel", edition=edition, generation=generation)
        scores.append((result.scores["fulltext"], result.scores["vector"]))
    old, active = engines
    require(old.text != active.text and old.profile == active.profile)
    with graph.driver.session(default_access_mode="READ") as session:
        old._schema(session)  # Metadata only. No retired-edition search after cutover.
    return _measure(*scores)
