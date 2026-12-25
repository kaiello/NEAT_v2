"""Disposable synthetic operator annotations. No application imports this module."""
from copy import deepcopy
from hashlib import sha256
from typing import Literal

from neat import core, handlers
from neat.core import require
from tools.etl.hybrid import bridge, native, qualified
from tools.indexed.normalized import Adapter
from tools.indexed.reader import Reader
from .contract import Review, SCHEMA


Competing = bool | Literal["punctuated"]


def _fragment(n: int, part: dict, key: str, ref: dict, previous: str | None, *,
              competing: Competing = False) -> dict:
    from . import fixture as f, witness
    pin = dict(document="ledger", table=key, source=ref, previous=previous, box=witness.CAPTION_BOX,
               caption=part["id"], **{k: part[k] for k in ("page", "line", "label", "occurrence")})
    cells, addresses = {}, {}
    for span, (literal, box) in sorted(f.truth(n, competing=competing).items()):
        i, r, j, c = span
        role = ("corner" if j < 2 else "column_header") if i < 2 else ("row_header" if j < 2 else "body")
        state = {"": "blank", "-": "dash", "30-35": "range"}.get(literal, "value")
        # Reviewed physical lines are local to the printed grid, starting at 1.
        name = f"r{i}c{j}"
        cells[name] = dict(role=role, span=span, text=literal, box=box, line=i+1, state=state)
        for y in range(i, r):
            for x in range(j, c):
                addresses[y, x] = name
    rows = [dict(position=y, headers=[addresses[y, 0], addresses[y, 1]]) for y in range(2, 6)]
    columns = [dict(position=x, headers=[addresses[0, x], addresses[1, x]]) for x in range(2, 6)]
    bindings = []
    for y, row in enumerate(f.DECLARED[n], 2):
        for x, expected in enumerate(row, 2):
            if expected is None or competing and (n, y, x) == (4, 2, 5):
                require((y, x) not in addresses)
                continue
            cell = addresses[y, x]
            require(cells[cell]["text"] == ("" if expected == "blank" else expected))
            note = dict(text=f.NOTE, line=7, box=witness.NOTE_BOX) if expected == "22*" else None
            rule = dict(text=f.SPAN_RULE, line=7, box=witness.RULE_BOX) if (n, y, x) in f.MERGED else None
            bindings.append(dict(row=y, column=x, cell=cell, unit="kg", note=note,
                                 condition="blue bins" if note else None, scope=rule))
    return dict(anchor=pin, size=f.SIZE, cells=cells, rows=rows, columns=columns, bindings=bindings)


def originals(*, competing: Competing = False) -> tuple[bytes, bytes, bytes]:
    """Only the fixed generated book and its independently checked physical locations."""
    from tools.assets8a.inventory import inventory
    from . import fixture as f, witness
    pdf = f.generate(competing=competing)
    witness.check_original(pdf, competing=competing)
    ref = dict(key="sources/test/r1/ledger.pdf", version="v1", sha256=sha256(pdf).hexdigest())
    data = inventory(pdf, "test", "r1", "ledger", "v1", [4, 5, 6])
    assets = []
    for name, pages in (("T8", [4, 5]), ("T9", [6])):
        parts = []
        for n in pages:
            page, = [p for p in data["pages"] if p["page"] == n]
            obj, = [a for a in data["assets"] if a["page"] == n and a["name"] == name]
            line, = [i for i, v in enumerate(page["lines"], 1) if v["text"] == f.CAP[n]]
            require(obj["caption"] == f.CAP[n] and obj["caption_box"] and page["label"] == f"S-{n}")
            parts.append(dict(page=n, label=page["label"], line=line, method=page["method"],
                              quote=f.CAP[n], occurrence=obj["id"], region=None,
                              role="continuation" if parts else "caption"))
        assets.append(dict(key=name, kind="table", parts=parts))
    doc = dict(schema="qualified/v2", scope="test", edition="r1", links=[],
               documents=dict(ledger=dict(pages=6, source=ref, assets=assets)))
    raw = core.canonical(doc)
    index, occurrences, _ = bridge.project(raw, sha256(raw).hexdigest(), lambda m: m == doc)
    fragments = []
    for asset in index["assets"]:
        previous = None
        for part in asset["parts"]:
            p = dict(part, occurrence=occurrences[part["id"]])
            fragments.append(_fragment(part["page"], p, asset["key"], ref, previous, competing=competing))
            previous = part["id"]
    memo = core.canonical(dict(schema=SCHEMA, scope="test", edition="r1",
                               build=index["build"], fragments=fragments))
    return pdf, raw, memo


class Sample:
    """Mutable source and approval providers for denial tests in a disposable graph."""

    def __init__(self, graph, *, competing: Competing = False):
        self.pdf, raw, self.memo = originals(competing=competing)
        self.ref = core.decode(raw)["documents"]["ledger"]["source"]
        digest = sha256(raw).hexdigest()
        self.head = dict(scope="test", edition="r1", generation=1, build=core.identify("qualified/v2", digest),
                         access=dict(read=["reader", "limited"], source=["reader"]))
        self.head["ticket"] = core.identify("ticket", self.head)
        self.active = deepcopy(self.head)
        self.allowed = True
        self.fetches = 0

        def current(who):
            return deepcopy(self.active)

        def original(who, ref):
            native.check(self.head, current(who), who)
            self.fetches += 1
            return deepcopy(self.ref), self.pdf

        verify = lambda m: core.canonical(m) == raw
        engine, index = qualified.load(graph, current, "reader", digest, lambda: raw, verify)
        require(engine.build()["passages"] == 3)
        self.adapter = Adapter(engine, digest, lambda: raw, verify, original)
        require(self.adapter.snapshot("reader") == index)
        self.rt = handlers.Runtime(None, "test", graph, "local", "local", indexed=Reader(self.adapter))
        # Frozen after independent source and X/Y checks. Never derive approval from a proposal.
        approved = "16666127d9e6acb0a8fb88c0311fcae6ba0ed7559aab2c1e8fe4c4ffecc5ed20"
        if competing:
            approved = "4947d3ec393394c2b8827d1d98e2c17ee02af05f09ff1bbffd57566099f5d4dc"
        if competing == "punctuated":
            approved = "caab3eb2deddff2992273e87ccccd714ca5485af096e2f96be005fa4957469a9"
        self.review = Review(approved, lambda: self.memo,
                             lambda ticket, pin: self.allowed and ticket == self.head["ticket"] and pin == approved)
