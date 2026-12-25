"""R01–R04/R07–R08/R10/R17/R70. Advisory routing over mock receipts, with no storage or ETL calls."""
from dataclasses import dataclass, replace
from hashlib import sha256

from neat import core
from neat.core import require
from neat.store import validate_ref


@dataclass(frozen=True)
class ReviewPin:
    """From the independent authority, never inferred from the review itself."""
    reviewer: str
    receipt: str
    evidence: str


@dataclass(frozen=True)
class Pins:
    """Trusted inventory, current run and independently obtained receipt digests."""
    identity: str
    run: str
    preflight: str
    review: ReviewPin | None = None


def _receipt(raw: bytes, expected: str, schema: str, fields: str) -> dict:
    require(type(raw) is bytes and 0 < len(raw) <= 4096)
    require(core.matches(core.ID, expected) and sha256(raw).hexdigest() == expected)
    record = core.decode(raw)
    core.shape(record, "schema " + fields)
    require(record["schema"] == schema and core.canonical(record) == raw)
    return record


def _source(ref: dict, size: int, scope: str) -> None:
    require(type(size) is int and 0 < size < 2**63)
    validate_ref(ref)
    require(ref["key"].startswith(f"sources/{scope}/"))


def _route(current: Pins, receipt: bytes, review: bytes | None) -> str:
    require(type(current) is Pins and core.matches(core.ID, current.identity) and core.matches(core.ID, current.run))
    row = _receipt(receipt, current.preflight, "preflight/v1",
                   "scope document edition source size run issuer outcome reason")
    require(all(core.matches(core.SLUG, row[k]) for k in ("scope", "document", "edition", "issuer")))
    _source(row["source"], row["size"], row["scope"])
    identity = core.identify("source/v1", row["scope"], row["document"], row["edition"], row["source"], row["size"])
    require(identity == current.identity and row["run"] == current.run)
    require((review is None) == (current.review is None))
    if row["outcome"] == "accepted":
        require(row["reason"] is None and review is None)
        return "canonical_etl"

    require(row["outcome"] == "held" and row["reason"] in ("unsupported_format", "inconclusive"))
    if review is None:
        return "independent_review"
    pin = current.review
    require(type(pin) is ReviewPin and core.matches(core.ID, pin.evidence))
    decision = _receipt(review, pin.receipt, "format-review/v1",
                        "preflight reviewer evidence decision replacement")
    require(decision["preflight"] == current.preflight and decision["evidence"] == pin.evidence)
    require(core.matches(core.SLUG, pin.reviewer) and decision["reviewer"] == pin.reviewer != row["issuer"])
    other = decision["replacement"]
    if decision["decision"] == "propose_replacement":
        core.shape(other, "source size")
        _source(other["source"], other["size"], row["scope"])
        other = other["source"]
        original = row["source"]
        require((other["key"], other["version"]) != (original["key"], original["version"]))
        require(other["sha256"] != original["sha256"])
        return "held_replacement"
    require(other is None and decision["decision"] in ("recommend_recheck", "quarantine"))
    return "held_for_recheck" if decision["decision"] == "recommend_recheck" else "quarantine"


def plan(current: Pins, receipt: bytes, review: bytes | None = None, *,
         history: tuple[Pins, ...], expected: int) -> tuple[str, tuple[Pins, ...] | None]:
    """Advise only. None means no append. The canonical gate must still run."""
    try:
        require(type(history) is tuple and type(expected) is int and len(history) == expected <= 2)
        action = _route(current, receipt, review)
        prior = () if review is None else (replace(current, review=None),)
        proposed = prior + (current,)
        require(history == prior or history == proposed)
        return action, proposed
    except (ValueError, RecursionError):
        return "quarantine", None
