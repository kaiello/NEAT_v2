"""R07/R11/R37. Isolated native indexes over one whole, immutable ticket."""
from collections import Counter
from contextlib import closing
from copy import deepcopy
from dataclasses import dataclass
from hashlib import sha256
import math
import re
from time import perf_counter
from typing import Callable

from neat import core, graph, intent, nlp
from neat.core import require
from tools.etl import embeddings
from . import visual


def _bound(bound: dict, active: dict) -> dict:
    require(active == bound and type(active["generation"]) is int and active["generation"] > 0)
    require(active["ticket"] == core.identify("ticket", {k: v for k, v in active.items() if k != "ticket"}))
    return core.grants(active["access"])


def check(bound: dict, active: dict, who: str) -> None:
    grants = _bound(bound, active)
    require(who in grants["read"] and who in grants["source"])


def literal(text: str) -> str:
    """Use only quoted alphanumeric terms in the Lucene query parser."""
    return " ".join(f'"{word}"' for word in re.findall(r"[^\W_]+", text.lower()))


def cells(edition: str, key: str, row: str) -> list[str]:
    """Synthetic operator annotations only. Never infer cells from whitespace."""
    require(edition in ("r1", "r2") and key == "T7")
    for pair in (["Lens caps", "2" if edition == "r1" else "4"], ["Foam pads", "3"]):
        if row == " ".join(pair):
            return pair
    raise ValueError("unreviewed table row")


def _votes(lanes: list[dict]) -> Counter:
    votes = Counter()
    for scores in lanes:
        intent._add_ranks(votes, scores, 0.)
    return votes


def graph_votes(votes: dict, assets: list[dict]) -> dict:
    """Verified printed links may nominate sources. Include ties at position eight."""
    floor = sorted(votes.values(), reverse=True)[7] if len(votes) >= 8 else 0
    return {a["key"]: votes[a["target"]] for a in assets
            if a["via"] and a["target"] in votes and votes[a["target"]] >= floor}


def _order(votes: dict, priority) -> list:
    return list(dict.fromkeys([*priority, *sorted(votes, key=lambda k: (-votes[k], k))]))


def fuse(lanes: list[dict], priority=()) -> list:
    return _order(_votes(lanes), priority)


def _vector(values: list, size: int) -> list:
    require(type(values) is list and len(values) == size and all(type(v) is float for v in values)
            and abs(math.hypot(*values) - 1.) < 1e-5)
    return values


def records(pin, index, vectors, occurrences, encoder=None, originals=None):
    profile = embeddings.profile()
    rows, pages = {}, {}
    if "page_inventory" in index:
        (doc, source), = index["sources"].items()
        for n, record in enumerate(index["page_inventory"], 1):
            pid = core.identify("page", pin, doc, source, n)
            require(record["page"] == n and record["index"] == n-1
                    and record["id"] == core.identify("original-page/v1", source, n))
            page = dict(pin, uid=pid, document=doc, page=n, version=source["version"],
                        source_sha256=source["sha256"], original_page=record["id"],
                        states=record["states"], extra=record["extra"], empty=record["empty"],
                        captions=[c["id"] for c in record["captions"]],
                        unmatched_captions=record["unmatched_captions"])
            if record["label"] is not None:
                page["label"] = record["label"]
            pages[pid] = page
    for asset in index["assets"]:
        key, kind = asset["key"], asset["kind"]
        for part in asset["parts"]:
            eid, doc, n, quote = (part[k] for k in ("id", "document", "page", "quote"))
            source = index["sources"][doc]
            uid = pin["ticket"] + ":" + eid
            pid = core.identify("page", pin, doc, source, n)
            page = pages.setdefault(pid, dict(pin, uid=pid, document=doc, page=n,
                                    version=source["version"], source_sha256=source["sha256"]))
            if part["label"] is not None:
                page["label"] = part["label"]
            if encoder and kind in ("figure", "image", "table") and "vector" not in page:
                import pypdfium2 as pdfium
                from tools.assets8a import geometry

                raw = originals[doc]
                require(sha256(raw).hexdigest() == source["sha256"])
                with closing(pdfium.PdfDocument(raw)) as pdf, closing(pdf[n-1]) as sheet:
                    png = geometry.render(sheet)
                page.update(modality="page", model=visual.MODEL, revision=visual.REVISION,
                            dimensions=512, normalized=True, digest=sha256(png).hexdigest(),
                            profile=core.identify("rgb-png-square-224", geometry.SCALE, visual.FILES),
                            vector=_vector(encoder.page(png), 512))
            require(uid not in rows and part["index"] == n-1)
            record = dict(pin, uid=uid, evidence=eid, asset=asset["id"], key=key, kind=kind,
                          page_id=pid, document=doc, page=n, version=source["version"],
                          source_sha256=source["sha256"], line=part["line"], method=part["method"],
                          quote=quote, digest=sha256(quote.encode()).hexdigest(),
                          modality="text", model=profile["model"], revision=profile["revision"],
                          dimensions=384, normalized=True, profile=core.identify("E5", profile),
                          vector=_vector(vectors[eid], 384))
            if occurrences[eid]:
                record["occurrence"] = occurrences[eid]
            if "role" in part:
                record["role"] = part["role"]
                if part["region"] is not None:
                    record["region"] = part["region"]
            if (kind == "table" and "projection" not in index and pin["scope"] == "bench" and doc == "atlas"
                    and key == "T7" and not quote.startswith("Table " + key)):
                record["cells"] = cells(index["edition"], key, quote)
            rows[uid] = record
    require(len(rows) == len(vectors) == len(occurrences))
    return rows, pages


