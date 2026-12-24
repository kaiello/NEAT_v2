"""R69. The four public synthetic scans fail closed on drift."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zlib

from neat import fixtures, scans
from tools import scan_fixture


class ScanChecks(unittest.TestCase):
    def test_missing_tampered_and_resized(self):
        packed = scans.FILE.read_bytes()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "scans.bin"
            with patch.object(scans, "FILE", path):
                for data in (None, packed[:-1], packed + b"x", bytes(len(packed))):
                    if data is not None:
                        path.write_bytes(data)
                    with self.subTest(size=path.exists() and path.stat().st_size):
                        with self.assertRaises((OSError, ValueError)):
                            fixtures.sample("r1")

    def test_links(self):
        with TemporaryDirectory() as tmp:
            original = Path(tmp) / "original"
            original.write_bytes(scans.FILE.read_bytes())
            path = Path(tmp) / "link"
            with patch.object(scans, "FILE", path):
                if os.name != "nt":
                    path.symlink_to(original)
                    with self.assertRaises(ValueError):
                        fixtures.sample("r1")
                    path.unlink()
                    parent = Path(tmp) / "linked"
                    parent.symlink_to(tmp, target_is_directory=True)
                    with patch.object(scans, "FILE", parent / "original"):
                        with self.assertRaises(ValueError):
                            fixtures.sample("r1")
                path.hardlink_to(original)
                with self.assertRaises(ValueError):
                    fixtures.sample("r1")

    def test_single_bounded_stream(self):
        size = 7_387_200
        valid = zlib.compress(bytes(size))
        self.assertEqual(len(scans._inflate(valid)), size)
        for data in (valid[:-1], valid + b"x", valid + valid, zlib.compress(bytes(size - 1)),
                     zlib.compress(bytes(size + 1))):
            with self.assertRaises(ValueError):
                scans._inflate(data)

    def test_pre_render_binding(self):
        stage = fixtures._draw([("7", ["Blue marker inside green tray."])])
        for label, raw in (("7", stage + b"x"), ("8", stage), ("unknown", stage)):
            with self.assertRaises(ValueError):
                with scans.sheet(label, raw):
                    self.fail("unbound sheet")

    def test_rgb_binding(self):
        with patch.object(scans, "_inflate", return_value=bytes(7_387_200)):
            with self.assertRaises(ValueError):
                fixtures.sample("r1")

    def test_diagnostic_only_writes_approved_bytes_once(self):
        packed = scans.FILE.read_bytes()
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "scans.bin"
            with self.assertRaises(ValueError):
                scan_fixture.write(path, bytes(len(packed)))
            self.assertFalse(path.exists())
            scan_fixture.write(path, packed)
            with self.assertRaises(FileExistsError):
                scan_fixture.write(path, packed)
            self.assertEqual(path.read_bytes(), packed)
