"""R07/R08/R17/R42/R52. Reviewed X/Y on an authenticated local edition collection."""
from dataclasses import dataclass
import re
from types import MappingProxyType
from typing import Mapping

from neat import core
from neat.core import require
from tools.assets8a.contract import parse as caption
from tools.etl import collection_search as base, edition_reader, editions
from tools.grounded import printed
from . import question
from .contract import Review
from .reader import Matrix

_UNPINNED = object()
_CELL = re.compile(r"\b(?:xy|rows?|cols?|columns?|cells?|intersection)\b|\|", re.I)
_DETAIL = re.compile(r"\b(?:values?|entry|entries|sum|total|average|calculate)\b", re.I)
_LINK = re.compile(r"xy1\.([a-f0-9]{64})([a-f0-9]{64})[a-f0-9]{64}")


def _address(source) -> tuple[str, str, str] | None:
    if source is _UNPINNED:
        return None
    core.shape(source, "document edition version")
    pin = editions.Target.pinned(dict(source, key="cell"))
    return pin.document, pin.edition, pin.version


def _owners(client, session, pin, table):
    """A repeated printed ID competes before either axes or slots are inspected."""
    who, check, record, plan = session
    eligible = [mid for mid, m in plan.members.items() if pin is None or base._address(m) == pin]
    if not eligible:
        return None
    # As for unpinned structured Search, a denied member cannot break a tie.
    for mid in eligible:
        check(mid)
    matches = []
    for mid in eligible:
        member, _ = client._member(who, check, record, plan, mid)
        for asset in member.index["assets"]:
            if asset["kind"] != "table":
                continue
            key = asset["key"]
            require(caption(asset["parts"][0]["quote"]) == ("table", key, False))
            if key.casefold() == table.casefold():
                matches.append((mid, asset))
    for mid in eligible:
        check(mid)
    return matches


def _terminal(asset: dict, proof: dict) -> bool:
    """Keep competing owners and axes. Only screen the selected factual witness."""
    nodes = [proof["cell"], *proof["row"]["headers"], *proof["column"]["headers"],
             proof["footnote"], proof["span_scope"]]
    return printed.terminal(asset) and not any(
        printed._reference(node["text"], anywhere=True) for node in nodes if node is not None)


def _locator(who, ticket, mid, digest, slot, anchor):
    # The member ticket includes the collection generation and access map.
    return "xy1." + mid + slot + core.identify("collection-cell/v1", who, ticket, mid, digest, slot, anchor)


def enable(client: edition_reader.Reader, *, reviews: dict[str, Review]):
    """Trusted operator binding. Reviews are never supplied by the question."""
    require(isinstance(client, edition_reader.Reader) and type(reviews) is dict)
    require(reviews.keys() <= client.live.engines.keys())
    return Collection(client, MappingProxyType(reviews.copy()))


@dataclass(frozen=True)
class Collection:
    client: edition_reader.Reader
    reviews: Mapping[str, Review]

    def search(self, request: dict) -> dict:
        """Keep exact page navigation separate from typed cell evidence."""
        if type(request) is dict and set(request) in ({"question"}, {"question", "source"}):
            return self.ask(request["question"], source=request.get("source", _UNPINNED))
        return self.client.search(request)

    def _matrix(self, session, mid):
        who, check, record, plan = session
        check(mid)
        return Matrix(base._bind(self.client.live, who, check, record, plan, mid), self.reviews[mid])

    def ask(self, text: str, *, source=_UNPINNED) -> dict:
        try:
            if type(text) is not str or not text.isprintable() or not 0 < len(text) <= 240:
                return dict(status="abstained")
            # Keep punctuation and suffixes intact until the reviewed axes can compete.
            parsed = question.parse(text)
            if parsed is None:
                detail = re.search(r"\btables?\b", text, re.I) and _DETAIL.search(text)
                if source is not _UNPINNED or _CELL.search(text) or detail:
                    return dict(status="abstained")
                return self.client.ask(text)
            session = self.client._begin()
            who, _, _, plan = session
            owners = _owners(self.client, session, _address(source), parsed["table"])
            if owners is None:
                return dict(status="abstained")
            if not owners:
                return dict(status="abstained", disposition="absent")
            if len(owners) > 1:
                return dict(status="ambiguous", clarification=True,
                            prompt="Specify one document, edition and source version.")
            (mid, asset), = owners
            member = plan.members[mid]
            matrix = self._matrix(session, mid)
            head = matrix.current(who)
            result = matrix.lookup(who, dict(question=text, edition=head["edition"], generation=head["generation"]))
            if result["status"] != "verified":
                require(result["status"] in ("ambiguous", "abstained") and "evidence" not in result)
                return result
            row, = result["evidence"]
            proof = row["proof"]
            require(row["asset_id"] == asset["id"] and row["role"] == "support" and row["part_role"] == "cell")
            require(proof["review"] == matrix.review.digest and proof["state"] in ("value", "range"))
            require(member.occurrences[proof["caption"]] == row["occurrence"])
            if not _terminal(asset, proof):
                return dict(status="abstained")
            # Never export the single-member URL from a collection.
            row.pop("link")
            locator = _locator(who, head["ticket"], mid, proof["review"], row["id"], proof["caption"])
            row.update(key=asset["key"], edition=head["edition"], version=member.ref["version"],
                       sha256=member.ref["sha256"], locator=locator)
            matrix._finish(who, head)
            return dict(status="sources", evidence=[row])
        except Exception:
            return dict(status="withheld")

    def open(self, locator: str, span: str | None = None) -> edition_reader.Reply:
        """Resolve the exact slot on the current review before opening its physical page."""
        match = _LINK.fullmatch(locator) if type(locator) is str else None
        if not match:
            return self.client.open(locator, span)
        try:
            mid, slot = match.groups()
            session = self.client._begin()
            who, check, record, plan = session
            member, _ = self.client._member(who, check, record, plan, mid)
            matrix = self._matrix(session, mid)
            head = matrix.current(who)
            _, paths, _ = matrix._snapshot(who, head)
            path = paths[slot]
            anchor = path["anchor"]
            require(path["state"] in ("value", "range"))
            require(locator == _locator(who, head["ticket"], mid, matrix.review.digest, slot, anchor["caption"]))
            require(anchor["source"] == member.ref and member.occurrences[anchor["caption"]] == anchor["occurrence"])
            asset, = (a for a in member.index["assets"] if a["key"] == anchor["table"])
            require(asset["kind"] == "table" and _terminal(asset, path))
            part = dict(id=anchor["caption"], page=anchor["page"])
            original = edition_reader._locator(self.client.live, who, member, part)

            def guarded():
                # Reader.open checks its session before and after block I/O and
                # immediately before streaming the prefetched first block.
                check(mid)
                matrix.review.check(head["ticket"])
                return plan.scope, who

            return edition_reader.Reader(self.client.live, guarded).open(original, span)
        except Exception:
            return edition_reader.Reply(404, {"Cache-Control": "private, no-store"}, iter(()))
