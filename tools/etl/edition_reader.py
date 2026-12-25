"""R07/R08/R15/R17. Exact local lookup and authenticated streaming. No network endpoint."""
from dataclasses import asdict, dataclass
from itertools import islice
from typing import Callable, Iterator

from neat import core, evidence as budget, handlers
from neat.core import require
from . import editions, source_blocks, volumes
from .editions import Plan, Release, Target


@dataclass(frozen=True)
class Reply:
    status: int
    headers: dict[str, str]
    body: Iterator[bytes]


def _authorize_address(plan: Plan, target: Target, check) -> None:
    for mid, m in plan.members.items():
        if (m.index["edition"] == target.edition and target.document in m.index["sources"]
                and m.ref["version"] == target.version):
            check(mid)


def _select(plan: Plan, request: dict, check) -> tuple[str, list[Target]]:
    core.shape(request, "targets follow")
    rows, follow = request["targets"], request["follow"]
    require(type(rows) is list and 1 <= len(rows) <= (1 if follow else 3) and type(follow) is bool)
    picks = []
    for row in rows:
        if type(row) is dict and set(row) == {"key"}:
            require(type(row["key"]) is str and 0 < len(row["key"]) <= 240)
            for k in plan.members:  # Never pick a surviving edition by filtering out denied ones.
                check(k)
            matches = [t for t in plan.assets if t.key == row["key"]]
            if len(matches) != 1:
                return ("ambiguous" if matches else "abstained"), []
            target, = matches
        else:
            target = Target.pinned(row)
            _authorize_address(plan, target, check)
            if target not in plan.assets:
                return "abstained", []
        check(plan.assets[target][0])
        picks.append(target)
    if follow:
        if picks[0] not in plan.links:
            return "abstained", []
        target = plan.links[picks[0]]
        check(plan.assets[target][0])
        picks.append(target)
    # Count every version, even if two editions use the same printed key.
    windows = budget.passages(plan.assets[t][1] for t in picks)
    if next(islice(windows, budget.RERANK, None), None) is not None:
        return "abstained", []
    return "verified", picks


def _locator(live: Release, who: str, m: editions.Member, p: dict) -> str:
    return p["id"] + core.identify("edition-source", live.head["ticket"], who, m.ref, p["id"], p["page"])


@dataclass(frozen=True)
class Reader:
    live: Release
    session: Callable[[], tuple[str, str]]  # Trusted local scope and subject, never request fields.

    def _begin(self):
        scope, who = self.session()
        require(core.matches(r"[A-Za-z0-9-]{1,96}", who))
        live, head = self.live, self.live.head
        require(scope == head["scope"])
        allowed = [mid for mid, g in head["access"].items() if who in g["source"]]
        require(allowed)

        def check(mid):
            require(self.session() == (scope, who))
            live.current(mid, who)

        check(allowed[0])
        record = editions.root(live.store, head["build"], head["seal"], live.raw)
        plan = editions.parse(live.raw, head["build"])
        check(allowed[0])
        return who, check, record, plan

    def _member(self, who, check, record, plan, mid):
        """Verify this edition and all its typed graph evidence under this reader's grant."""
        check(mid)
        m = plan.members[mid]
        require(volumes.check(self.live.store, mid, record["seals"][mid]) == m.raw)
        check(mid)
        engine = self.live.engines[mid]
        require(engine.head == editions._ticket(self.live.head, mid, m, record["seals"][mid]))
        with engine.driver.session(default_access_mode="READ") as session:
            engine._schema(session)
            session.execute_read(engine._eligible, who)
        check(mid)
        return m, record["receipts"][mid]

    def ask(self, question: str) -> dict:
        """Search across the current authorized member editions, using private locators."""
        from . import collection_search
        try:
            result = collection_search.ask(self, question)
            # Navigation is explicit only. No NLQ may upgrade it to support.
            if any(r.get("binding", {}).get("kind", "native") != "native"
                   for r in result.get("evidence", [])):
                return dict(status="abstained")
            return result
        except Exception:
            return dict(status="withheld")

    def discover(self, pin: dict) -> dict:
        """One exact authorized overlay step. Never participates in ranking or follow."""
        try:
            _, check, _, plan = self._begin()
            source = Target.pinned(pin)
            _authorize_address(plan, source, check)
            target = (plan.discovery or {}).get(source)
            if target is None:
                return dict(status="abstained")
            owners = [plan.assets[t][0] for t in (source, target)]
            check(owners[1])
            result = self.search(dict(targets=[asdict(source), asdict(target)], follow=False))
            require(result["status"] == "verified" and len(result["evidence"]) == 2)
            for mid in owners:
                check(mid)
            return dict(status="discovery", evidence=[dict(p, role="discovery") for p in result["evidence"]])
        except Exception:
            return dict(status="withheld")

    def search(self, request: dict) -> dict:
        try:
            who, check, record, plan = self._begin()
            status, picks = _select(plan, request, check)
            if not picks:
                return dict(status=status)
            evidence, seen = [], set()
            for target in picks:
                mid, asset = plan.assets[target]
                m = plan.members[mid]
                if mid not in seen:
                    _, receipt = self._member(who, check, record, plan, mid)
                    source_blocks.check(self.live.store, m.ref, m.size, receipt, lambda: check(mid))
                    seen.add(mid)
                for p in asset["parts"]:
                    evidence.append(dict(p, key=target.key, edition=target.edition, version=target.version,
                                         asset_id=asset["id"], kind=asset["kind"], occurrence=m.occurrences[p["id"]],
                                         sha256=m.ref["sha256"], locator=_locator(self.live, who, m, p)))
                    if m.bindings is not None:
                        binding = m.bindings[p["id"]]
                        evidence[-1]["binding"] = binding
                        if binding["kind"] != "native":
                            evidence[-1]["role"] = "navigation"
            for mid in seen:
                check(mid)
            return dict(status="verified", evidence=evidence)
        except Exception:
            return dict(status="withheld")

    def open(self, locator: str, span: str | None = None) -> Reply:
        """Only an authorized reader may distinguish an invalid range from a denied lookup."""
        try:
            require(core.matches(r"[a-f0-9]{128}", locator))
            who, check, record, plan = self._begin()
            (mid, part), = [(mid, p) for mid, a in plan.assets.values()
                            for p in a["parts"] if p["id"] == locator[:64]]
            require(locator == _locator(self.live, who, plan.members[mid], part))
            m, receipt = self._member(who, check, record, plan, mid)
            size = m.size
            headers = {"Cache-Control": "private, no-store", "Accept-Ranges": "bytes"}
            try:
                require(span is None or type(span) is str and len(span) <= 40)
                bounds = handlers._range({"headers": {"Range": span}}, size) if span is not None else None
            except ValueError:
                check(mid)
                headers["Content-Range"] = f"bytes */{size}"
                return Reply(416, headers, iter(()))
            start, end = bounds or (0, size-1)
            if bounds:
                headers["Content-Range"] = f"bytes {start}-{end}/{size}"
            headers.update({"Content-Length": str(end-start+1), "Content-Type": "application/pdf"})
            parts = source_blocks.blocks(self.live.store, m.ref, size, receipt, start, end+1, lambda: check(mid))
            first = next(parts)  # Finish integrity preflight before reporting success.

            def stream():
                check(mid)
                yield first
                yield from parts  # Subsequent reads reauthorize before and after I/O.

            return Reply(206 if bounds else 200, headers, stream())
        except Exception:
            return Reply(404, {"Cache-Control": "private, no-store"}, iter(()))
