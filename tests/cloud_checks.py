"""R69. Offline controls for the verifier, separate from reader discovery."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tools import verify


class Cloud(unittest.TestCase):
    def test_cache_identity_and_bytes(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            wheel = root / "a.whl"
            wheel.write_bytes(b"pinned")
            pins = {sha256(b"pinned").hexdigest()}
            verify.wheels(root, pins)
            wheel.write_bytes(b"edited")
            with self.assertRaises(ValueError):
                verify.wheels(root, pins)
            wheel.unlink()
            with self.assertRaises(ValueError):
                verify.wheels(root, pins)
            other = root / "other"
            other.write_bytes(b"pinned")
            wheel.symlink_to(other)
            with self.assertRaises(ValueError):
                verify.wheels(root, pins)
            wheel.unlink()
            wheel.write_bytes(b"pinned")
            with self.assertRaises(ValueError):
                verify.wheels(root, pins)

    def test_stale_or_partial_preparation(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            marker = root / "identity"
            for value in (None, "old", "current"):
                if value:
                    marker.write_text(value)
                with self.assertRaises(ValueError):
                    verify.check_cache(root, "current", set())

    def test_lock_includes_existing_wheel_and_runtime_pins(self):
        packages = verify.lock()
        for name in ("requirements.txt", "requirements-rank.txt", "requirements-reader.txt"):
            for line in (verify.ROOT / name).read_text().splitlines():
                if line and not line.startswith("#"):
                    key, version = line.split()[0].split("==")
                    self.assertEqual(packages[key.lower()][0], version)
                    if " --hash=" in line:
                        self.assertEqual(packages[key.lower()][1], line.split("sha256:")[1])

    def test_zero_exit_is_not_sufficient(self):
        windows = "test_rank.LocalE5.test_windows_scoring_after_docling_import"
        good = dict(total=294, skipped=[windows], failures=[], errors=[], unexpected=[])
        self.assertTrue(verify.passed(good, 294, [windows]))
        for change in (dict(total=293), dict(skipped=[]), dict(skipped=["other"]),
                       dict(errors=["error"]), dict(failures=["failed"]), dict(unexpected=["x"])):
            self.assertFalse(verify.passed({**good, **change}, 294, [windows]))

    def test_runtime_environment_does_not_inherit_ambient_config(self):
        from unittest.mock import patch
        with patch.dict("os.environ", {"PYTHONPATH": "wrong", "NEAT_MODEL_DIR": "wrong",
                                       "DOCKER_HOST": "remote", "AWS_PROFILE": "ambient"}):
            env = verify.environment(Path("scratch"))
        for key in ("PYTHONPATH", "NEAT_MODEL_DIR", "DOCKER_HOST", "AWS_PROFILE"):
            self.assertNotIn(key, env)
