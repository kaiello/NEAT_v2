"""R71. Qualified routes and original readback under a trusted whole-release grant."""
from dataclasses import dataclass
from hashlib import sha256
from typing import Callable

from neat import core
from neat.core import require
from neat.store import MAX_BYTES
from tools.etl.hybrid import bridge, native


@dataclass(frozen=True)
class Adapter:
    """The upstream verifier checks every anchor. The reader returns the actual version and bytes."""
    engine: native.Native
    digest: str
    read: Callable[[], bytes]
    verify: Callable[[dict], bool]
    original: Callable[[str, dict], tuple[dict, bytes]]
    volume: bool = False

    def current(self, who: str) -> dict:
        active = self.engine.current(who)
        native.check(self.engine.head, active, who)
        require(core.matches(core.ID, self.digest) and active["build"] in
                {core.identify(schema, self.digest) for schema in bridge.schemas(self.volume)})
        return active

    def _project(self, who: str) -> dict:
        head = self.current(who)
        manifest = self.read()
        require(self.current(who) == head)
        index, _, edges = bridge.project(manifest, self.digest, self.verify, volume=self.volume)
        require(self.current(who) == head and edges == self.engine.edges)
        require(all(index[k] == head[k] for k in ("scope", "edition", "build")))
        return index

    def _bytes(self, who: str, ref: dict) -> bytes:
        head = self.current(who)
        observed, raw = self.original(who, dict(ref))
        require(observed == ref and type(raw) is bytes and raw and sha256(raw).hexdigest() == ref["sha256"])
        require(not self.volume or len(raw) <= MAX_BYTES)
        require(self.current(who) == head)
        return raw

    def snapshot(self, who: str) -> dict:
        index = self._project(who)
        for ref in index["sources"].values():
            self._bytes(who, ref)
        return index

    def _eligible(self, who: str) -> None:
        # The qualified printed edges live on indexed segments, outside graph.resolve.
        head = self.current(who)
        with self.engine.driver.session(default_access_mode="READ") as session:
            session.execute_read(self.engine._eligible, who)
        require(self.current(who) == head)

    def path(self, who: str, index: dict, key: str) -> tuple[str, list[str], list[dict]]:
        require(self.snapshot(who) == index)
        self._eligible(who)
        decision, keys = bridge.route(index, self.engine.edges, key)
        if decision in ("ambiguous", "abstained"):
            return decision, keys, []
        if len(keys) > 3:
            return "abstained", [], []
        assets = {a["key"]: a for a in index["assets"]}
        path = [dict(id=assets[k]["id"], via="REDIRECT" if i else "DIRECT",
                     evidence=[p["id"] for p in assets[k]["parts"]]) for i, k in enumerate(keys)]
        return decision, keys, path

    def reopen(self, who: str, eid: str, params: dict) -> tuple[bytes, dict]:
        head = self.current(who)
        core.shape(params, "edition generation build document page")
        require(all(params[k] == str(head[k]) for k in ("edition", "generation", "build")))
        index = self._project(who)
        # The qualified segment ID commits to the asset and every locator field,
        # including caption occurrence. Only the pinned manifest can resolve it.
        found = [p for a in index["assets"] for p in a["parts"] if p["id"] == eid]
        require(len(found) == 1 and params["document"] == found[0]["document"]
                and params["page"] == str(found[0]["page"]))
        self._eligible(who)
        return self._bytes(who, index["sources"][found[0]["document"]]), head