@dataclass(frozen=True)
class Comparison:
    ranks: dict[str, list]
    milliseconds: dict[str, float]
    scores: dict[str, dict]


class Native:
    """One builder, no concurrent writers. No caller-supplied labels, indexes or Cypher."""

    def __init__(self, backend: graph.NeoGraph, current: Callable[[str], dict], head: dict,
                 index: dict, vectors: dict, occurrences: dict, *, encoder=None, originals=None,
                 operator="reader", edges=()):
        self.current, self.head, self.driver = current, deepcopy(head), backend.driver
        self.operator, self.edges = operator, list(edges)
        self.read_only = False
        self.profile = embeddings.profile()
        self.clip = (visual.MODEL, visual.REVISION)
        self._check_member(operator)
        self.pin, _, self.assets, _ = graph._plan(index, head["ticket"], head["access"]["read"])
        require(all(head[k] == v for k, v in self.pin.items()))
        self.inventory = nlp.Inventory(index["assets"])
        self.encoder = encoder
        self.rows, self.pages = records(self.pin, index, vectors, occurrences, encoder, originals)
        # The validated lowercase SHA-256 ticket is the only dynamic identifier.
        self.text, self.page = ("HX" + head["ticket"], "HP" + head["ticket"])
        self.schemas = {"fulltext": (self.text, ["quote", "key", "cells"], 0),
                        "vector": (self.text, ["vector"], 384)}
        if encoder:
            require(any("vector" in p for p in self.pages.values()))
            self.schemas["visual"] = (self.page, ["vector"], 512)

    def _name(self, lane: str) -> str:
        return lane + self.head["ticket"]

    def _schema(self, session) -> None:
        found = {}
        for row in session.run("""
            SHOW INDEXES YIELD name, type, entityType, labelsOrTypes, properties, state,
                               populationPercent, options
            WHERE name IN $names RETURN *
        """, names=[self._name(k) for k in self.schemas]):
            found[row["name"]] = row
        for lane, (label, fields, size) in self.schemas.items():
            row = found.get(self._name(lane))
            require(row and row["state"] == "ONLINE" and row["populationPercent"] == 100
                    and row["labelsOrTypes"] == [label] and row["properties"] == fields
                    and row["entityType"] == "NODE" and row["type"] == ("VECTOR" if size else "FULLTEXT"))
            config = row["options"]["indexConfig"]
            if size:
                require(config["vector.dimensions"] == size and config["vector.similarity_function"] == "COSINE"
                        and config["vector.quantization.enabled"] is False)
            else:
                require(not config["fulltext.eventually_consistent"])

    def _write(self, tx) -> None:
        count = tx.run(f"MATCH (n:{self.text}|{self.page}) RETURN count(n)").single(strict=True)[0]
        if not count:
            tx.run(f"UNWIND $pages AS p CREATE (n:{self.page}) SET n = p",
                   pages=list(self.pages.values())).consume()
            tx.run(f"""
                UNWIND $rows AS r
                MATCH (e:NeatEvidence {{uid:r.uid}}), (p:{self.page} {{uid:r.page_id}})
                CREATE (e)-[:INDEXED_AS]->(x:{self.text})-[:ON_PAGE]->(p) SET x = r
            """, rows=list(self.rows.values())).consume()
            if self.edges:
                tx.run(f"""
                    UNWIND $edges AS row
                    MATCH (x:{self.text} {{evidence:row.eid}}),
                          (a:NeatAsset {{ticket:$ticket, key:row.target}})
                    CREATE (x)-[r:PRINTED_TARGET]->(a) SET r=row
                """, edges=self.edges, ticket=self.pin["ticket"]).consume()
        self._readback(tx)

    def _readback(self, tx):
        # Compare all properties including vector bytes before scoring. This
        # linear development check is deliberately separate from lane timing.
        for label, expected in ((self.text, self.rows), (self.page, self.pages)):
            got = tx.run(f"MATCH (x:{label}) RETURN properties(x) AS row")
            actual = [r["row"] for r in got]
            require(len(actual) == len(expected) and all(expected[r["uid"]] == r for r in actual))
            require({r["uid"] for r in actual} == expected.keys())

        if self.edges:
            result = tx.run(f"""
                MATCH (x:{self.text})-[r:PRINTED_TARGET]->(a:NeatAsset)
                RETURN x.evidence, x.key, a.ticket, a.key, properties(r)
            """)
            edges = []
            for eid, key, ticket, target, row in result:
                require(ticket == self.pin["ticket"] and row["eid"] == eid
                        and row["source"] == key and row["target"] == target)
                edges.append(row)
            require(sorted(map(core.canonical, edges)) == sorted(map(core.canonical, self.edges)))

    def build(self) -> dict:
        if self.read_only:
            return self.verify()
        self._check_member(self.operator)
        with self.driver.session() as session:
            version = session.run("CALL dbms.components() YIELD versions, edition RETURN versions[0], edition")
            require(tuple(version.single(strict=True)) == ("5.26.12", "community"))
            session.execute_write(self._write)
            for lane, (label, _, size) in self.schemas.items():
                name = self._name(lane)
                if size:
                    session.run(f"""
                        CREATE VECTOR INDEX {name} IF NOT EXISTS FOR (x:{label}) ON (x.vector)
                        OPTIONS {{indexConfig: {{`vector.dimensions`: $size,
                                  `vector.similarity_function`: 'cosine',
                                  `vector.quantization.enabled`: false}}}}
                    """, size=size).consume()
                else:
                    session.run(f"CREATE FULLTEXT INDEX {name} IF NOT EXISTS FOR (x:{label}) "
                                "ON EACH [x.quote, x.key, x.cells]").consume()
            for lane in self.schemas:
                session.run("CALL db.awaitIndex($name, 90)", name=self._name(lane)).consume()
        return self.verify()

    def verify(self) -> dict:
        """Read-only readiness and membership check for the complete pinned ticket."""
        self._check_member(self.operator)
        with self.driver.session(default_access_mode="READ") as session:
            self._schema(session)
            session.execute_read(self._eligible, self.operator)
        return dict(assets=len(self.assets), pages=len(self.pages), passages=len(self.rows),
                    visuals=sum("vector" in p for p in self.pages.values()), online=list(self.schemas))

    def _check_member(self, who: str | None) -> None:
        # Only a private preparer may verify a ticket with no source grants.
        # compare() always requires both grants, including before its first I/O.
        if who is None and self.operator is None:
            require(not _bound(self.head, self.current(None))["source"])
        else:
            check(self.head, self.current(who), who)

    def _eligible(self, tx, who: str | None) -> None:
        self._check_member(who)
        reader = graph._grant(self.head["ticket"], who) if who is not None else None
        require(graph._read(tx, self.pin, reader) == self.assets)
        self._readback(tx)
        # Both labels must equal the authorized projection, including pages without CLIP.
        # Check physical relationships and revisions before the first scoring call.
        result = tx.run(graph._RELEASE + (graph._AUTH if reader else "") + f"""
            MATCH (s)-[:CONTAINS]->(a:NeatAsset)-[:SUPPORTED_BY]->(e:NeatEvidence)
                  -[:INDEXED_AS]->(x:{self.text})-[:ON_PAGE]->(p:{self.page})
            WHERE all(k IN keys($pin) WHERE x[k]=$pin[k] AND p[k]=$pin[k])
              AND x.uid=e.uid AND x.asset=a.id AND x.key=a.key AND x.evidence=e.id
              AND x.page_id=p.uid AND x.page=e.page AND p.page=e.page
            RETURN collect(x.uid), collect(DISTINCT p.uid)
        """, pin=self.pin, reader=reader)
        ids, pages = result.single(strict=True)
        # Inventory-only pages have no evidence link. _readback checks every
        # physical page, while this traversal must cover exactly the linked set.
        linked = {pid for pid, p in self.pages.items()
                  if "states" not in p or "t" in p["states"] or "n" in p["states"]}
        require(len(ids) == len(self.rows) and set(ids) == self.rows.keys()
                and len(pages) == len(linked) and set(pages) == linked)
        self._check_member(who)

    def _lane(self, tx, lane, value):
        if lane == "fulltext":
            call = "db.index.fulltext.queryNodes($name,$value)"
        else:
            call = "db.index.vector.queryNodes($name,32,$value)"
        result = tx.run(f"CALL {call} YIELD node, score RETURN node.uid AS uid, score",
                        name=self._name(lane), value=value)
        scores = {}
        for uid, score in result:
            require(math.isfinite(score))
            if lane == "visual":
                p = self.pages[uid]
                key = (p["document"], p["page"])
            else:
                key = self.rows[uid]["key"]
            # Neo4j cosine is shifted to [0,1]. Use the incumbent E5 cosine floor.
            if lane != "vector" or 2 * score - 1 >= .79:
                scores[key] = max(score, scores.get(key, 0.))
        return scores

    def compare(self, who: str, text: str, *, edition: str, generation: int,
                graph_vote: bool = False) -> Comparison:
        return self._query(who, text, edition, generation, graph_vote, False)

    def nominate(self, who: str, text: str, *, edition: str, generation: int) -> list[str]:
        """R71. Search uses only the active text lanes. Return owner keys, never scores."""
        return self._query(who, text, edition, generation, False, True).ranks["hybrid"]

    def _query(self, who, text, edition, generation, graph_vote, text_only):
        require(embeddings.profile() == self.profile and (visual.MODEL, visual.REVISION) == self.clip)
        require(type(text) is str and text.isprintable() and 1 <= len(text) <= 240 and literal(text))
        require(edition == self.head["edition"] and type(generation) is int
                and generation == self.head["generation"])
        check(self.head, self.current(who), who)
        with self.driver.session(default_access_mode="READ") as session:
            self._schema(session)
            return session.execute_read(self._compare, who, text, graph_vote, text_only)

    def _compare(self, tx, who: str, text: str, graph_vote: bool, text_only: bool = False) -> Comparison:
        self._eligible(tx, who)
        ranks, times = {}, {}
        lanes = ["fulltext", "vector"] if text_only else ["baseline", *self.schemas]
        for lane in lanes:
            check(self.head, self.current(who), who)
            start = perf_counter()
            if lane == "baseline":
                scores = dict(intent.fuse(text, {u: r["quote"] for u, r in self.rows.items()}, None))
                ranks[lane] = list(dict.fromkeys(self.rows[u]["key"] for u in scores))
            else:
                if lane == "fulltext":
                    lexical = self._lane(tx, lane, literal(text))
                    ranks[lane] = fuse([lexical])
                elif lane == "vector":
                    dense = self._lane(tx, lane, embeddings.query_vector(text))
                    ranks[lane] = fuse([dense])
                else:
                    ranks[lane] = fuse([self._lane(tx, lane, self.encoder.query(text))])
            times[lane] = 1000 * (perf_counter() - start)

        check(self.head, self.current(who), who)
        start = perf_counter()
        votes = _votes([lexical, dense])
        priority = list(self.inventory.mentions(text.lower()))
        exact = self.inventory.by_lower.get(text.lower())
        if exact:
            priority.insert(0, exact["key"])
        for word in nlp.CODE.findall(text.lower()):
            priority.extend(sorted(self.inventory.prefix.get(word, ())))
        ranks["hybrid"] = _order(votes, priority)
        times["fusion"] = 1000 * (perf_counter() - start)
        times["hybrid"] = times["fulltext"] + times["vector"] + times["fusion"]
        if graph_vote:
            check(self.head, self.current(who), who)
            start = perf_counter()
            intent._add_ranks(votes, graph_votes(votes, self.assets), 0.)
            ranks["graph_vote"] = _order(votes, priority)
            times["graph_increment"] = 1000 * (perf_counter() - start)
            times["graph_vote"] = times["hybrid"] + times["graph_increment"]
        check(self.head, self.current(who), who)
        return Comparison(ranks, times, dict(fulltext=lexical, vector=dense))
