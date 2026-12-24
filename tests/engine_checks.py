"""R69. Focused Linux local-engine controls with the pinned driver installed."""
import os
import unittest
from unittest.mock import patch

from neat import local


class Engine(unittest.TestCase):
    def test_default_and_explicit_engine(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(local.engine(), "podman")
            os.environ["NEAT_LOCAL_ENGINE"] = "docker"
            self.assertEqual(local.engine(), "docker")
            for value in ("", "docker --host example", "other"):
                os.environ["NEAT_LOCAL_ENGINE"] = value
                with self.assertRaises(ValueError):
                    local.engine()
