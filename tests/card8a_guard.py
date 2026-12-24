"""R63. Explicit local handler and graph checks for the synthetic A1 page pair."""
from dataclasses import replace
from hashlib import sha256
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from neat import core, handlers
from neat.connection import local_graph
from neat.local_client import ask
from neat.store import LocalStore
from tools.assets8a import guard


class AuthenticatedPreview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        store = LocalStore(cls.enterClassContext(TemporaryDirectory()))
        cls.rt = handlers.Runtime(store, "atelier", cls.enterClassContext(local_graph()),
                                  "local", "local", selector="evidence_first")
        cls.one = guard.prepare(cls.rt, "r1")
        cls.two = guard.prepare(cls.rt, "r2")

    def setUp(self):
        head = self.rt.store.read("HEAD#atelier")
        generation = head["generation"] if head else 0
        if head and head["build"] != self.one.build:
            generation = guard.publish(self.rt, self.one, generation)
        self.g = guard.publish(self.rt, self.one, generation, source=True)

    def test_authorized_pair_and_ordered_original_pixels(self):
        ranker = Mock(side_effect=lambda text, windows: [0.8] * len(windows))
        got = guard.render(replace(self.rt, ranker=ranker), self.one, self.g)
        self.assertGreater(ranker.call_count, 0)
        self.assertEqual([p.page for p in got], [1, 2])
        self.assertEqual([p.mode for p in got], ["region", "region"])
        self.assertEqual(len({p.asset_id for p in got}), 2)
        pages = guard.render(self.rt, replace(self.one, approved=None), self.g)
        self.assertEqual([p.mode for p in pages], ["page", "page"])
        for part, full in zip(got, pages, strict=True):
            self.assertEqual((part.page, part.asset_id), (full.page, full.asset_id))
            self.assertEqual(part.sha256, sha256(part.png).hexdigest())
            self.assertNotEqual(part.sha256, full.sha256)
        with self.assertRaises(TypeError):
            guard.render(self.rt, self.one, self.g, box=[10, 20, 30, 40])

    def test_source_right_precedes_ranking_and_render(self):
        limited = ask(self.rt, guard.QUESTION, "limited")
        self.assertEqual(len(limited["evidence"]), 2)
        self.assertTrue(all("link" not in p for p in limited["evidence"]))
        ranker = Mock(side_effect=AssertionError)
        rt = replace(self.rt, ranker=ranker)
        with patch.object(guard, "preview", side_effect=AssertionError):
            for who in ("limited", "outsider"):
                self.assertIsNone(guard.render(rt, self.one, self.g, who))
            self.assertIsNone(guard.render(replace(rt, scope="other"), self.one, self.g))
            self.assertIsNone(guard.render(rt, self.one, self.g + 1))
        ranker.assert_not_called()

    def test_manifest_is_bound_to_reader_and_original(self):
        for key, value in (("scope", "elsewhere"), ("edition", "r2"), ("document", "copy"),
                           ("version", "other"), ("sha256", "a"*64)):
            with self.subTest(key=key):
                changed = core.canonical(core.decode(self.one.manifest) | {key: value})
                fake = replace(self.one, manifest=changed, pin=sha256(changed).hexdigest(), approved=None)
                self.assertIsNone(guard.render(self.rt, fake, self.g))
        for fake in (replace(self.one, pin="a"*64), replace(self.one, approved=self.two.approved)):
            self.assertIsNone(guard.render(self.rt, fake, self.g))

    def test_mismatched_or_surplus_evidence_blocks_all_pixels(self):
        actual = handlers.search
        for key, value in (("label", "L-0"), ("page", 1), ("quote", "different"),
                           ("id", "b"*64), ("link", "/other"), ("extra", None)):
            def corrupt(*args, **kwargs):
                response = actual(*args, **kwargs)
                body = json.loads(response["body"])
                parts = body["evidence"]
                if key == "extra":
                    parts.append(parts[0])
                else:
                    parts[1][key] = value
                return response | {"body": json.dumps(body)}
            with self.subTest(key=key), patch.object(handlers, "search", side_effect=corrupt), \
                    patch.object(guard, "preview", side_effect=AssertionError):
                self.assertIsNone(guard.render(self.rt, self.one, self.g))

    def test_promotion_and_rollback_fence_previous_requests(self):
        later = guard.publish(self.rt, self.two, self.g)
        self.assertIsNone(guard.render(self.rt, self.one, self.g))
        self.assertIsNone(guard.render(self.rt, self.one, later))
        moved = guard.render(self.rt, self.two, later)
        self.assertEqual([p.page for p in moved], [2, 3])
        again = guard.publish(self.rt, self.one, later)
        self.assertIsNone(guard.render(self.rt, self.one, self.g))
        self.assertIsNone(guard.render(self.rt, self.two, later))
        restored = guard.render(self.rt, self.one, again)
        self.assertEqual([p.page for p in restored], [1, 2])
        self.assertFalse({p.asset_id for p in moved} & {p.asset_id for p in restored})

    def test_withdrawal_during_ranking(self):
        def revoke(term, windows):
            guard.publish(self.rt, self.one, self.g, source=False)
            return [0.9] * len(windows)
        ranker = Mock(side_effect=revoke)
        with patch.object(guard, "preview", side_effect=AssertionError):
            self.assertIsNone(guard.render(replace(self.rt, ranker=ranker), self.one, self.g))
        ranker.assert_called_once()

    def test_withdrawal_after_source_fetch(self):
        source = handlers.source
        def revoke(*args, **kwargs):
            result = source(*args, **kwargs)
            self.assertEqual(result["statusCode"], 200)
            guard.publish(self.rt, self.one, self.g, source=False)
            return result
        with patch.object(handlers, "source", side_effect=revoke) as fetch, \
                patch.object(guard, "preview", side_effect=AssertionError):
            self.assertIsNone(guard.render(self.rt, self.one, self.g))
        fetch.assert_called_once()

    def test_withdrawal_after_render_discards_pixels(self):
        preview = guard.preview
        def revoke(*args, **kwargs):
            result = preview(*args, **kwargs)
            guard.publish(self.rt, self.one, self.g, source=False)
            return result
        with patch.object(guard, "preview", side_effect=revoke) as render:
            self.assertIsNone(guard.render(self.rt, self.one, self.g))
        render.assert_called_once()
