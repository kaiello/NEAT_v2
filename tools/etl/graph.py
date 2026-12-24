"""R04/R07/R11. Local graph double and pre-activation path checks."""
from collections.abc import Callable

from neat import core, graph, handlers, query
from neat.store import LocalStore


class LocalGraph:
    """Keep the validated projection per immutable ticket across CLI processes."""

    def __init__(self, store: LocalStore):
        core.require(isinstance(store, LocalStore))
        self.store = store

    def prepare(self, index: dict, ticket: str, readers: list[str]) -> None:
        pin, grants, rows, proof = graph._plan(index, ticket, readers)
        state = dict(generation=1, pin=pin, grants=grants, rows=rows, proof=proof)
        state["digest"] = core.identify("etl-graph", state)
        pk = "ETL-GRAPH#" + ticket
        self.store.cas(pk, 0, state)
        core.require(core.canonical(self.store.read(pk)) == core.canonical(state))

    def run(self, statement: str, *, pin: dict, reader: str, key: str):
        """Supply the row shape consumed by graph._read, checking each hop."""
        state = self.store.read("ETL-GRAPH#" + pin["ticket"])
        if state is None:
            return
        digest = state.pop("digest")
        core.require(digest == core.identify("etl-graph", state))
        if state["pin"] != pin or reader not in state["grants"]:
            return
        for row in state["rows"]:
            if row["key"] == key:
                support = row["evidence"]
                yield dict(asset=row, support=support, pages=row["pages"],
                           positions=list(range(len(support))), via=row["via"],
                           target=row["target"], anchor=support[0] if row["via"] else None)

    def resolve(self, scope: str, build: str, edition: str, ticket: str,
                subject: str, key: str) -> list[dict]:
        if not (graph._identifier(ticket) and graph._identifier(build)
                and all(isinstance(s, str) and s.strip() for s in (scope, edition, subject, key))):
            return []
        pin = dict(scope=scope, build=build, edition=edition, ticket=ticket)
        return graph._walk(self, pin, graph._grant(ticket, subject), key)


class Checked:
    """Read every staged path before core.publish can switch the active head."""

    def __init__(self, backend: LocalGraph | graph.NeoGraph,
                 before_activation: Callable[[dict, str, list[str]], None] | None = None):
        self.graph = backend
        self.before_activation = before_activation

    def prepare(self, index: dict, ticket: str, readers: list[str]) -> None:
        self.graph.prepare(index, ticket, readers)
        if readers:
            rt = handlers.Runtime(None, index["scope"], self.graph)
            head = dict(build=index["build"], edition=index["edition"], ticket=ticket)
            subject = "reader" if "reader" in readers else readers[0]
            for asset in index["assets"]:
                query.authorized_path(rt, head, subject, index, asset["key"])
        if self.before_activation:
            self.before_activation(index, ticket, readers)
