"""R71. Convert scoped native nominations into revalidated Search and Source responses."""
from dataclasses import dataclass, replace

from neat import core, handlers, query
from neat.core import require
from tools.etl import release
from tools.etl.hybrid import bench, bridge, native
from . import normalized, selection


@dataclass(frozen=True)
class Bundle:
    """Ordinary sealed E5 bundles retain the existing reader and Source limits."""
    engine: native.Native
    runtime: handlers.Runtime
    run: str

    def current(self, who: str) -> dict:
        active = query.current(self.runtime, who, source=True)
        native.check(self.engine.head, active, who)
        require(active == self.engine.current(who))
        return active

    def snapshot(self, who: str) -> dict:
        head = self.current(who)
        view = release.registry(self.runtime, self.run, who, edition=head["edition"],
                                generation=head["generation"])
        require(view.head == head and view.edges == self.engine.edges and self.engine.read_only)
        require(len(view.entries) == len(self.engine.rows))
        for eid, owner in view.entries.items():
            row = self.engine.rows[head["ticket"] + ":" + eid]
            require(all(row.get(k) == owner[k] for k in (
                "evidence", "asset", "key", "kind", "role", "header", "origin", "occurrence", "region",
                "document", "page", "line", "quote", "method")))
            require(row["version"] == owner["source"]["version"]
                    and row["source_sha256"] == owner["source"]["sha256"])
        require(self.current(who) == head)
        # The routing projection retains ordinary reader IDs. Only a separate
        # qualified import uses the qualified-segment hash domain.
        return dict(assets=view.index["assets"], sources=view.index["sources"], registry=view)

    def path(self, who: str, index: dict, key: str) -> tuple[str, list[str], list[dict]]:
        head = self.current(who)
        path, chain = query.authorized_path(self.runtime, head, who, index, key)
        require(self.current(who) == head)
        view = index["registry"]
        decision, keys = bridge.route(view.index, view.edges, key)
        if decision not in ("direct", "redirect"):
            return decision, keys, []
        require(keys == [a["key"] for a in chain[:len(keys)]])
        return decision, keys, path[:len(keys)]

    def reopen(self, who: str, eid: str, params: dict) -> tuple[bytes, dict]:
        head = self.current(who)
        data, observed = query.reopen(self.runtime, who, eid, params)
        require(observed == head and eid in self.snapshot(who)["registry"].entries)
        return data, head


def attach(rt: handlers.Runtime, run: str, *, operator: str) -> handlers.Runtime:
    """Explicit local binding. Never construct indexes on an active ticket."""
    base = replace(rt, indexed=None)
    engine = bench.stage(base, run, operator=operator)
    require(engine.read_only)
    engine.verify()
    adapter = Bundle(engine, base, run)
    adapter.snapshot(operator)
    return replace(base, indexed=Reader(adapter))


