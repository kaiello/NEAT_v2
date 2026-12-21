"""R06/R07. Optional E5 ranking consumes only the supplied candidates."""
from hashlib import sha256
from io import BytesIO
import math
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import rank as e5


class CacheChecks(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "models"
        self.payloads = {"model.onnx": b"synthetic weights", "tokenizer.json": b"synthetic tokenizer"}
        pins = {name: (e5.FILES[name][0], len(raw), sha256(raw).hexdigest())
                for name, raw in self.payloads.items()}
        changed = patch.dict(e5.FILES, pins)
        changed.start()
        self.addCleanup(changed.stop)

    def test_prepare_uses_pinned_urls_once_and_never_replaces_bad_cache(self):
        def reply(url, *, timeout):
            return BytesIO(self.payloads[url.rsplit("/", 1)[1]])

        with patch.object(e5, "urlopen", side_effect=reply) as fetch:
            e5.prepare(self.folder)
            e5.prepare(self.folder)
            base = "https://huggingface.co/intfloat/e5-small-v2/resolve/ffb93f3bd4047442299a41ebb6fa998a38507c52/"
            self.assertCountEqual([call.args[0] for call in fetch.call_args_list],
                                  [base + "tokenizer.json", base + "onnx/model.onnx"])
            path = self.folder / "model.onnx"
            path.write_bytes(b"x" * len(self.payloads["model.onnx"]))
            with self.assertRaises(ValueError):
                e5.prepare(self.folder)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(path.read_bytes(), b"x" * len(self.payloads["model.onnx"]))

    def test_unverified_response_is_never_installed(self):
        for raw in (b"", b"x" * 100):
            with patch.object(e5, "urlopen", return_value=BytesIO(raw)):
                with self.assertRaises(ValueError):
                    e5.prepare(self.folder)
            self.assertEqual(list(self.folder.iterdir()), [])

    def test_failed_publication_removes_staging_file(self):
        def reply(url, *, timeout):
            return BytesIO(self.payloads[url.rsplit("/", 1)[1]])

        with patch.object(e5, "urlopen", side_effect=reply), patch.object(os, "link", side_effect=OSError):
            with self.assertRaises(OSError):
                e5.prepare(self.folder)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_rank_only_loads_a_complete_verified_pair_and_never_downloads(self):
        self.folder.mkdir()
        with patch.object(e5, "urlopen") as fetch, patch.object(e5, "_score") as score:
            self.assertEqual(e5.rank("Topic", [], self.folder), [])
            with self.assertRaises(ValueError):
                e5.rank("Topic", ["Caption"], self.folder)
            for filename in self.payloads:
                for name, data in self.payloads.items():
                    (self.folder / name).write_bytes(b"x" * len(data) if filename == name else data)
                with self.subTest(file=filename), self.assertRaises(ValueError):
                    e5.rank("Topic", ["Caption"], self.folder)
            score.assert_not_called()
            fetch.assert_not_called()

    def test_prefixes_preserve_passage_order_and_duplicates(self):
        self.folder.mkdir()
        for name, data in self.payloads.items():
            (self.folder / name).write_bytes(data)
        with patch.object(e5, "_score", return_value=[0.1, 0.8, 0.1]) as score:
            self.assertEqual(e5.rank("Signal", ["Blue", "Red", "Blue"], self.folder), [0.1, 0.8, 0.1])
            self.assertEqual(score.call_args.args[0],
                             ["query: Signal", "passage: Blue", "passage: Red", "passage: Blue"])


@unittest.skipUnless(os.environ.get("NEAT_RANK_TEST") == "1", "requires pinned local E5 assets")
class LocalE5(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt", "Windows native DLL compatibility")
    def test_windows_scoring_after_docling_import(self):
        # This import order appears when a local ingest and ranking share a process.
        import docling_parse.pdf_parser  # noqa: F401

        with patch.object(e5, "urlopen", side_effect=AssertionError("offline only")):
            scores = e5.rank("Green signal", ["Green signal", "Shipping boxes."], e5.model_dir())
        self.assertGreater(scores[0], scores[1])

    def test_local_cpu_paraphrase_with_no_shared_words(self):
        query = "How can I power my bicycle lamp?"
        quotes = ["Plum jam is stored in glass jars.", "Recharge the bike light battery."]
        # Exercise padding and a partial second batch with the same answer.
        quotes.extend([quotes[0]] * 6 + [quotes[1]])
        with patch.object(e5, "urlopen", side_effect=AssertionError("offline only")):
            scores = e5.rank(query, quotes, e5.model_dir())
        self.assertEqual(len(scores), len(quotes))
        self.assertTrue(all(math.isfinite(s) and -1 <= s <= 1 for s in scores))
        self.assertGreater(scores[1], scores[0])
        self.assertAlmostEqual(scores[1], scores[-1], places=5)


class LocalDirectory(unittest.TestCase):
    def test_explicit_cache_and_default(self):
        for setting in ("", "shared"):
            with self.subTest(shared=bool(setting)), patch.dict(os.environ, NEAT_MODEL_DIR=setting), \
                    patch.object(e5, "_read", return_value=b"test") as read, patch.object(e5, "_runner"), \
                    patch.dict(e5.sys.modules, onnxruntime=None):
                e5.scorer()
                root = Path(setting or "out/models")
                self.assertEqual([op.args[0] for op in read.call_args_list],
                                 [root / "tokenizer.json", root / "model.onnx"])
                read.reset_mock()
                e5.scorer(Path("override"))
                self.assertEqual(read.call_args.args[0], Path("override/model.onnx"))
