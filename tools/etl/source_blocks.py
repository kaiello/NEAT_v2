"""R01/R04/R07/R08/R70. Immutable local originals with guarded binary delivery."""
from contextlib import closing
from hashlib import sha256
import sqlite3
from typing import BinaryIO, Callable, Iterator

from neat import core
from neat.core import require
from tools.assets8a import portable
from tools.assets8a.portable import Ref
from .pipeline import Objects, _object

BLOCK = 256 * 1024
LIMIT = 64 * 1024**2
Guard = Callable[[], None]


def _prefix(ref: dict, size: int) -> str:
    core.shape(ref, "key version sha256")
    require(core.matches(rf"sources/{core.SLUG}/{core.SLUG}/{core.SLUG}\.pdf", ref["key"]))
    portable._ref(ref, ref["key"])
    require(type(size) is int and 0 < size <= LIMIT)
    return "source-blocks/" + core.identify("source-blocks/v1", ref)


def _slot(store: Objects, ref: dict) -> str:
    """Old digest-keyed stores can contain conflicting versions. Require a fresh store."""
    with closing(sqlite3.connect(store.path)) as db:
        if db.execute("SELECT 1 FROM state WHERE pk GLOB 'FROZEN#source-blocks/*' LIMIT 1").fetchone():
            raise ValueError("legacy_frozen_sources_require_a_fresh_store")
    # All competing digests and approvals must contend for the same checkpoint.
    return "SOURCE-VERSION#" + core.identify("frozen-version/v2", ref["key"], ref["version"])


def _take(stream: BinaryIO, length: int) -> bytes:
    buf = bytearray()
    while len(buf) < length:
        remaining = length - len(buf)
        piece = stream.read(remaining)
        require(type(piece) is bytes and 0 < len(piece) <= remaining)
        buf.extend(piece)
    return bytes(buf)


def freeze(store: Objects, ref: dict, size: int, opened: tuple[Ref, BinaryIO]) -> Ref:
    """Finish with a single marker. A retry of a completed freeze is read-only."""
    prefix = _prefix(ref, size)
    require(type(opened) is tuple and len(opened) == 2)
    observed, stream = opened
    require(type(observed) is dict and observed == ref)
    observed = Ref(**observed)
    slot = _slot(store, observed)
    prior = store.read(slot)
    fresh = prior is None
    if not fresh:
        core.shape(prior, "generation ref")
        portable._ref(prior["ref"], prefix + "/receipt.json")
    whole, digests = sha256(), []
    for offset in range(0, size, BLOCK):
        part = _take(stream, min(BLOCK, size-offset))
        whole.update(part)
        digests.append(_object(store, f"{prefix}/{offset}", part, fresh)["sha256"])
    require(stream.read(1) == b"" and whole.hexdigest() == observed["sha256"])
    raw = core.canonical(dict(source=observed, size=size, block=BLOCK, digests=digests))
    receipt = _object(store, prefix + "/receipt.json", raw, fresh)
    if fresh:
        store.checkpoint(slot, receipt)
    require(store.read(slot) == dict(generation=1, ref=receipt))
    return receipt


def _read(store: Objects, ref: Ref, length: int, guard: Guard) -> bytes:
    guard()
    data = portable._read(store, ref, length)
    require(len(data) == length)
    guard()
    return data


def _preflight(store: Objects, ref: dict, size: int, receipt: Ref, guard: Guard) -> tuple[Ref, list[Ref]]:
    prefix = _prefix(ref, size)
    portable._ref(receipt, prefix + "/receipt.json")
    require(receipt["version"] == receipt["sha256"])
    guard()
    slot = _slot(store, ref)
    guard()
    require(store.read(slot) == dict(generation=1, ref=receipt))
    guard()
    doc = portable._json(store, receipt, portable.ROOT_LIMIT)
    guard()
    core.shape(doc, "source size block digests")
    digests = doc["digests"]
    offsets = range(0, size, BLOCK)
    require(doc["source"] == ref and type(doc["size"]) is int and doc["size"] == size
            and doc["block"] == BLOCK and type(digests) is list and len(digests) == len(offsets))
    whole, refs = sha256(), []
    for offset, digest in zip(offsets, digests, strict=True):
        require(core.matches(core.ID, digest))
        part = Ref(key=f"{prefix}/{offset}", version=digest, sha256=digest)
        whole.update(_read(store, part, min(BLOCK, size-offset), guard))
        refs.append(part)
    require(whole.hexdigest() == ref["sha256"])
    return doc["source"], refs


def check(store: Objects, ref: dict, size: int, receipt: Ref, guard: Guard) -> None:
    """Verify an entire original without assembling or returning the bytes."""
    _preflight(store, ref, size, receipt, guard)


def blocks(store: Objects, ref: dict, size: int, receipt: Ref,
           start: int, stop: int, guard: Guard) -> Iterator[bytes]:
    """Verify the entire original first, then reread the requested half-open range."""
    require(type(start) is int and type(stop) is int and type(size) is int and 0 <= start < stop <= size)
    _, refs = _preflight(store, ref, size, receipt, guard)
    yield from _deliver(store, refs, size, start, stop, guard)


def _deliver(store: Objects, refs: list[Ref], size: int, start: int, stop: int, guard: Guard) -> Iterator[bytes]:
    for offset in range(start - start % BLOCK, stop, BLOCK):
        part = _read(store, refs[offset // BLOCK], min(BLOCK, size-offset), guard)
        yield part[max(0, start-offset):stop-offset]


def load(store: Objects, ref: dict, size: int, receipt: Ref) -> tuple[Ref, bytes]:
    """Only the bounded PDF staging job materializes a complete original."""
    observed, refs = _preflight(store, ref, size, receipt, lambda: None)
    return observed, b"".join(_deliver(store, refs, size, 0, size, lambda: None))
