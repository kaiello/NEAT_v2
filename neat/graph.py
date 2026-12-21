"""R03-R07. Immutable Neo4j projections behind a caller-selected active ticket."""
from hashlib import sha256
import json
import re

from .core import prose_citation


def _require(condition):
    if not condition:
        raise ValueError("invalid or conflicting graph projection")


def _identifier(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value)


def _grant(ticket, subject):
    _require(isinstance(subject, str) and subject.strip())
    return sha256((ticket + "\0" + subject).encode()).hexdigest()


def _plan(index, ticket, readers):
    """Validate the projection before opening a database session."""
    pin = {k: index[k] for k in ("scope", "build", "edition")}
    pin["ticket"] = ticket
    _require(_identifier(ticket) and _identifier(pin["build"]))
    _require(all(isinstance(pin[k], str) and pin[k].strip() for k in ("scope", "edition")))
    _require(isinstance(readers, (list, tuple)) and index["assets"])
    grants = sorted({_grant(ticket, r) for r in readers})
    assets = {}
    seen = set()
    for asset in index["assets"]:
        key = asset["key"]
        _require(isinstance(key, str) and key.strip() and key not in assets)
        _require(asset["kind"] in ("definition", "figure", "image", "text", "table"))
        _require(asset["parts"])
        for item in [asset, *asset["parts"]]:
            _require(_identifier(item["id"]) and item["id"] not in seen)
            seen.add(item["id"])
        assets[key] = asset

    rows = []
    for key, asset in assets.items():
        pages = [p["page"] for p in asset["parts"]]
        _require(all(type(p) is int and p > 0 for p in pages) and pages == sorted(pages))
        target = asset.get("see")
        via = ""
        if "see" in asset:
            _require(asset["kind"] in ("definition", "text")
                     and isinstance(target, str) and target in assets)
            if asset["kind"] == "text":
                _require(len(asset["parts"]) == 1 and prose_citation(
                    asset["parts"][0].get("quote"), target, assets[target]["kind"]))
            via = "SEE_ALSO" if assets[target]["kind"] == "definition" else "REFERENCES"
            visited = {key}
            dst = target
            while dst is not None:
                _require(isinstance(dst, str) and dst in assets and dst not in visited and len(visited) <= 2)
                visited.add(dst)
                dst = assets[dst].get("see")
        rows.append(dict(id=asset["id"], key=key, kind=asset["kind"], target=target or "",
                         via=via, evidence=[p["id"] for p in asset["parts"]], pages=pages))
    proof = json.dumps([ticket, grants, index], sort_keys=True, separators=(",", ":"), allow_nan=False)
    return pin, grants, sorted(rows, key=lambda a: a["key"]), sha256(proof.encode()).hexdigest()


_RELEASE = """
MATCH (s:NeatRelease {ticket:$pin.ticket})
WHERE all(k IN keys($pin) WHERE s[k] = $pin[k])
"""
_AUTH = """
MATCH (g:NeatGrant {uid:$reader})-[:CAN_READ]->(s)
WHERE all(k IN keys($pin) WHERE g[k] = $pin[k])
"""
_ASSETS = """
MATCH (s)-[:CONTAINS]->(a:NeatAsset)-[b:SUPPORTED_BY]->(e:NeatEvidence)
WHERE ($key IS NULL OR a.key = $key)
  AND all(k IN keys($pin) WHERE a[k] = $pin[k] AND e[k] = $pin[k])
WITH s, a, b, e ORDER BY b.ordinal
WITH s, a, collect(e.id) AS support, collect(e.page) AS pages, collect(b.ordinal) AS positions
OPTIONAL MATCH (a)-[edge:SEE_ALSO|REFERENCES]->(dst:NeatAsset)<-[:CONTAINS]-(s)
WHERE all(k IN keys($pin) WHERE dst[k] = $pin[k])
RETURN a{.id,.key,.kind,.via,.target,.evidence,.pages} AS asset, support, pages, positions,
       coalesce(type(edge),'') AS via, coalesce(dst.key,'') AS target, edge.eid AS anchor
"""


