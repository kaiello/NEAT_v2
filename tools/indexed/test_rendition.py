"""R71. Offline controls for the disposable indexed fixture launcher."""
import sys
import unittest
from unittest.mock import patch

from . import rendition


class Rendition(unittest.TestCase):
    def test_calibration_is_independent_and_exact(self):
        expected = ("4.30.0", "126.0.6462.0", b"Chrom Sans OTF", 0,
                    "a02339e95d20db14cbdfc1c6baf359cd36a091d5434925c3a4040f60e1a1af9e",
                    "3841f25fae9d7d5ed27ebf4246e7a1121dafa14c0aefb0d984214a8d14a3859f")
        rendition.verify(expected)
        for i, value in enumerate(("4.30.1", "126.0.6462.1", b"Arial", 1, "0"*64, "1"*64)):
            with self.subTest(field=i), self.assertRaises(ValueError):
                rendition.verify(expected[:i] + (value,) + expected[i+1:])

    def test_never_reconfigure_an_existing_pdf_process(self):
        with patch.object(rendition, "_active", False), patch.dict(sys.modules, pypdfium2=object()):
            with self.assertRaises(RuntimeError):
                rendition.install()
            self.assertFalse(rendition._active)

    def test_failed_calibration_cannot_activate_profile(self):
        with patch.object(rendition, "_active", False), patch.object(rendition, "_probe", return_value=()):
            with patch.dict(sys.modules):
                sys.modules.pop("pypdfium2", None)
                with self.assertRaises(ValueError):
                    rendition.install()
            self.assertFalse(rendition._active)

    def test_spawned_parsers_share_explicit_parent_profile(self):
        with patch.object(rendition, "ProcessPoolExecutor") as pool:
            with patch.object(rendition, "_active", True):
                for size in (1, 2):
                    rendition.workers(size)
                    kwargs = pool.call_args.kwargs
                    self.assertEqual(kwargs["max_workers"], size)
                    self.assertEqual(kwargs["mp_context"].get_start_method(), "spawn")
                    self.assertIs(kwargs["initializer"], rendition.install)
            with patch.object(rendition, "_active", False), patch.object(rendition.pipeline, "processes") as normal:
                self.assertIs(rendition.workers(1), normal.return_value)
                normal.assert_called_once_with(1)
