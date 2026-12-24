"""R12/R22. Pinned passage vector handoff, including malformed output."""
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import core, rank
from . import embeddings


class PassageVectors(unittest.TestCase):
    def test_missing_or_wrong_local_assets_never_trigger_download(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ, NEAT_MODEL_DIR=folder), \
                patch.object(rank, "urlopen", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                embeddings.encode(["Synthetic caption."])
            Path(folder, "tokenizer.json").write_bytes(b"{}")
            with self.assertRaises(ValueError):
                embeddings.encode(["Synthetic caption."])

    def test_validate_checks_alignment_pins_shape_norm_and_finiteness(self):
        texts = ["One", "Two"]
        unit = [1.0] + [0.0] * 383
        rows = [dict(line=i, sha256=sha256(t.encode()).hexdigest(), vector=unit)
                for i, t in enumerate(texts, 1)]
        good = dict(profile=embeddings.profile(), rows=rows)
        embeddings.validate(texts, good)
        for bad in (dict(profile={}), dict(rows=rows[:1]), dict(rows=rows[::-1]), dict(extra=True)):
            with self.assertRaises(ValueError):
                embeddings.validate(texts, good | bad)
        for value in (unit[1:], [0.0] * 384, [True] + unit[1:], [float("nan")] + unit[1:]):
            with self.assertRaises(ValueError):
                embeddings.validate(texts, good | dict(rows=[rows[0] | dict(vector=value), rows[1]]))
        with self.assertRaises(ValueError):
            embeddings.validate(["Edited", "Two"], good)
        for lines in ([], [""], ["a"] * 129):
            with self.assertRaises(ValueError):
                embeddings.encode(lines)

    @unittest.skipUnless(os.environ.get("NEAT_RANK_TEST") == "1", "local pinned E5 required")
    def test_real_e5_replay(self):
        lines = ["Synthetic plate.", "Second caption."] * 5
        result = embeddings.encode(lines)
        embeddings.validate(lines, core.decode(core.canonical(result)))
        self.assertEqual(result["profile"]["revision"], rank.REVISION)
        self.assertEqual(core.canonical(result), core.canonical(embeddings.encode(lines)))
        self.assertNotEqual(result["rows"][0]["vector"], result["rows"][1]["vector"])
