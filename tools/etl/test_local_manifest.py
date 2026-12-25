"""R01/R04/R70. Local manifest storage keeps existing object budgets intact."""
from contextlib import closing
from hashlib import sha256
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core
from neat.store import MAX_BYTES
from . import local_manifest as manifest
from .pipeline import Objects, _object


def key(raw, scope="volumes"):
    return f"{scope}/{sha256(raw).hexdigest()}.json"


class Manifest(unittest.TestCase):
    def setUp(self):
        self.store = Objects(self.enterContext(TemporaryDirectory()))

    def test_small_unchanged_even_for_descriptor_shaped_bytes(self):
        for raw in (b'{"schema":"local-manifest/v1"}', b"m"*MAX_BYTES):
            old = _object(self.store, key(raw), raw, True)
            self.assertEqual(manifest.put(self.store, key(raw), raw, False), old)
            self.assertEqual(manifest.get(self.store, old), raw)

    def test_boundary_and_replay(self):
        raw = b"m"*MAX_BYTES + b"!"
        for name in (key(raw), key(raw, "editions")):
            ref = manifest.put(self.store, name, raw, True)
            self.assertEqual((ref["key"], ref["version"]), (name, sha256(raw).hexdigest()))
            self.assertNotEqual(ref["version"], ref["sha256"])
            self.assertLess(len(self.store.get(ref)), 2048)
            restored = Objects.existing(self.store.path.parent)
            with patch.object(restored, "put", side_effect=AssertionError("replay modified store")):
                self.assertEqual(manifest.put(restored, name, raw, False), ref)
                self.assertEqual(manifest.get(restored, ref), raw)

    def test_oversize_and_wrong_identity_before_write(self):
        raw = b"m"*(MAX_BYTES+1)
        self.assertEqual(manifest.LIMIT, 32*1024**2)
        with patch.object(self.store, "put", side_effect=AssertionError("unexpected write")):
            for name in (key(raw, "other"), key(raw+b"x"), key(raw)+".extra"):
                with self.assertRaises(ValueError):
                    manifest.put(self.store, name, raw, True)
            huge = b"z"*(manifest.LIMIT+1)
            with self.assertRaises(ValueError):
                manifest.put(self.store, key(huge), huge, True)

    def test_corrupt_or_missing_block_is_never_repaired_on_read(self):
        raw = b"a"*MAX_BYTES + b"b"
        ref = manifest.put(self.store, key(raw), raw, True)
        with closing(sqlite3.connect(self.store.path)) as db:
            for command in ("UPDATE objects SET body=X'63'", "DELETE FROM objects"):
                with db:
                    self.assertEqual(db.execute(command+" WHERE length(body)=1").rowcount, 1)
                with self.assertRaises(ValueError):
                    manifest.get(self.store, ref)
                with self.assertRaises(ValueError):
                    manifest.put(self.store, key(raw), raw, False)

    def test_altered_descriptor_and_whole_digest(self):
        raw = b"a"*MAX_BYTES + b"b"
        ref = manifest.put(self.store, key(raw), raw, True)
        desc = core.decode(self.store.get(ref))
        with closing(sqlite3.connect(self.store.path)) as db:
            last, = db.execute("SELECT name FROM objects WHERE length(body)=1").fetchone()
        changed = self.store.put(last, b"z")
        read = self.store.get
        for change in (dict(size=manifest.LIMIT+1), dict(size=len(raw)+1),
                       dict(digests=desc["digests"][::-1]), dict(digests=desc["digests"][:1]),
                       dict(digests=[desc["digests"][0], changed["sha256"]])):
            altered = core.canonical(dict(desc, **change))
            def forged(r):
                return altered if r["key"] == ref["key"] else read(r)

            with patch.object(self.store, "get", forged), self.assertRaises(ValueError):
                manifest.get(self.store, dict(ref, sha256=sha256(altered).hexdigest()))
