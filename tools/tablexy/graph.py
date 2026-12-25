"""R03/R07/R71. Ticket-local reviewed slots anchored to existing table evidence."""
from neat import core, graph
from neat.core import require
from tools.etl.hybrid import native

_BOUND = graph._RELEASE + graph._AUTH
_TABLE = """
MATCH (s)-[:CONTAINS]->(a:NeatAsset {kind:'table'})-[b:SUPPORTED_BY]->(e:NeatEvidence)
WHERE all(k IN keys($pin) WHERE a[k]=$pin[k] AND e[k]=$pin[k])
  AND a.evidence[b.ordinal]=e.id
"""
_WRITE = _BOUND + "UNWIND $rows AS p " + _TABLE + """
  AND a.id=p.asset AND e.id=p.caption
MERGE (r:XYNode:XYRow {uid:p.row.uid}) ON CREATE SET r=p.row
MERGE (c:XYNode:XYColumn {uid:p.column.uid}) ON CREATE SET c=p.column
MERGE (v:XYNode:XYCell {uid:p.cell.uid}) ON CREATE SET v=p.cell
CREATE (e)-[:HAS_SLOT]->(x:XYNode:XYSlot)-[:AT_ROW]->(r),
       (x)-[:AT_COLUMN]->(c), (x)-[:IN_CELL]->(v)
SET x=p.slot
"""
_READ = _BOUND + _TABLE + """
MATCH (e)-[:HAS_SLOT]->(x:XYNode:XYSlot)-[:AT_ROW]->(r:XYNode:XYRow),
      (x)-[:AT_COLUMN]->(c:XYNode:XYColumn), (x)-[:IN_CELL]->(v:XYNode:XYCell)
WHERE x.ticket=$pin.ticket AND x.digest=$digest
RETURN a.id AS asset, e.id AS caption, properties(x) AS slot, properties(r) AS row,
       properties(c) AS column, properties(v) AS cell
"""
_SIZE = _BOUND + """
MATCH (x:XYNode {ticket:$pin.ticket, digest:$digest})
WITH x, COUNT { (x)--() } AS degree
RETURN count(x), sum(degree)
"""


def _plan(engine: native.Native, digest: str, edges: list[dict]) -> list[dict]:
    ticket = engine.pin["ticket"]
    require(core.matches(core.ID, digest) and edges)
    rows, slots = [], set()
    ids = "asset caption slot row column cell proof"
    for edge in edges:
        core.shape(edge, ids + " row_headers column_headers")
        require(all(core.matches(core.ID, edge[k]) for k in ids.split()) and edge["slot"] not in slots)
        slots.add(edge["slot"])
        source = engine.rows[ticket + ":" + edge["caption"]]
        require(source["asset"] == edge["asset"] and source["kind"] == "table"
                and source["role"] in ("caption", "continuation"))
        record = dict(asset=edge["asset"], caption=edge["caption"])
        for kind in ("row", "column", "cell", "slot"):
            uid = core.identify("xy-node/v1", ticket, digest, kind, edge[kind])
            record[kind] = dict(uid=uid, ticket=ticket, digest=digest, id=edge[kind])
        for axis in ("row", "column"):
            path = edge[axis + "_headers"]
            require(type(path) is list and path and all(core.matches(core.ID, k) for k in path))
            record[axis]["headers"] = list(path)
        record["slot"]["proof"] = edge["proof"]
        rows.append(record)
    return rows


def _check(tx, engine, who, digest, rows, write):
    native.check(engine.head, engine.current(who), who)
    params = dict(pin=engine.pin, reader=graph._grant(engine.pin["ticket"], who), digest=digest)
    size = tuple(tx.run(_SIZE, **params).single(strict=True))
    if write and size == (0, 0):
        tx.run(_WRITE, rows=rows, **params).consume()
        size = tuple(tx.run(_SIZE, **params).single(strict=True))
    # Three internal edges count twice and the incoming caption edge counts once.
    nodes = {p[k]["uid"] for p in rows for k in ("slot", "row", "column", "cell")}
    require(size == (len(nodes), 7 * len(rows)))
    actual = [core.canonical(dict(row)) for row in tx.run(_READ, **params)]
    require(sorted(actual) == sorted(map(core.canonical, rows)))
    native.check(engine.head, engine.current(who), who)


def stage(engine: native.Native, who: str, digest: str, edges: list[dict]) -> None:
    """Trusted local writer only. Existing projections are checked, never repaired."""
    native.check(engine.head, engine.current(who), who)
    require(not engine.read_only and engine.operator == who)
    rows = _plan(engine, digest, edges)
    with engine.driver.session() as session:
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (x:XYNode) REQUIRE x.uid IS UNIQUE").consume()
        session.execute_write(_check, engine, who, digest, rows, True)
    native.check(engine.head, engine.current(who), who)


def verify(engine: native.Native, who: str, digest: str, edges: list[dict]) -> None:
    native.check(engine.head, engine.current(who), who)
    rows = _plan(engine, digest, edges)
    with engine.driver.session(default_access_mode="READ") as session:
        session.execute_read(_check, engine, who, digest, rows, False)
    native.check(engine.head, engine.current(who), who)
