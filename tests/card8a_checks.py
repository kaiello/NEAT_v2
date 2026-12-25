"""R61–R63. Public desktop inventory and exact-pixel boundaries, run explicitly."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image

from neat.core import canonical
from tests.card8a_fixture import fixture, gold
from tools.assets8a.inventory import inventory
from tools.assets8a.preview import preview, review


def digest(raw):
    return sha256(raw).hexdigest()


class LocalPreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = fixture()
        cls.m = inventory(cls.raw, "atelier", "r1", "manual", "one")
        cls.pin = digest(canonical(cls.m))
        cls.asset = next(a for a in cls.m["assets"] if a["name"] == "A1" and not a["continued"])

    def test_authority_is_separate_from_the_proposal(self):
        item = self.asset
        self.assertEqual(item["status"], "candidate")
        self.assertEqual(item["caption"], next(g["caption"] for g in gold() if g["name"] == "A1"))
        full = preview(self.raw, self.m, self.pin, item["id"])
        self.assertEqual(full.mode, "page")
        self.assertEqual(full.png[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(full.sha256, digest(full.png))
        checked = review(self.m, self.pin, [item["id"]])
        part = preview(self.raw, self.m, self.pin, item["id"], checked)
        self.assertEqual(part.mode, "region")
        self.assertEqual(part.sha256, digest(part.png))
        with Image.open(BytesIO(full.png)) as page, Image.open(BytesIO(part.png)) as crop:
            self.assertEqual(page.crop(part.pixels).tobytes(), crop.tobytes())
            self.assertLess(crop.width * crop.height, page.width * page.height)

    def test_tampering_and_wrong_version(self):
        key = self.asset["id"]
        approved = review(self.m, self.pin, [key])
        for field, value in (("scope", "other"), ("edition", "r2"), ("profile", "other"),
                             ("sha256", "0"*64), ("version", "two"), ("document", "false")):
            with self.assertRaises(ValueError):
                preview(self.raw, self.m | {field: value}, self.pin, key, approved)
        for field, value in (("page", 2), ("label", "X-9"), ("box", [-1, 0, 200, 200]),
                             ("caption", "substituted"), ("id", "1"*64)):
            changed = deepcopy(self.m)
            next(a for a in changed["assets"] if a["id"] == key)[field] = value
            with self.assertRaises(ValueError):
                preview(self.raw, changed, digest(canonical(changed)), key, approved)
        with self.assertRaises(ValueError):
            preview(self.raw[:-1], self.m, self.pin, key, approved)
        with self.assertRaises(ValueError):
            preview(self.raw, self.m, self.pin, "0"*64)
        with self.assertRaises(ValueError):
            review(self.m, self.pin, [key, key])

    def test_no_guessing_and_explicit_continuation(self):
        unresolved = [a for a in self.m["assets"] if a["status"] == "unresolved"]
        self.assertTrue(unresolved)
        for item in unresolved:
            with self.assertRaises(ValueError):
                review(self.m, self.pin, [item["id"]])
            self.assertEqual(preview(self.raw, self.m, self.pin, item["id"]).mode, "page")
        linked = [edge for edge in self.m["relations"] if edge["kind"] == "continues"]
        self.assertTrue(any(edge["target"] == self.asset["id"] for edge in linked))
        isolated = inventory(self.raw, "atelier", "r1", "manual", "one", [self.asset["page"]+1])
        self.assertFalse(any(r["kind"] == "continues" for r in isolated["relations"]))
        self.assertTrue(any(a["reason"] == "missing_predecessor" for a in isolated["assets"]))

    def test_window_and_revision(self):
        for pages in ([], [False], [0], [-1], [2, 1], [1, 1], [100], list(range(1, 18))):
            with self.assertRaises(ValueError):
                inventory(self.raw, "atelier", "r1", "manual", "one", pages)
        changed = inventory(fixture("r2"), "atelier", "r2", "manual", "two")
        later = next(a for a in changed["assets"] if a["name"] == "A1" and not a["continued"])
        self.assertNotEqual(self.asset["page"], later["page"])
        self.assertNotEqual(self.asset["id"], later["id"])
        self.assertEqual(self.asset["label"], later["label"])

    def test_cli_valid_page_and_invalid_pin(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root / "original.pdf"
            raw.write_bytes(self.raw)
            out = root / "manifest.json"
            command = [sys.executable, "-B", "-m", "tools.assets8a"]
            args = ["inventory", "--pdf", str(raw), "--sha256", digest(self.raw),
                    "--scope", "atelier", "--edition", "r1", "--document", "manual",
                    "--version", "one", "--output", str(out)]
            result = subprocess.run(command+args, check=True, capture_output=True)
            self.assertNotIn(str(raw).encode(), result.stdout)
            self.assertEqual(json.loads(out.read_bytes()), self.m)
            target = root / "view.png"
            args = ["preview", "--pdf", str(raw), "--manifest", str(out),
                    "--asset", self.asset["id"], "--output", str(target)]
            for bad in (["--pin", "0"*64], ["--pin", self.pin, "--box", "1,1,99,99"]):
                self.assertNotEqual(subprocess.run(command+args+bad, capture_output=True).returncode, 0)
                self.assertFalse(target.exists())
            valid = subprocess.run(command+args+["--pin", self.pin], check=True, capture_output=True)
            self.assertEqual(json.loads(valid.stdout)["sha256"], digest(target.read_bytes()))
            self.assertEqual(json.loads(valid.stdout)["mode"], "page")

    def test_window_does_not_renumber_or_change_asset_identity(self):
        narrow = inventory(self.raw, "atelier", "r1", "manual", "one", [3, 7])
        self.assertEqual([p["page"] for p in narrow["pages"]], [3, 7])
        self.assertEqual([a["id"] for a in narrow["assets"]],
                         [a["id"] for a in self.m["assets"] if a["page"] in (3, 7)])
        self.assertEqual(len({tuple(p["box"]) for p in narrow["pages"][0]["placements"]
                              if p["kind"] == "raster"}), 2)
        rotated = narrow["pages"][1]["geometry"]
        self.assertEqual((rotated["rotation"], rotated["crop"]), (90, [20, 30, 420, 510]))
