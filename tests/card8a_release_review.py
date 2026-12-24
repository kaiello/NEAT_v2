"""R63. Withhold the entire pair after late withdrawal or a stale A/B/A writer."""
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from neat import handlers
from neat.connection import local_graph
from neat.store import LocalStore
from tools.assets8a import guard


class Delivery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rt = handlers.Runtime(LocalStore(cls.enterClassContext(TemporaryDirectory())), "atelier",
                                  cls.enterClassContext(local_graph()), "local", "local",
                                  selector="evidence_first")
        cls.one, cls.two = guard.prepare(cls.rt, "r1"), guard.prepare(cls.rt, "r2")

    def setUp(self):
        head = self.rt.store.read("HEAD#atelier")
        self.g = guard.publish(self.rt, self.one, head["generation"] if head else 0, source=True)

    def test_second_part_revocation_discards_the_pair(self):
        for method in ("open_source", "preview"):
            actual = getattr(guard, method)
            calls = 0

            def withdraw(*args, **kwargs):
                nonlocal calls
                out = actual(*args, **kwargs)
                calls += 1
                if calls == 2:
                    guard.publish(self.rt, self.one, self.g, source=False)
                return out

            with self.subTest(method=method), patch.object(guard, method, side_effect=withdraw):
                self.assertIsNone(guard.render(self.rt, self.one, self.g))
                self.assertEqual(calls, 2)
            self.g = guard.publish(self.rt, self.one, self.g+1, source=True)

    def test_stale_writer_after_rollback_does_not_change_current_pointer(self):
        newer = guard.publish(self.rt, self.two, self.g)
        current = guard.publish(self.rt, self.one, newer)
        head = self.rt.store.read("HEAD#atelier")
        with self.assertRaises(ValueError):
            guard.publish(self.rt, self.one, self.g, source=False)
        self.assertEqual(head, self.rt.store.read("HEAD#atelier"))
        self.assertIsNone(guard.render(self.rt, self.one, self.g))
        self.assertEqual([image.page for image in guard.render(self.rt, self.one, current)], [1, 2])
