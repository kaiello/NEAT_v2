"""R01/R07/R08/R70. Synthetic binary originals, no parser or graph."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from hashlib import sha256
from io import BytesIO
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest
from unittest.mock import patch

from neat import core
from . import source_blocks as source
from .pipeline import Objects


class SourceBlocks(unittest.TestCase):
    def setUp(self):
        self.store = Objects(self.enterContext(TemporaryDirectory()))
        self.data = bytes(range(256)) * 1024 + b"b" * 262144 + b"tail"
        self.size = len(self.data)
        self.ref = dict(key="sources/rig/r1/notes.pdf", version="rev-3", sha256=sha256(self.data).hexdigest())

    def freeze(self, ref=None):
        expected = ref or self.ref
        return source.freeze(self.store, expected, self.size, (dict(expected), BytesIO(self.data)))

    def read(self, receipt, start=0, stop=1, guard=lambda: None):
        return source.blocks(self.store, self.ref, self.size, receipt, start, stop, guard)

    def test_version_binding_survives_reopen_and_release_change(self):
        receipt = self.freeze()
        store = Objects.existing(self.store.path.parent)
        changed = b"x" + self.data[1:]
        self.assertTrue(store.cas("EDITIONS#rig", 0, dict(generation=1, approval="other")))
        for data in (changed, changed + b"more"):
            ref = dict(self.ref, sha256=sha256(data).hexdigest())
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                source.freeze(store, ref, len(data), (dict(ref), BytesIO(data)))
        for ref in (dict(self.ref, version="rev-4"), dict(self.ref, key="sources/rig/r1/other.pdf")):
            ref["sha256"] = sha256(changed).hexdigest()
            newer = source.freeze(store, ref, self.size, (dict(ref), BytesIO(changed)))
            self.assertEqual(source.load(store, ref, self.size, newer), (ref, changed))
        self.assertEqual(source.load(store, self.ref, self.size, receipt), (self.ref, self.data))
        self.assertEqual(self.freeze(), receipt)

    def test_competing_digests_share_one_commit(self):
        ready = Barrier(2)

        def freeze(data):
            store = Objects.existing(self.store.path.parent)
            ref = dict(self.ref, sha256=sha256(data).hexdigest())
            commit = store.checkpoint

            def together(slot, receipt):
                ready.wait(timeout=10)
                commit(slot, receipt)

            with patch.object(store, "checkpoint", together):
                try:
                    return source.freeze(store, ref, len(data), (dict(ref), BytesIO(data)))
                except ValueError:
                    return None

        first, second = self.data, b"x" + self.data[1:]
        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(freeze, (first, second)))
        self.assertEqual(results.count(None), 1)
        store = Objects.existing(self.store.path.parent)
        for data, receipt in zip((first, second), results, strict=True):
            ref = dict(self.ref, sha256=sha256(data).hexdigest())
            if receipt is None:
                with self.assertRaises(ValueError):
                    source.freeze(store, ref, self.size, (dict(ref), BytesIO(data)))
            else:
                self.assertEqual(source.load(store, ref, self.size, receipt), (ref, data))

    def test_legacy_digest_marker_blocks_reads_and_rebinding(self):
        receipt = self.freeze()
        # Reproduce the old completed store with its digest-dependent state key.
        old = "FROZEN#source-blocks/" + core.identify("source-blocks/v1", self.ref)
        with closing(sqlite3.connect(self.store.path)) as db, db:
            self.assertEqual(db.execute("UPDATE state SET pk=?", (old,)).rowcount, 1)
        store = Objects.existing(self.store.path.parent)
        with self.assertRaises(ValueError):
            source.load(store, self.ref, self.size, receipt)
        with patch.object(store, "put", side_effect=AssertionError("legacy store modified")):
            for data in (self.data, b"x" + self.data[1:]):
                ref = dict(self.ref, sha256=sha256(data).hexdigest())
                with self.subTest(ref=ref), self.assertRaises(ValueError):
                    source.freeze(store, ref, self.size, (dict(ref), BytesIO(data)))

    def test_legacy_and_current_markers_cannot_coexist(self):
        receipt = self.freeze()
        old = "FROZEN#source-blocks/" + core.identify("source-blocks/v1", self.ref)
        self.store.checkpoint(old, receipt)
        with self.assertRaises(ValueError):
            next(self.read(receipt))
        with self.assertRaises(ValueError):
            self.freeze()

    def test_short_reads_and_exact_ranges(self):
        self.assertEqual((source.BLOCK, source.LIMIT), (262144, 67108864))

        class Partial(BytesIO):
            def read(self, size=-1):
                if not 0 < size <= 262144:
                    raise AssertionError("unbounded read")
                return super().read(min(size, 3103))

        receipt = source.freeze(self.store, self.ref, self.size, (dict(self.ref), Partial(self.data)))
        self.assertEqual(source.load(self.store, self.ref, self.size, receipt), (self.ref, self.data))
        for start, stop in ((0, self.size), (262143, 262147), (262144, 524288), (524288, self.size)):
            chunks = list(self.read(receipt, start, stop))
            self.assertTrue(all(type(c) is bytes and 0 < len(c) <= 262144 for c in chunks))
            self.assertEqual(b"".join(chunks), self.data[start:stop])
        for start, stop in ((True, 4), (0, True), (-1, 1), (1, 1), (2, 1), (0, self.size+1)):
            with self.subTest(start=start, stop=stop), self.assertRaises(ValueError):
                next(self.read(receipt, start, stop))

    def test_length_version_digest_and_siblings(self):
        for size in (0, True, -1, 67108865):
            with self.assertRaises(ValueError):
                source.freeze(self.store, self.ref, size, (dict(self.ref), BytesIO(self.data)))
        for ref in (dict(self.ref, version="latest"), dict(self.ref, version="null"),
                    dict(self.ref, key="../notes.pdf"), dict(self.ref, sha256="0"*64)):
            with self.assertRaises(ValueError):
                self.freeze(ref)
        for actual in (self.data[:-1], self.data+b"x", b"x"+self.data[1:]):
            with self.assertRaises(ValueError):
                source.freeze(self.store, self.ref, self.size, (dict(self.ref), BytesIO(actual)))
        receipt = self.freeze()
        for sibling in (dict(self.ref, version="rev-4"), dict(self.ref, key="sources/rig/r1/other.pdf")):
            other = self.freeze(sibling)
            self.assertNotEqual(receipt, other)
            with self.assertRaises(ValueError):
                next(self.read(other))
        with self.assertRaises(ValueError):
            source.load(self.store, self.ref, self.size-1, receipt)

    def test_observed_identity_before_writes_even_on_retry(self):
        for retry in (False, True):
            if retry:
                self.freeze()
            with (patch.object(self.store, "put", side_effect=AssertionError("unexpected write")) as put,
                  patch.object(self.store, "checkpoint", side_effect=AssertionError("unexpected marker")) as checkpoint):
                for observed in (dict(self.ref, version="rev-4"), dict(self.ref, key="sources/rig/r1/other.pdf")):
                    with self.subTest(retry=retry, observed=observed):
                        stream = BytesIO(self.data)
                        with self.assertRaises(ValueError):
                            source.freeze(self.store, self.ref, self.size, (observed, stream))
                        self.assertEqual(stream.tell(), 0)
                with self.assertRaises(ValueError):
                    source.freeze(self.store, self.ref, self.size, BytesIO(self.data))
                put.assert_not_called()
                checkpoint.assert_not_called()

    def test_retry_and_lost_unrequested_tail(self):
        with patch.object(self.store, "checkpoint", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            self.freeze()
        receipt = self.freeze()
        with patch.object(self.store, "put", side_effect=AssertionError("unexpected write")):
            self.assertEqual(self.freeze(), receipt)
            with closing(sqlite3.connect(self.store.path)) as db, db:
                self.assertEqual(db.execute("DELETE FROM objects WHERE body=?", (b"tail",)).rowcount, 1)
            with self.assertRaises(ValueError):
                next(self.read(receipt))  # Page-independent range must still check the last block.
            with self.assertRaises(ValueError):
                self.freeze()
        self.assertIsNone(self.store.read("HEAD#rig"))

    def test_damage_between_preflight_and_delivery(self):
        receipt = self.freeze()
        result = self.read(receipt, 0, self.size)
        self.assertEqual(next(result), self.data[:262144])
        get = self.store.get

        def changed(ref):
            data = get(ref)
            return b"x" * len(data) if data.startswith(b"b"*16) else data

        with patch.object(self.store, "get", changed), self.assertRaises(ValueError):
            next(result)

    def test_revocation_during_read_and_between_chunks(self):
        receipt = self.freeze()
        active = True

        def guard():
            if not active:
                raise PermissionError

        result = self.read(receipt, 0, self.size, guard)
        self.assertEqual(next(result), self.data[:262144])
        active = False
        with patch.object(self.store, "get", side_effect=AssertionError("read after revoke")), self.assertRaises(PermissionError):
            next(result)
        active, visits, get = True, 0, self.store.get

        def revoke(ref):
            nonlocal active, visits
            raw = get(ref)
            if raw == self.data[:262144]:
                visits += 1
                if visits == 2:
                    active = False
            return raw

        with patch.object(self.store, "get", revoke), self.assertRaises(PermissionError):
            next(self.read(receipt, guard=guard))

    def test_check_reads_all_blocks_without_delivery(self):
        receipt = self.freeze()
        with patch.object(self.store, "get", wraps=self.store.get) as get:
            self.assertIsNone(source.check(self.store, self.ref, self.size, receipt, lambda: None))
            self.assertEqual(get.call_count, 4)  # One receipt plus three blocks.
        with patch.object(self.store, "read", return_value=None), self.assertRaises(ValueError):
            source.check(self.store, self.ref, self.size, receipt, lambda: None)
