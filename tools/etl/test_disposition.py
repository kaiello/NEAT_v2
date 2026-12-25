"""R01/R04/R10/R70. Synthetic receipt metadata only. No source or reader."""
from dataclasses import replace
from hashlib import sha256
import unittest

from neat.core import canonical, identify
from .disposition import Pins, route


def digest(raw):
    return sha256(raw).hexdigest()


SOURCE = dict(key="sources/demo/notice", version="v1", sha256="1"*64)
IDENTITY = identify("source/v1", "demo", "notice", "first", SOURCE)
HELD = dict(schema="preflight/v1", scope="demo", document="notice", edition="first",
            source=SOURCE, run="2"*64, issuer="intake", outcome="held", reason="inconclusive")
ACCEPTED = dict(HELD, outcome="accepted", reason=None)
REVIEW = dict(schema="format-review/v1", preflight=digest(canonical(HELD)), reviewer="peer",
              decision="recommend_recheck", evidence="3"*64, replacement=None)
COPY = dict(SOURCE, version="v2", sha256="4"*64)


def pins(observation, review=None):
    return Pins(IDENTITY, HELD["run"], digest(canonical(observation)),
                None if review is None else digest(canonical(review)))


class Disposition(unittest.TestCase):
    def test_only_current_acceptance_points_to_canonical_etl(self):
        current = pins(ACCEPTED)
        self.assertEqual(route(current, canonical(ACCEPTED)), "canonical_etl")
        self.assertEqual(route(current, canonical(HELD)), "quarantine")
        self.assertEqual(route(pins(HELD), canonical(ACCEPTED)), "quarantine")
        self.assertEqual(route(current, canonical(ACCEPTED), canonical(REVIEW)), "quarantine")

    def test_held_retries_keep_one_review_identity(self):
        for reason in ("unsupported_format", "inconclusive"):
            row = dict(HELD, reason=reason)
            current = pins(row)
            for _ in range(2):
                self.assertEqual(route(current, canonical(row)), "independent_review")
                self.assertEqual(current.preflight, digest(canonical(row)))

    def test_changed_inventory_or_attempt_even_with_matching_receipt_bytes(self):
        for change in (dict(edition="second"), dict(scope="other"), dict(document="other"),
                       dict(run="5"*64), dict(source=dict(SOURCE, key="sources/demo/other")),
                       dict(source=dict(SOURCE, version="v2")), dict(source=dict(SOURCE, sha256="6"*64))):
            row = dict(ACCEPTED, **change)
            self.assertEqual(route(pins(row), canonical(row)), "quarantine")

    def test_no_manual_override_or_other_reader(self):
        for change in (dict(accepted=True), dict(outcome=True), dict(outcome="accepted"),
                       dict(outcome="alternate"), dict(schema="other/v1"), dict(reason="unknown"),
                       dict(reason=None), dict(issuer="")):
            row = dict(HELD, **change)
            self.assertEqual(route(pins(row), canonical(row)), "quarantine")

    def test_missing_or_noncanonical_metadata_fails_closed(self):
        good = canonical(ACCEPTED)
        for raw in (b"", b"{}", good + b" ", good + b" "*4096, good[:-1],
                    b'{"edition":"first",' + good[1:]):
            current = replace(pins(ACCEPTED), preflight=digest(raw))
            self.assertEqual(route(current, raw), "quarantine")
        self.assertEqual(route(None, good), "quarantine")
        self.assertEqual(route(pins(ACCEPTED), None), "quarantine")

    def test_review_never_promotes_a_hold(self):
        for action, expected in (("recommend_recheck", "held_for_recheck"), ("quarantine", "quarantine")):
            review = dict(REVIEW, decision=action)
            current = pins(HELD, review)
            for _ in range(2):
                self.assertEqual(route(current, canonical(HELD), canonical(review)), expected)
        self.assertEqual(route(pins(HELD), canonical(HELD)), "independent_review")

    def test_stale_missing_or_misdirected_decision(self):
        held, review = canonical(HELD), canonical(REVIEW)
        current = pins(HELD, REVIEW)
        self.assertEqual(route(pins(HELD), held, review), "quarantine")
        self.assertEqual(route(current, held), "quarantine")
        self.assertEqual(route(current, held, canonical(dict(REVIEW, evidence="7"*64))), "quarantine")
        for change in (dict(preflight="8"*64), dict(reviewer="intake"), dict(evidence=None),
                       dict(decision="accepted"), dict(force=True), dict(replacement=COPY)):
            row = dict(REVIEW, **change)
            self.assertEqual(route(pins(HELD, row), held, canonical(row)), "quarantine")

    def test_replacement_requires_separate_intake(self):
        for proposed, expected in ((COPY, "held_replacement"), (None, "quarantine"),
                                   (SOURCE, "quarantine"), (dict(COPY, version="v1"), "quarantine"),
                                   (dict(COPY, sha256=SOURCE["sha256"]), "quarantine"),
                                   (dict(COPY, key="sources/other/notice"), "quarantine"),
                                   (dict(COPY, edition="second"), "quarantine")):
            review = dict(REVIEW, decision="propose_replacement", replacement=proposed)
            self.assertEqual(route(pins(HELD, review), canonical(HELD), canonical(review)), expected)
        changed = dict(ACCEPTED, source=COPY)
        self.assertEqual(route(pins(changed), canonical(changed)), "quarantine")
