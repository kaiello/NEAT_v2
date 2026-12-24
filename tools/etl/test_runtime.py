"""R70. Ordinary CLI and worker ordering controls without native dependencies."""
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from . import __main__ as cli, check, embeddings, pipeline
from .hybrid import __main__ as hybrid


class RuntimeOrder(unittest.TestCase):
    def test_hybrid_initializes_verified_e5_before_graph(self):
        with (patch("sys.argv", ["hybrid", "--qualified"]),
              patch.object(embeddings, "_load", side_effect=ValueError("missing model")) as load,
              patch.object(hybrid.connection, "local_graph", side_effect=ValueError) as graph,
              redirect_stdout(StringIO())):
            self.assertEqual(hybrid.main(), 1)
            load.assert_called_once_with(embeddings.rank.model_dir())
            graph.assert_not_called()

    def test_smoke_prepares_only_the_enabled_session_before_ingest(self):
        for enabled in (False, True):
            with (patch.object(embeddings, "_load") as load,
                  patch.object(cli, "_ingest", side_effect=ValueError("stop before fixture")),
                  self.assertRaises(ValueError)):
                cli.smoke(enabled, True)
            self.assertEqual(load.call_count, int(enabled))

    def test_plan_runtime_order_and_disabled_mode(self):
        for enabled in (False, True):
            order = []

            def fixture(_):
                order.append("fixture")
                raise ValueError("stop before PDF")

            store = Mock(spec=pipeline.Objects)
            info = dict(edition="r1", expected=0, e5=embeddings.profile() if enabled else None)
            with (patch.object(embeddings, "runtime", side_effect=lambda: order.append("onnx")),
                  patch.object(pipeline, "_fixture", side_effect=fixture),
                  patch.object(pipeline, "_open", return_value=info)):
                store.snapshot.return_value = (None, None)
                with self.assertRaisesRegex(ValueError, "stop before PDF"):
                    pipeline.plan(store, "first", "r1", 0, enabled)
                store.snapshot.assert_called_once_with("PLAN#first", "SEAL#first")
                self.assertEqual(order, ["onnx", "fixture"] if enabled else ["fixture"])
                store.read.return_value = dict(ref={})
                for replay in (False, True):
                    order.clear()
                    with self.assertRaisesRegex(ValueError, "stop before PDF"):
                        pipeline.planned(store, "first", replay=replay)
                    self.assertEqual(order, ["onnx", "fixture"] if enabled and replay else ["fixture"])

    def test_worker_imports_runtime_before_inventory_only_on_e5_plan(self):
        # Stop at the import boundary. No PDF, model, or graph is needed.
        import builtins
        original = builtins.__import__
        for enabled in (False, True):
            order = []
            info = dict(run="first", manifest={}, pages=[dict(document="book", page=1)],
                        e5=embeddings.profile() if enabled else None)
            page = dict(plan={}, document="book", page=1, stage="page", parent=None)

            def observe(name, *args, **kwargs):
                if name == "tools.assets8a.inventory":
                    order.append("inventory")
                    raise ImportError("stop")
                return original(name, *args, **kwargs)

            with TemporaryDirectory() as folder:
                store = pipeline.Objects(folder)
                with (patch.object(pipeline, "_open", return_value=info),
                      patch.object(pipeline.core, "_manifest", return_value={}),
                      patch.object(embeddings, "runtime", side_effect=lambda: order.append("onnx")),
                      patch("builtins.__import__", side_effect=observe),
                      self.assertRaisesRegex(ValueError, "quarantined")):
                    pipeline.worker(page, None, store=store)
                self.assertEqual(order, ["onnx", "inventory"] if enabled else ["inventory"])
                self.assertEqual(store.read(pipeline._slot(page)), dict(generation=1, ref=None))

    def test_cli_import_is_lazy(self):
        code = """import sys
import tools.etl.hybrid.__main__
unexpected = set(sys.modules) & {'onnxruntime', 'pyarrow', 'pandas', 'neo4j', 'docling_parse'}
if unexpected:
    raise RuntimeError(sorted(unexpected))
"""
        flags = (["-O"] if not __debug__ else []) + (["-S"] if sys.flags.no_site else [])
        subprocess.run([sys.executable, "-B", *flags, "-c", code],
                       cwd=Path(__file__).resolve().parents[2], check=True, timeout=30)

    def test_collection_only_primes_an_opted_in_native_suite(self):
        for platform, opt_in, calls in (("win32", "1", 1), ("win32", "0", 0), ("linux", "1", 0)):
            with (patch.object(sys, "platform", platform), patch.dict(os.environ, NEAT_RANK_TEST=opt_in),
                  patch.object(embeddings, "runtime") as runtime):
                check.prepare_collection()
                self.assertEqual(runtime.call_count, calls)

    def test_offline_child_settings(self):
        settings = dict(SYSTEMROOT="System", WINDIR="Windows", PATH="tools", COMSPEC="shell",
                        PATHEXT=".EXE", TMP="ambient", USERPROFILE="ambient",
                        AWS_PROFILE="ambient", PYTHONPATH="ambient", NEAT_RANK_TEST="1")
        with patch.dict(os.environ, settings, clear=True):
            child = check.environment(Path("private"))
        for key in ("SYSTEMROOT", "WINDIR", "PATH", "COMSPEC", "PATHEXT"):
            self.assertEqual(child[key], settings[key])
        for key in ("TMP", "TEMP", "USERPROFILE", "HOME"):
            self.assertEqual(child[key], "private")
        self.assertTrue({"AWS_PROFILE", "PYTHONPATH", "NEAT_RANK_TEST"}.isdisjoint(child))
