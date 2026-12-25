"""R01/R04/R70. Bounded local manifests over unchanged immutable object limits."""
from hashlib import sha256

from neat import core
from neat.core import require
from neat.store import MAX_BYTES, validate_ref
from tools.assets8a import portable
from tools.assets8a.portable import Ref
from .pipeline import Objects, _object

LIMIT = 32 * 1024**2
_SCHEMA = "local-manifest/v1"


def _prefix(key: str, digest: str) -> str:
    require(core.matches(core.ID, digest) and key in (f"editions/{digest}.json", f"volumes/{digest}.json"))
    return f"manifest-blocks/v1/{key}"


def put(store: Objects, key: str, raw: bytes, write: bool) -> Ref:
    """Publish the descriptor last. On replay compare every previously sealed byte."""
    require(type(write) is bool and type(raw) is bytes and len(raw) <= LIMIT)
    if len(raw) <= MAX_BYTES:
        return _object(store, key, raw, write)
    digest = sha256(raw).hexdigest()
    prefix = _prefix(key, digest)
    digests = [_object(store, f"{prefix}/{offset}", raw[offset:offset+MAX_BYTES], write)["sha256"]
               for offset in range(0, len(raw), MAX_BYTES)]
    descriptor = core.canonical(dict(schema=_SCHEMA, size=len(raw), digests=digests))
    return _object(store, key, descriptor, write, version=digest)


def get(store: Objects, ref: Ref) -> bytes:
    """Only a large manifest has a descriptor digest distinct from the pinned version."""
    validate_ref(ref)
    if ref["version"] == ref["sha256"]:
        return store.get(ref)
    prefix = _prefix(ref["key"], ref["version"])
    doc = portable._json(store, ref, portable.ROOT_LIMIT)
    core.shape(doc, "schema size digests")
    size, digests = doc["size"], doc["digests"]
    require(doc["schema"] == _SCHEMA and type(size) is int and MAX_BYTES < size <= LIMIT)
    offsets = range(0, size, MAX_BYTES)
    require(type(digests) is list and len(digests) == len(offsets))
    chunks = []
    for offset, digest in zip(offsets, digests, strict=True):
        require(core.matches(core.ID, digest))
        block = Ref(key=f"{prefix}/{offset}", version=digest, sha256=digest)
        length = min(MAX_BYTES, size-offset)
        data = portable._read(store, block, length)
        require(len(data) == length)
        chunks.append(data)
    raw = b"".join(chunks)
    require(sha256(raw).hexdigest() == ref["version"])
    return raw
