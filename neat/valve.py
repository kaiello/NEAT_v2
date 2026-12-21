"""Card 5d. Four original Valve documents in each synthetic edition."""
import json

from .bench import _asset
from .relay import _draw


def _guide():
    sheets = [
        ("G-1", ["bleed valve: See purge Poppet.",
                 "purge Poppet: a spring-loaded plug that vents the chamber.",
                 "seat check: See V32A."]),
        ("G-2", ["inboard seal: a rubber collar before the flow port.",
                 "outboard seal: a bronze ring after the flow port.",
                 "baffle plate: a steel screen that shields the flow port."]),
        ("G-3", ["spare part: PTFE washer for the bonnet.",
                 "inspection note: check 2 a day.",
                 "Rest the guide pin on the silver pad."]),
    ]
    assets = [
        _asset(sheets, "bleed valve", "definition", ("G-1", 0), see="purge Poppet"),
        _asset(sheets, "purge Poppet", "definition", ("G-1", 1)),
        _asset(sheets, "seat check", "definition", ("G-1", 2), see="V32A"),
        _asset(sheets, "inboard seal", "definition", ("G-2", 0)),
        _asset(sheets, "outboard seal", "definition", ("G-2", 1)),
        _asset(sheets, "baffle plate", "definition", ("G-2", 2)),
        _asset(sheets, "spare part", "definition", ("G-3", 0)),
        _asset(sheets, "inspection note", "definition", ("G-3", 1)),
        _asset(sheets, "guide pin", "text", ("G-3", 2)),
    ]
    return _draw(sheets), [label for label, _ in sheets], assets


def _schematics(edition):
    sheets = [
        ("V-1", ["Figure V32A: Seated plug."]),
        ("V-2", ["Figure V32A (continued): Return spring on the seated plug."]),
        ("V-3", ["Figure V32B: Lifted plug.", "Image M6: Bonnet emblem."]),
        ("11", ["Amber fault beacon means seat check is due."]),
    ]
    if edition == "r2":
        sheets.insert(0, ("V-0", ["Valve schematic revision notice."]))
    assets = [
        _asset(sheets, "V32A", "figure", ("V-1", 0), ("V-2", 0)),
        _asset(sheets, "V32B", "figure", ("V-3", 0)),
        _asset(sheets, "M6", "image", ("V-3", 1)),
        _asset(sheets, "fault beacon", "text", ("11", 0)),
    ]
    return _draw(sheets, stamp="11"), [label for label, _ in sheets], assets


def _parts(edition):
    springs = 6 if edition == "r1" else 8
    # The instruction immediately follows the table but belongs to another asset.
    sheets = [
        ("P-1", ["Table P8: Seal kit.", "Retainer rings 4", f"Wave springs {springs}",
                 "Wipe the stem with a dry chamois cloth; see Figure V32B."]),
    ]
    assets = [
        _asset(sheets, "P8", "table", ("P-1", 0), ("P-1", 1), ("P-1", 2)),
        _asset(sheets, "chamois cloth", "text", ("P-1", 3), see="V32B"),
    ]
    return _draw(sheets), ["P-1"], assets


def _bulletin():
    sheets = [
        ("B-1", ["solenoid rating: draws 250 mA at 24 V.",
                 "purge hold: wait 20 seconds before opening the bonnet.",
                 "Place the test probe on the silver pad."]),
    ]
    assets = [
        _asset(sheets, "solenoid rating", "definition", ("B-1", 0)),
        _asset(sheets, "purge hold", "definition", ("B-1", 1)),
        _asset(sheets, "test probe", "text", ("B-1", 2)),
    ]
    return _draw(sheets), ["B-1"], assets


def sample(edition="r1"):
    if edition not in ("r1", "r2"):
        raise ValueError("unknown Valve edition")
    return {"guide": _guide(), "schematics": _schematics(edition),
            "parts": _parts(edition), "bulletin": _bulletin()}


def stage(store, edition="r1", scope="valve"):
    documents = {}
    for doc, (raw, labels, assets) in sample(edition).items():
        source = store.put(f"sources/{scope}/{edition}/{doc}.pdf", raw)
        documents[doc] = dict(source=source, labels=labels, assets=assets)
    manifest = dict(schema=2, scope=scope, edition=edition, documents=documents)
    return store.put(f"manifests/{scope}/{edition}.json", json.dumps(manifest).encode())
