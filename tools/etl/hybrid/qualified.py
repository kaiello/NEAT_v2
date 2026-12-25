"""R03/R07/R11. Offline index stage for an already reviewed, normalized projection."""
from itertools import batched
from typing import Callable

from neat import core
from neat.core import require
from tools.etl import embeddings
from . import bridge, native


def load(graph, current: Callable[[str], dict], who: str, digest: str,
         read: Callable[[], bytes], verify: Callable[[dict], bool], *, volume: bool = False) -> tuple[native.Native, dict]:
    """Run in the E5 process. Upstream owns the head, read access and source validation."""
    head = current(who)
    native.check(head, head, who)
    require(core.matches(core.ID, digest) and head["build"] in
            {core.identify(schema, digest) for schema in bridge.schemas(volume)})
    index, occurrences, edges = bridge.project(read(), digest, verify, volume=volume)
    require(all(index[k] == head[k] for k in ("scope", "edition", "build")))
    vectors = {}
    for parts in batched((p for a in index["assets"] for p in a["parts"]), 30):
        native.check(head, current(who), who)
        result = embeddings.encode([p["quote"] for p in parts])
        for p, row in zip(parts, result["rows"], strict=True):
            require(p["quote_sha256"] == row["sha256"])
            vectors[p["id"]] = row["vector"]
    native.check(head, current(who), who)
    graph.prepare(index, head["ticket"], head["access"]["read"])
    return native.Native(graph, current, head, index, vectors, occurrences, operator=who, edges=edges), index


def resolve(engine: native.Native, index: dict, who: str, key: str, *, edition: str, generation: int):
    """Verified route only. Original reopening stays with the upstream Source adapter."""
    result = engine.compare(who, key, edition=edition, generation=generation)
    require(index["build"] == engine.pin["build"])
    decision, keys = bridge.route(index, engine.edges, key)
    if decision != "abstained":
        require(result.ranks["hybrid"][:1] == [key])
    native.check(engine.head, engine.current(who), who)
    return decision, keys
