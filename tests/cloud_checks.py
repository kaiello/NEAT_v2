"""R69. Offline controls for the verifier, separate from reader discovery."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import verify
from tools.cloud_suite import passed
from tools.cloud_evidence import aggregate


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
            from neat import rank
            with patch.dict(rank.FILES, pins, clear=True):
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
        self.assertEqual(aggregate("reader", row)["denied"], 5)
        for change in (dict(revoked=False), dict(denied=0), dict(lanes={"lexical": counts}),
                       dict(lanes=dict(lexical=counts, e5=counts)), dict(extra="unsafe")):
            with self.assertRaises((ValueError, KeyError)):
                aggregate("reader", {**row, **change})

    def test_lock_includes_existing_wheel_and_runtime_pins(self):
        packages = verify.lock()
        for name in ("requirements.txt", "requirements-rank.txt", "requirements-reader.txt"):
            for line in (verify.ROOT / name).read_text().splitlines():
                if line and not line.startswith("#"):
                    key, version = line.split()[0].split("==")
                    self.assertEqual(packages[verify.normalized(key)][0], version)
                    if " --hash=" in line:
                        self.assertEqual(packages[verify.normalized(key)][1], line.split("sha256:")[1])

    def test_zero_exit_is_not_sufficient(self):
        windows = "test_rank.LocalE5.test_windows_scoring_after_docling_import"
        good = dict(total=294, passed=293, valid=True, skipped=[windows], failures=[], errors=[], unexpected=[],
                    ids_sha256="0f2743908fe419b6ad3a9d676bd0aa9857261ed6c5bcc0f81737a47292d6c0c9",
                    prior_sha256="f88def668eb5006dedceb405b13c73fd96d8314649fb34aa89b042d5992135bc")
        self.assertTrue(passed(good, 294, [windows], "discovery"))
        for change in (dict(total=293), dict(skipped=[]), dict(skipped=["other"]),
                       dict(errors=["error"]), dict(failures=["failed"]), dict(unexpected=["x"])):
            self.assertFalse(passed({**good, **change}, 294, [windows], "discovery"))

    def test_runtime_environment_does_not_inherit_ambient_config(self):
        with patch.dict("os.environ", {"PYTHONPATH": "wrong", "NEAT_MODEL_DIR": "wrong",
                                       "DOCKER_HOST": "remote", "AWS_PROFILE": "ambient"}):
            env = verify.environment(Path("scratch"))
        for key in ("PYTHONPATH", "NEAT_MODEL_DIR", "DOCKER_HOST", "AWS_PROFILE"):
            self.assertNotIn(key, env)

    def test_missing_or_repeated_lock_include(self):
        with TemporaryDirectory() as temp, patch.object(verify, "ROOT", Path(temp)):
            (Path(temp) / verify.READER).write_text("")
            for prefix in ("", "-r requirements-reader.txt\n" * 2):
                (Path(temp) / verify.LOCK).write_text(prefix)
                with self.assertRaises(ValueError):
                    verify.lock()

    def test_actual_distribution_set(self):
        expected = {"example-pkg": "1.2", "pip": "25.0.1"}
        rows = [["example_pkg", "1.2"], ["pip", "25.0.1"]]
        self.assertEqual(verify.installed(rows, expected), expected)
        for bad in (rows[:1], rows + [rows[0]], rows + [["more", "1"]],
                    [rows[0], ["pip", "1.0"]]):
            with self.assertRaises(ValueError):
                verify.installed(bad, expected)

    def test_requires_external_revision_before_setup(self):
        import sys
        with patch.object(verify.Run, "source", return_value=dict(commit="a"*40)), \
                patch.object(verify.Run, "offline", side_effect=AssertionError) as offline, \
                patch("builtins.print"):
            for args in ([], ["--prepare", "--cache", "/unused"]):
                with patch.object(sys, "argv", ["verify", *args]):
                    self.assertEqual(verify.main(), 2)
            offline.assert_not_called()

    def test_partial_history_cannot_fetch(self):
        import subprocess
        with TemporaryDirectory() as temp:
            subprocess.run(["git", "init", "-q", temp], check=True)
            subprocess.run(["git", "-C", temp, "config", "remote.origin.promisor", "true"], check=True)
            with self.assertRaisesRegex(ValueError, "partial"):
                verify.preflight(Path(temp))
        self.assertEqual(verify.environment(Path("scratch"))["GIT_NO_LAZY_FETCH"], "1")

    def test_bad_checkout_import_does_not_preempt_source_receipt(self):
        import json
        import shutil
        import subprocess
        import sys
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "neat").mkdir()
            (root / "tools").mkdir()
            (root / "neat/__init__.py").write_text("invalid syntax!")
            shutil.copy(verify.__file__, root / "tools/verify.py")
            p = subprocess.run([sys.executable, "-I", "-B", "-S", "tools/verify.py", "--offline"],
                               cwd=root, capture_output=True, timeout=15)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(json.loads(p.stdout)["phase"], "source")
            self.assertNotIn(temp.encode(), p.stdout + p.stderr)

    def test_image_inspection_required_even_when_cached(self):
        from neat import local
        image = "sha256:6e47503356fe6b0e8f3ba48afc714ed95475d0c32ac97c62b30737af2e8846bd"
        run = verify.Run({}, Path("scratch"))
        for observed in (image + " linux arm64", "wrong linux amd64", image + " linux amd64"):
            with self.subTest(image=observed), patch.object(run, "output",
                    side_effect=["29.9.2", observed, "5.26.12"]) as calls:
                if observed == image + " linux amd64":
                    record = run.graph(warm=True)
                    self.assertTrue(record["prior_presence"])
                    self.assertEqual(record["id"], image)
                    self.assertEqual(record["architecture"], "amd64")
                    self.assertIn("neat.run=" + run.owner, calls.call_args.args)
                else:
                    with self.assertRaises(ValueError):
                        run.graph(warm=True)
                for call in calls.call_args_list:
                    self.assertEqual(call.args[:3], local.DOCKER)
                    self.assertNotIn("pull", call.args)

    def test_parent_cleans_owned_graph_on_timeout(self):
        import sys
        import subprocess
        from neat import local
        sha = "a" * 40
        owners = []

        def timed_out(run):
            owners.append(run.env["NEAT_RUN_ID"])
            raise subprocess.TimeoutExpired("runtime", 1)

        with patch.object(sys, "argv", ["verify", "--expect", sha]), \
                patch.object(verify.Run, "source", return_value=dict(commit=sha)), \
                patch.object(verify.Run, "offline"), patch.object(verify.Run, "bootstrap"), \
                patch.object(verify.Run, "runtime", timed_out), patch("builtins.print"), \
                patch.object(local, "cleanup") as cleanup:
            self.assertEqual(verify.main(), 2)
            self.assertEqual(len(owners), 1)
            cleanup.assert_called_once_with("docker", owners[0])
