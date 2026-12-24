"""R11. The optional archive launcher must fail before running unverified bytes."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import standalone


class Standalone(unittest.TestCase):
    def test_wrong_archive(self):
        with TemporaryDirectory() as root:
            path = Path(root, "archive")
            path.write_bytes(b"unverified")
            with patch.dict(os.environ, NEAT_NEO4J_ARCHIVE=str(path)):
                with self.assertRaises(ValueError), standalone.sandbox():
                    self.fail("started unverified instance")
