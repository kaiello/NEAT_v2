"""R01/R03/R42. Typed view of the verified release, preserving reader evidence IDs."""
from dataclasses import dataclass
import re
from typing import Literal, TypedDict

from neat import core
from neat.core import require
from tools.assets8a.portable import Ref
from .hybrid import bridge


class Head(TypedDict):
    scope: str
    build: str
    edition: str
    ticket: str
    generation: int
    access: dict[str, list[str]]


class Entry(bridge.Part):
    evidence: str
    asset: str
    key: str
    kind: str
    document: str
    source: Ref
    header: str | None
    origin: Literal["inventory", "printed_caption"] | None


@dataclass(frozen=True)
class Registry:
    head: Head
    entries: dict[str, Entry]
    bundle: bridge.Bundle
    index: dict
    edges: list[dict]


def _links(asset: dict) -> list[bridge.Link]:
    """Only the reviewed manifest's target qualifies. Ignore inferred ETL signals."""
    if "see" not in asset:
        return []
    key, target = asset["key"], asset["see"]
    quote = asset["parts"][0]["quote"]
    if asset["kind"] == "definition":
        require(quote == f"{key}: See {target}.")
        return [bridge.Link(source=key, target=target, part=0, start=len(key)+6, relation="redirect")]
    # A printed figure reference can nominate the target without becoming
    # a literal See redirect. Preserve every exact, qualified span.
    pattern = r"(?<![\w-])(?:figure|image|table|see)\s+(" + re.escape(target) + r")(?=$|[\s,;:!?]|\.(?:\s|$))"
    spans = [m.start(1) for m in re.finditer(pattern, quote, re.ASCII | re.I)]
    require(spans)
    return [bridge.Link(source=key, target=target, part=0, start=i, relation="reference") for i in spans]


def _parts(asset: dict, source: Ref, stored: dict, entries: dict[str, Entry]) -> list[bridge.Part]:
    kind, key = asset["kind"], asset["key"]
    parts = []
    header = occurrence = origin = None
    for part in asset["parts"]:
        eid, page = part["id"], part["page"]
        row = stored[eid]
        require(eid not in entries and row["asset"] == asset["id"] and row["kind"] == kind
                and all(row[k] == part[k] for k in ("document", "page", "label", "line")))
        if kind in ("definition", "text"):
            role = "passage"
            require(row["occurrence"] is None)
        elif parts and page == parts[-1]["page"]:
            require(kind == "table" and row["occurrence"] is None and header is not None)
            role = "row"
        else:
            role = "continuation" if parts else "caption"
            header = eid if kind == "table" else None
            occurrence = row["occurrence"]
            origin = "inventory"
            if occurrence is None:
                # The layout grammar excludes images and unnumbered captions.
                # Bind only the printed line, never a guessed object or region.
                occurrence = core.identify("printed-caption", source, page, part["line"], part["quote"])
                origin = "printed_caption"
        segment = bridge.Part(page=page, label=part["label"], line=part["line"], method=part["method"],
                              quote=part["quote"], occurrence=occurrence, role=role, region=None)
        parts.append(segment)
        entries[eid] = Entry(**segment, evidence=eid, asset=asset["id"], key=key, kind=kind,
                             document=part["document"], source=source, header=header, origin=origin)
    return parts


def project(head: Head, index: dict, stored: dict) -> Registry:
    """Internal adapter. Call only after verifying all sealed versions and the reader projection."""
    require(all(head[k] == index[k] for k in ("scope", "edition", "build")))
    docs = {k: bridge.Document(source=ref, pages=len(index["pages"][k]), assets=[])
            for k, ref in index["sources"].items()}
    entries: dict[str, Entry] = {}
    bundle = bridge.Bundle(schema="qualified/v2", scope=head["scope"], edition=head["edition"],
                           documents=docs, links=[])
    for asset in index["assets"]:
        doc = docs[asset["document"]]
        parts = _parts(asset, doc["source"], stored, entries)
        doc["assets"].append(bridge.Asset(key=asset["key"], kind=asset["kind"], parts=parts))
        bundle["links"].extend(_links(asset))
    require(entries.keys() == stored.keys())
    # Keep the reader's IDs on the activated graph. A separately imported
    # canonical bundle has a different build domain and different IDs.
    edges = bridge._edges({a["key"]: a for a in index["assets"]}, bundle["links"], bundle=True)
    routes = {k: index[k] for k in ("scope", "edition", "build", "sources", "assets")}
    routes["projection"] = core.identify("qualified-route", routes, edges)
    return Registry(head, entries, bundle, routes, edges)
