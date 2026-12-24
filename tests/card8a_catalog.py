"""R65. Document-level catalog contract, exercised without a live service."""
from copy import deepcopy
from hashlib import sha256
import unittest
from unittest.mock import Mock

from neat.core import canonical
from tools.assets8a.catalog import FakeCatalog, project


TEAM = "00000000-0000-4000-8000-000000000001"


def allowed(scope):
    return scope == "studio"


def sample():
    return dict(schema="assets8a/v1", scope="studio", edition="r1", document="workbook",
                version="version-1", sha256="a" * 64, profile="native-v1",
                pages=[{"quote": "Private example line."}, {"quote": "Second line."}],
                assets=[{"id": "hidden-figure"}, {"id": "hidden-entry"}],
                relations=[{"source": "hidden-entry", "target": "hidden-figure"}])


class Catalog(unittest.TestCase):
    def test_only_document_fields_cross_the_boundary(self):
        doc = sample()
        doc["pages"][0]["url"] = "https://example.invalid/file?signature=synthetic"
        original = deepcopy(doc)
        item = project(doc, TEAM, allowed)
        self.assertEqual(doc, original)
        self.assertRegex(item["name"], r"^doc-[0-9a-f]{64}$")
        self.assertEqual(item, dict(
            name=item["name"], service="neat-local", fileType="PDF", checksum=doc["sha256"],
            fileVersion=doc["version"], owners=[dict(type="team", id=TEAM)],
            extension=dict(neatScope="studio", neatEdition="r1", neatDocument="workbook",
                           neatProfile="native-v1", neatManifestSha256=sha256(canonical(doc)).hexdigest())))

    def test_canonical_retry_and_detached_reads(self):
        sink, doc = FakeCatalog(), sample()
        first = sink.upsert(doc, TEAM, allowed)
        replay = sink.upsert(dict(reversed(doc.items())), TEAM, allowed)
        self.assertEqual(first, replay)
        self.assertEqual(sink.writes, 1)
        first["extension"].clear()
        read = sink.get("studio", replay["name"], allowed)
        self.assertEqual(read, replay)
        read["owners"].clear()
        self.assertEqual(sink.get("studio", replay["name"], allowed), replay)

    def test_version_scope_and_identity_conflicts(self):
        sink, doc = FakeCatalog(), sample()
        first = sink.upsert(doc, TEAM, allowed)
        for change in (dict(sha256="b" * 64), dict(profile="ocr-v2"),
                       dict(pages=[{"quote": "Different manifest."}])):
            with self.assertRaises(ValueError):
                sink.upsert(doc | change, TEAM, allowed)
        self.assertEqual(sink.get("studio", first["name"], allowed), first)
        names = {first["name"]}
        for field, value in (("version", "version-2"), ("edition", "r2"),
                             ("document", "atlas"), ("scope", "other")):
            other = sink.upsert(doc | {field: value}, TEAM, lambda _: True)
            self.assertNotIn(other["name"], names)
            names.add(other["name"])
        self.assertEqual(sink.writes, len(names))
        self.assertIsNone(sink.get("other", first["name"], lambda _: True))

    def test_unauthorized_input_is_never_serialized(self):
        sink = FakeCatalog()
        denied = dict(scope="elsewhere", unreadable=object())
        self.assertIsNone(project(denied, TEAM, allowed))
        self.assertIsNone(sink.upsert(denied, TEAM, allowed))
        self.assertIsNone(project(sample(), TEAM, lambda _: "yes"))
        self.assertEqual(sink.writes, 0)

    def test_access_changes_during_projection_write_and_read(self):
        doc, sink = sample(), FakeCatalog()
        self.assertIsNone(project(doc, TEAM, Mock(side_effect=[True, False])))
        self.assertIsNone(sink.upsert(doc, TEAM, Mock(side_effect=[True, True, False])))
        name = project(doc, TEAM, allowed)["name"]
        self.assertIsNone(sink.get("studio", name, allowed))
        self.assertEqual(sink.writes, 0)
        sink.upsert(doc, TEAM, allowed)
        self.assertIsNone(sink.get("studio", name, Mock(side_effect=[True, False])))
        self.assertIsNone(sink.get("studio", name, lambda _: False))

    def test_reject_malformed_identity_and_unsafe_values(self):
        doc = sample()
        for field, value in (("schema", "assets8a/v2"), ("sha256", "A" * 64), ("sha256", "short"),
                             ("edition", "../other"), ("document", "title with text"),
                             ("profile", "native?token=synthetic"), ("version", "null"),
                             ("version", "latest"), ("version", "https://example.invalid/v"),
                             ("version", "a" * 129), ("version", 7), ("pages", "text")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                project(doc | {field: value}, TEAM, allowed)
        for owner in ("", "owner@example.invalid", "00000000-0000-0000-0000-000000000000"):
            with self.assertRaises(ValueError):
                project(doc, owner, allowed)