@dataclass(frozen=True)
class Reader:
    adapter: Bundle | normalized.Adapter
    clarification: str | None = None  # Trusted response contract, never an event field.

    def __post_init__(self) -> None:
        require(self.clarification in (None, "v1"))

    def current(self, who: str) -> dict:
        head = self.adapter.current(who)
        native.check(self.adapter.engine.head, head, who)
        return head

    def reopen(self, who: str, eid: str, params: dict) -> tuple[bytes, dict]:
        return self.adapter.reopen(who, eid, params)

    def lookup(self, who: str, body: dict) -> dict:
        head, engine = self.current(who), self.adapter.engine
        pins = {k: head[k] for k in ("edition", "generation")}
        require(all(body.get(k, v) == v for k, v in pins.items()))
        text = body["question"]
        if not native.literal(text):
            return dict(status="abstained")
        ranked = engine.nominate(who, text, **pins)
        require(self.current(who) == head)
        # Reconstruct witnesses on reopened source data, never on ranked quotes.
        index = self.adapter.snapshot(who)
        require(index["assets"] == engine.inventory.assets)
        status, picks = selection.select(text, index["assets"], ranked, keep_matches=self.clarification == "v1")
        if status == "ambiguous":
            result = self._ambiguity(who, index, picks)
        elif picks:
            result = self._deliver(who, head, index, status, picks)
        else:
            result = dict(status="abstained")
        require(self.current(who) == head)
        return result

    def _ambiguity(self, who: str, index: dict, choices: list[str | selection.Pick], *,
                   printed: bool = False) -> dict:
        keys = [c.key if isinstance(c, selection.Pick) else c for c in choices]
        # The legacy printed route has already checked the common source and every edge.
        if self.clarification is None and printed:
            return dict(status="ambiguous", candidates=keys)
        if not 2 <= len(keys) <= 3 or len(set(keys)) != len(keys):
            return dict(status="abstained")
        assets = {a["key"]: a for a in index["assets"]}
        options = []
        for key, choice in zip(keys, choices, strict=True):
            asset = assets[key]
            if isinstance(choice, selection.Pick) and choice.detail:
                # A detail cannot branch. Apply the named request's path, budget and
                # cell checks to each choice separately. Discard the local evidence.
                proof = self._deliver(who, self.adapter.engine.head, index, "sources", [choice])
                if proof["status"] != "sources":
                    return dict(status="abstained")
            else:
                outcome, route, path = self.adapter.path(who, index, key)
                if outcome not in ("direct", "redirect"):
                    return dict(status="abstained")
                if self.clarification is None:
                    continue
                require(route and route[0] == key and len(route) == len(path) and path[0]["id"] == asset["id"])
                require(path[0]["evidence"] == [part["id"] for part in asset["parts"]])
            require(asset["kind"] in ("definition", "text", "figure", "image", "table"))
            require(asset["id"] == core.identify("asset", self.adapter.engine.head["build"],
                                                asset["document"], key, asset["kind"]))
            options.append(dict(id=asset["id"], kind=asset["kind"]))
        if self.clarification is None:
            return dict(status="ambiguous", candidates=keys)
        require(len({item["id"] for item in options}) == len(keys))
        return dict(status="ambiguous", clarification=True,
                    prompt="Please specify the full identifier or qualified name.", options=options)

    def _deliver(self, who: str, head: dict, index: dict, status: str, picks: list) -> dict:
        by_key = {a["key"]: a for a in index["assets"]}
        rows, hits, routed = {}, [], []
        for pick in picks:
            # Qualified manifests have no reviewed cells. Support only
            # whole-table navigation there, never infer cells from whitespace.
            if pick.detail and by_key[pick.key]["kind"] == "table" and "projection" in index:
                return dict(status="abstained")
            route, keys, path = self.adapter.path(who, index, pick.key)
            if pick.navigation and (route != "direct" or len(keys) != 1 or by_key[pick.key]["kind"] != "text"):
                return dict(status="abstained")
            if route == "ambiguous" and len(picks) == 1 and not pick.detail and not pick.redirect:
                return self._ambiguity(who, index, keys, printed=True)
            if (route not in ("direct", "redirect") or pick.redirect and route != "redirect"
                    or route == "redirect" and pick.detail):
                return dict(status="abstained")
            require(keys[0] == pick.key and 1 <= len(keys) == len(path) <= 3)
            # Qualified edges are external to the inventory. Only this authorized
            # path can establish the destination and the direction of a redirect.
            terminal = by_key[keys[-1]]
            if (pick.terminal_kind and terminal["kind"] != pick.terminal_kind
                    or pick.documents - {terminal.get("document")}):
                return dict(status="abstained")
            routed.extend(by_key[k] for k in keys)
            if not selection.within_budget(routed):
                return dict(status="abstained")
            delivered = []
            for i, (key, node) in enumerate(zip(keys, path, strict=True)):
                asset = by_key[key]
                parts = asset["parts"]
                require(node["id"] == asset["id"] and node["evidence"] == [p["id"] for p in parts])
                included = []
                for p in parts:
                    support = i > 0 or p["id"] in pick.support
                    # Show the opening caption for a requested continuation.
                    if not support and not (asset["kind"] in ("figure", "image", "table") and p == parts[0]):
                        continue
                    role = "navigation" if pick.navigation else "support" if support else "context"
                    item = self._part(index, head, asset, p, role)
                    if pick.detail and asset["kind"] == "table" and p["id"] == pick.support[-1]:
                        # An integer-shaped string alone is never a reviewed row.
                        if "registry" in index and item.get("header") != pick.support[0]:
                            return dict(status="abstained")
                        if item.get("cells") != p["quote"].rsplit(" ", 1):
                            return dict(status="abstained")
                    rows[p["id"]] = item
                    included.append(p["id"])
                require(included)
                delivered.append(dict(node, evidence=included))
            hits.append(dict(seed=pick.key, basis="exact" if status == "verified" else "hybrid",
                             relevance="lookup", path=delivered))
        sources = {r["document"]: {k: index["sources"][r["document"]][k] for k in ("version", "sha256")}
                   for r in rows.values()}
        result = {k: head[k] for k in ("scope", "edition", "generation", "build")}
        result.update(status=status, candidates=[h["seed"] for h in hits], evidence=list(rows.values()),
                      view="original_page_only", sources=sources)
        if status == "verified":
            result["path"] = hits[0]["path"]
        else:
            result["hits"] = hits
        return result

    def _part(self, index: dict, head: dict, asset: dict, part: dict, role: str) -> dict:
        row = self.adapter.engine.rows[head["ticket"] + ":" + part["id"]]
        source = index["sources"][part["document"]]
        require(row["evidence"] == part["id"] and row["asset"] == asset["id"]
                and row["version"] == source["version"] and row["source_sha256"] == source["sha256"]
                and all(row[k] == asset[k] for k in ("key", "kind"))
                and all(row[k] == part[k] for k in ("document", "page", "line", "method", "quote")))
        if "projection" in index:
            anchor = {k: part[k] for k in ("page", "label", "line", "method", "quote")}
            anchor["occurrence"] = row.get("occurrence")
            if "role" in part:
                require(row["role"] == part["role"] and row.get("region") == part["region"])
                anchor.update(role=part["role"], region=part["region"])
            require(part["id"] == core.identify("qualified-segment", asset["id"], anchor))
        result = dict(part, asset=asset["key"], asset_id=asset["id"], kind=asset["kind"],
                      link=query._link(head, part), role=role, occurrence=row.get("occurrence"))
        if "registry" in index:
            entry = index["registry"].entries[part["id"]]
            result.update(part_role=entry["role"], header=entry["header"], origin=entry["origin"])
        elif "role" in part:
            result.pop("region")
            result["part_role"] = part["role"]
        if "cells" in row:
            require("projection" not in index)
            result["cells"] = row["cells"]
        return result
