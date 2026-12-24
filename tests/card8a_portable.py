"""R67. Portable object transport, using a real two-page inventory and no cloud adapters."""
from copy import deepcopy
from hashlib import sha256
import unittest

from neat import core
from tests.card8a_fixture import fixture
from tools.assets8a import portable
from tools.assets8a.inventory import inventory


class BytesStore:
    """Return bytes without checking their digest to test the consumer independently."""

    def __init__(self):
        self.objects = {}
        self.reads = 0

    def put(self, key, raw):
        version = f"v{len(self.objects)+1}"
        self.objects[key, version] = raw
        return dict(key=key, version=version, sha256=sha256(raw).hexdigest())

    def get(self, ref):
        self.reads += 1
        return self.objects[ref["key"], ref["version"]]


class Portable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = fixture()
        cls.manifest = inventory(cls.raw, "pavilion", "r1", "manual", "v1", pages=[1, 2])

    def setUp(self):
        self.store = BytesStore()
        self.source = self.store.put("sources/pavilion/r1/manual.pdf", self.raw)
        self.pointer = portable.export(self.store, deepcopy(self.manifest), self.source)

    def load(self, pointer=None, scope="pavilion", source=None):
        return portable.load(self.store, self.pointer if pointer is None else pointer,
                             scope=scope, original=self.source if source is None else source)

    def root(self):
        return core.decode(self.store.get(self.pointer["root"]))

    def test_portable_registry_and_continuation(self):
        self.assertEqual(set(self.pointer), {"schema", "scope", "profile", "package_id", "root"})
        self.assertEqual(self.pointer["profile"], self.manifest["profile"])
        self.assertLessEqual(len(core.canonical(self.pointer)), 2048)
        self.assertEqual(self.pointer["schema"], "portable8a/v1")
        expected = deepcopy(self.manifest)
        expected.pop("layout")
        self.assertEqual(self.pointer["package_id"], core.identify("portable8a/v1", self.source, expected))
        got = self.load()
        self.assertEqual(got, expected)
        got["assets"].clear()
        self.assertEqual(self.load(), expected)
        root = self.root()
        self.assertEqual(root["header"]["profile"], self.pointer["profile"])
        self.assertEqual(root["original"], self.source)
        self.assertEqual([s["page"] for s in root["shards"]], [1, 2])
        second = core.decode(self.store.get(root["shards"][1]["ref"]))
        self.assertEqual(second["page"]["page"], 2)
        self.assertEqual(second["assets"], expected["assets"][1:])
        self.assertIn(dict(kind="continues", source=expected["assets"][1]["id"],
                           target=expected["assets"][0]["id"]), second["relations"])

    def test_validated_retry_has_no_writes(self):
        before = deepcopy(self.store.objects)
        replay = portable.export(self.store, dict(reversed(self.manifest.items())), self.source,
                                 previous=self.pointer)
        self.assertEqual(replay, self.pointer)
        self.assertEqual(self.store.objects, before)
        second = portable.export(self.store, self.manifest, self.source)
        self.assertEqual(second["package_id"], replay["package_id"])
        self.assertNotEqual(second["root"]["version"], replay["root"]["version"])
        self.assertEqual(self.load(second), self.load(replay))

    def test_local_release_preserves_active_version_after_rejection(self):
        first = self.pointer
        second = portable.export(self.store, self.manifest, self.source)
        old, new = first["root"], second["root"]
        self.assertEqual(old["key"], new["key"])
        self.assertNotEqual(old["version"], new["version"])
        self.assertNotEqual(old["sha256"], new["sha256"])
        active = None

        def promote(candidate):
            nonlocal active
            doc = self.load(candidate)
            active = deepcopy(candidate)
            return doc

        expected = promote(first)
        self.assertEqual(active, first)
        self.assertEqual(promote(second), expected)
        self.assertEqual(active, second)
        mixed = dict(first, root=dict(old, sha256=new["sha256"]))
        with self.assertRaises(ValueError):
            promote(mixed)
        self.assertEqual(active, second)
        self.assertEqual(self.load(active), expected)

    def test_one_page_reads_only_the_pinned_shard(self):
        first, second = self.root()["shards"]
        self.store.objects[first["ref"]["key"], first["ref"]["version"]] = b"broken"
        reads = self.store.reads
        args = dict(scope="pavilion", original=self.source)
        shard = portable.load_page(self.store, self.pointer, page=2, **args)
        self.assertEqual(self.store.reads - reads, 3)
        self.assertEqual(shard, core.decode(self.store.get(second["ref"])))
        for page in (1, 3, True):
            with self.assertRaises(ValueError):
                portable.load_page(self.store, self.pointer, page=page, **args)
        with self.assertRaises(ValueError):
            self.load()

    def test_wrong_scope_or_invocation_rejected_before_io(self):
        reads = self.store.reads
        before = deepcopy(self.store.objects)
        for extra in ({"unexpected": "value"}, {"scope": "other"}, {"package_id": "bad"},
                      {"root": dict(self.pointer["root"], key="../other")},
                      {"root": dict(self.pointer["root"], version="latest")}):
            with self.assertRaises(ValueError):
                self.load(self.pointer | extra)
        with self.assertRaises(ValueError):
            self.load(scope="elsewhere")
        missing = dict(self.pointer)
        del missing["profile"]
        args = dict(scope="pavilion", original=self.source)
        for pointer in (missing, dict(self.pointer, profile="other"), dict(self.pointer, profile=None)):
            with self.assertRaises(ValueError):
                self.load(pointer)
            with self.assertRaises(ValueError):
                portable.load_page(self.store, pointer, page=2, **args)
            with self.assertRaises(ValueError):
                portable.export(self.store, self.manifest, self.source, previous=pointer)
        with self.assertRaises(ValueError):
            portable.load(self.store, self.pointer, profile="other", **args)
        with self.assertRaises(ValueError):
            portable.load(self.store, dict(self.pointer, profile="../bad"), profile="../bad", **args)
        self.assertEqual(self.store.reads, reads)
        self.assertEqual(self.store.objects, before)

    def test_same_pdf_different_version_and_wrong_source_key(self):
        other = self.store.put(self.source["key"], self.raw)
        for source in (other, dict(self.source, key="sources/pavilion/r2/manual.pdf")):
            with self.assertRaises(ValueError):
                self.load(source=source)
            with self.assertRaises(ValueError):
                portable.export(self.store, self.manifest, source)

    def test_each_object_and_retry_are_checked(self):
        for ref in [self.source, self.pointer["root"], *(s["ref"] for s in self.root()["shards"])]:
            pair = ref["key"], ref["version"]
            saved = self.store.objects[pair]
            self.store.objects[pair] = saved + b" "
            with self.assertRaises(ValueError):
                self.load()
            with self.assertRaises(ValueError):
                portable.export(self.store, self.manifest, self.source, previous=self.pointer)
            self.store.objects[pair] = saved

    def test_rehashed_shard_still_bound_to_logical_identity(self):
        root = self.root()
        row = root["shards"][0]
        page = core.decode(self.store.get(row["ref"]))
        page["page"]["png_sha256"] = "0" * 64
        row["ref"] = self.store.put(row["ref"]["key"], core.canonical(page))
        changed = self.store.put(self.pointer["root"]["key"], core.canonical(root))
        with self.assertRaises(ValueError):
            self.load(dict(self.pointer, root=changed))

    def test_noncanonical_or_reordered_root(self):
        root = self.root()
        key = self.pointer["root"]["key"]
        for raw in (core.canonical(root) + b" ",
                    core.canonical(dict(root, shards=root["shards"][::-1]))):
            with self.assertRaises(ValueError):
                self.load(dict(self.pointer, root=self.store.put(key, raw)))
        root["header"]["profile"] = "other"
        pointer = dict(self.pointer, root=self.store.put(key, core.canonical(root)))
        reads = self.store.reads
        with self.assertRaises(ValueError):
            self.load(pointer)
        self.assertEqual(self.store.reads - reads, 1)

    def test_invalid_manifest_fails_before_any_writes(self):
        before = deepcopy(self.store.objects)
        for change in (lambda m: m.update(profile="unrecognized"),
                       lambda m: m["assets"][0].update(id="0" * 64),
                       lambda m: m["assets"][0].update(caption="missing"),
                       lambda m: m["pages"][1].update(index=0),
                       lambda m: m["relations"].pop(),
                       lambda m: m["relations"].append(dict(kind="caption", source="0"*64, target="orphan")),
                       lambda m: m["relations"].reverse(),
                       lambda m: m["assets"].reverse(),
                       lambda m: m["assets"][0].update(status="unresolved", reason="missing_predecessor"),
                       lambda m: m["relations"][-1].update(target=m["assets"][1]["id"]),
                       lambda m: m["pages"][0]["lines"][0].update(text="x" * (2 * 1024 * 1024))):
            altered = deepcopy(self.manifest)
            change(altered)
            with self.assertRaises(ValueError):
                portable.export(self.store, altered, self.source)
        self.assertEqual(self.store.objects, before)

    def test_invalid_write_receipt_cannot_publish_a_root(self):
        saved = self.store.put
        self.store.put = lambda key, raw: dict(saved(key, raw), sha256="0" * 64)
        before = len(self.store.objects)
        with self.assertRaises(ValueError):
            portable.export(self.store, self.manifest, self.source)
        writes = list(self.store.objects)[before:]
        self.assertEqual(len(writes), 1)
        self.assertTrue(writes[0][0].endswith("/pages/0001.json"))

    def test_observation_in_a_partial_window_is_stable_but_withheld(self):
        window = inventory(self.raw, "pavilion", "r1", "manual", "v1", pages=[2])
        pointer = portable.export(self.store, window, self.source)
        only, = self.load(pointer)["assets"]
        self.assertEqual(only["id"], self.manifest["assets"][1]["id"])
        self.assertEqual((only["status"], only["reason"]), ("unresolved", "missing_predecessor"))
        self.assertTrue(only["box"])