def _read(tx, pin, reader=None, key=None):
    # Only the preparing transaction reads all rows without a grant.
    query = _RELEASE + (_AUTH if reader is not None else "") + _ASSETS
    rows = []
    for record in tx.run(query, pin=pin, reader=reader, key=key):
        row = record["asset"]
        support = record["support"]
        if (not support or support != row["evidence"] or record["pages"] != row["pages"]
                or record["positions"] != list(range(len(support)))
                or row["via"] != record["via"] or row["target"] != record["target"]
                or record["anchor"] != (support[0] if row["via"] else None)):
            return []
        rows.append(row)
    return sorted(rows, key=lambda a: a["key"])


def _publish(tx, pin, grants, rows, proof):
    # The unique ticket serializes writers. Never repair or extend a replay in place.
    result = tx.run("""
        MERGE (s:NeatRelease {ticket:$pin.ticket})
        ON CREATE SET s += $pin, s.proof = $proof
        RETURN s.proof AS proof
    """, pin=pin, proof=proof)
    _require(result.single(strict=True)["proof"] == proof)
    if result.consume().counters.nodes_created:
        tx.run(_RELEASE + """
            UNWIND $grants AS uid
            CREATE (g:NeatGrant {uid:uid})-[:CAN_READ]->(s)
            SET g += $pin
        """, pin=pin, grants=grants).consume()
        tx.run(_RELEASE + """
            UNWIND $rows AS row
            CREATE (s)-[:CONTAINS]->(a:NeatAsset {uid:$pin.ticket + ':' + row.id})
            SET a += $pin, a += row
            WITH a, row UNWIND range(0, size(row.evidence)-1) AS i
            CREATE (a)-[:SUPPORTED_BY {ordinal:i}]->(e:NeatEvidence {
                uid:$pin.ticket + ':' + row.evidence[i], id:row.evidence[i], page:row.pages[i]})
            SET e += $pin
        """, pin=pin, rows=rows).consume()
        for kind in ("SEE_ALSO", "REFERENCES"):
            tx.run(_RELEASE + """
                MATCH (s)-[:CONTAINS]->(a:NeatAsset), (s)-[:CONTAINS]->(b:NeatAsset)
                WHERE a.via = $kind AND a.target = b.key
                CREATE (a)-[:""" + kind + """ {eid:a.evidence[0]}]->(b)
            """, pin=pin, kind=kind).consume()
    actual = tx.run(_RELEASE + """
        MATCH (g:NeatGrant)-[:CAN_READ]->(s)
        WHERE all(k IN keys($pin) WHERE g[k] = $pin[k])
        RETURN g.uid AS uid
    """, pin=pin)
    _require(sorted(r["uid"] for r in actual) == grants)
    _require(_read(tx, pin) == rows)


def _walk(tx, pin, reader, key):
    path = []
    via = "DIRECT"
    for _ in range(3):
        rows = _read(tx, pin, reader, key)
        if len(rows) != 1:
            return []
        row = rows[0]
        path.append({"id": row["id"], "via": via, "evidence": row["evidence"]})
        if not row["target"]:
            return path
        key, via = row["target"], row["via"]
    return []


class NeoGraph:
    def __init__(self, driver):
        self.driver = driver

    def prepare(self, index, ticket, readers):
        plan = _plan(index, ticket, readers)
        with self.driver.session() as session:
            # Neo4j requires schema operations outside the data transaction.
            for label in ("NeatRelease", "NeatGrant", "NeatAsset", "NeatEvidence"):
                field = "ticket" if label == "NeatRelease" else "uid"
                session.run(f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) "
                            f"REQUIRE n.{field} IS UNIQUE").consume()
            session.execute_write(_publish, *plan)

    def resolve(self, scope, build, edition, ticket, subject, key):
        if not (all(isinstance(s, str) and s.strip() for s in (scope, edition, subject, key))
                and _identifier(ticket) and _identifier(build)):
            return []
        pin = dict(scope=scope, build=build, edition=edition, ticket=ticket)
        with self.driver.session(default_access_mode="READ") as session:
            return session.execute_read(_walk, pin, _grant(ticket, subject), key)
