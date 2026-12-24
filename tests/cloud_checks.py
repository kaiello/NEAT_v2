"""R69. Offline controls for the verifier, separate from reader discovery."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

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
            (root / "models").mkdir()
            (root / "wheels").mkdir()
            marker = root / "identity"
            model = root / "models/test"
            model.write_bytes(b"ok")
            pins = {"test": ("test", 2, sha256(b"ok").hexdigest())}
            with patch.dict(verify.rank.FILES, pins, clear=True):
                for value in (None, "old", "current"):
                    if value:
                        marker.write_text(value)
                    if value == "current":
                        verify.check_cache(root, "current", set())
                    else:
                        with self.assertRaises(ValueError):
                            verify.check_cache(root, "current", set())
                model.write_bytes(b"no")
                with self.assertRaises(ValueError):
                    verify.check_cache(root, "current", set())

    def test_reader_must_exercise_real_scorer_and_authorization(self):
        counts = dict(searches=3, reopened=6, regions=6, scorer_calls=0)
        row = dict(lanes=dict(lexical=counts, e5=dict(counts, scorer_calls=3)),
                   denied=5, rollback=True, revoked=True, command="reader")
        self.assertEqual(verify.aggregate("reader", row)["denied"], 5)
        for change in (dict(revoked=False), dict(denied=0), dict(lanes={"lexical": counts}),
                       dict(lanes=dict(lexical=counts, e5=counts)), dict(extra="unsafe")):
            with self.assertRaises((ValueError, KeyError)):
                verify.aggregate("reader", {**row, **change})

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
        with patch.dict("os.environ", {"PYTHONPATH": "wrong", "NEAT_MODEL_DIR": "wrong",
                                       "DOCKER_HOST": "remote", "AWS_PROFILE": "ambient"}):
            env = verify.environment(Path("scratch"))
        for key in ("PYTHONPATH", "NEAT_MODEL_DIR", "DOCKER_HOST", "AWS_PROFILE"):
            self.assertNotIn(key, env)
