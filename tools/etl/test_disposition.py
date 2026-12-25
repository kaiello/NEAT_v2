"""R01–R04/R07–R08/R10/R17/R70. Synthetic receipt metadata only. No source or reader."""
from dataclasses import replace
from hashlib import sha256
import unittest

from neat.core import canonical, identify
from .disposition import Pins, ReviewPin, plan


def digest(raw):
    return sha256(raw).hexdigest()


SOURCE = dict(key="sources/demo/notice", version="v1", sha256="1"*64)
IDENTITY = identify("source/v1", "demo", "notice", "first", SOURCE, 128)
HELD = dict(schema="preflight/v1", scope="demo", document="notice", edition="first",
            source=SOURCE, size=128, run="2"*64, issuer="intake", outcome="held", reason="inconclusive")
ACCEPTED = dict(HELD, outcome="accepted", reason=None)
REVIEW = dict(schema="format-review/v1", preflight=digest(canonical(HELD)), reviewer="peer",
              decision="recommend_recheck", evidence="3"*64, replacement=None)
COPY = dict(source=dict(SOURCE, version="v2", sha256="4"*64), size=160)


def pins(observation, review=None):
    return Pins(IDENTITY, HELD["run"], digest(canonical(observation)),
                None if review is None else ReviewPin("peer", digest(canonical(review)), "3"*64))


def route(current, raw, review=None):
    # Rehearse classification with an empty slot or a previously recorded hold.
    prior = (replace(current, review=None),) if current and current.review else ()
    return plan(current, raw, review, history=prior, expected=len(prior))[0]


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
                       dict(run="5"*64), dict(size=129), dict(source=dict(SOURCE, key="sources/demo/other")),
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
                       dict(evidence="9"*64), dict(reviewer="other"),
                       dict(decision="accepted"), dict(force=True), dict(replacement=COPY)):
            row = dict(REVIEW, **change)
            self.assertEqual(route(pins(HELD, row), held, canonical(row)), "quarantine")

    def test_replacement_requires_separate_intake(self):
        for proposed, expected in ((COPY, "held_replacement"), (None, "quarantine"),
                                   (dict(COPY, source=SOURCE), "quarantine"),
                                   (dict(COPY, size=True), "quarantine"),
                                   (dict(COPY, source=dict(COPY["source"], version="v1")), "quarantine"),
                                   (dict(COPY, source=dict(SOURCE, version="v2")), "quarantine"),
                                   (dict(COPY, source=dict(SOURCE, key="sources/other/notice")), "quarantine"),
                                   (dict(COPY, edition="second"), "quarantine")):
            review = dict(REVIEW, decision="propose_replacement", replacement=proposed)
            self.assertEqual(route(pins(HELD, review), canonical(HELD), canonical(review)), expected)
        changed = dict(ACCEPTED, **COPY)
        self.assertEqual(route(pins(changed), canonical(changed)), "quarantine")

    def test_missing_authority_or_self_review_cannot_supply_clearance(self):
        signed = pins(HELD, REVIEW)
        for reviewer in ("intake", "", "other"):
            decision = dict(REVIEW, reviewer=reviewer)
            self.assertEqual(route(signed, canonical(HELD), canonical(decision)), "quarantine")
        own = dict(REVIEW, reviewer="intake")
        authority = replace(pins(HELD, own), review=ReviewPin("intake", digest(canonical(own)), "3"*64))
        self.assertEqual(route(authority, canonical(HELD), canonical(own)), "quarantine")

    def test_invalid_size_even_if_pinned(self):
        for size in (0, -1, True, 1.5, 2**63):
            row = dict(ACCEPTED, size=size)
            current = replace(pins(row), identity=identify("source/v1", "demo", "notice", "first", SOURCE, size))
            self.assertEqual(route(current, canonical(row)), "quarantine")

    def test_history_is_append_only_with_idempotent_retry(self):
        first, final = pins(HELD), pins(HELD, REVIEW)
        held, review = canonical(HELD), canonical(REVIEW)
        start = plan(first, held, history=(), expected=0)
        self.assertEqual(start, ("independent_review", (first,)))
        self.assertEqual(plan(first, held, history=start[1], expected=1), start)
        closed = plan(final, held, review, history=start[1], expected=1)
        self.assertEqual(closed, ("held_for_recheck", (first, final)))
        self.assertEqual(plan(final, held, review, history=closed[1], expected=2), closed)
        self.assertEqual(start[1], (first,))

    def test_conflict_staleness_or_missing_predecessor_never_rewrites_history(self):
        first, second = pins(HELD), pins(HELD, REVIEW)
        closed = (first, second)
        deny = ("quarantine", None)
        for history, expected in (((), 0), ((first,), 0), ((first,), True), (closed, 1),
                                  ((second, first), 2), ((first, first, second), 3)):
            result = plan(second, canonical(HELD), canonical(REVIEW), history=history, expected=expected)
            self.assertEqual(result, deny)
        self.assertEqual(plan(pins(ACCEPTED), canonical(ACCEPTED), history=(first,), expected=1), deny)
        other = dict(REVIEW, decision="quarantine")
        args = pins(HELD, other), canonical(HELD), canonical(other)
        self.assertEqual(plan(*args, history=closed, expected=2), deny)
        self.assertEqual(plan(*args, history=(first,), expected=1), ("quarantine", (first, args[0])))
        self.assertEqual(closed, (first, second))

    def test_same_bytes_at_another_version_cannot_reuse_prior_review(self):
        revised = dict(HELD, source=dict(SOURCE, version="v2"))
        identity = identify("source/v1", "demo", "notice", "first", revised["source"], 128)
        current = replace(pins(revised, REVIEW), identity=identity)
        self.assertNotEqual(current.identity, IDENTITY)
        self.assertEqual(route(current, canonical(revised), canonical(REVIEW)), "quarantine")
        self.assertEqual(route(pins(HELD), canonical(revised)), "quarantine")

    def test_metadata_cannot_supply_or_mutate_active_state(self):
        from unittest.mock import patch

        active = dict(generation=7, ticket="active", grants=["reader"], source=SOURCE)
        before = canonical(active)
        with patch("neat.core.publish", side_effect=AssertionError), patch("neat.core.ingest", side_effect=AssertionError):
            for field in ("generation", "ticket", "grants", "deliver", "activate"):
                row = dict(ACCEPTED, **{field: active.get(field, True)})
                self.assertEqual(plan(pins(row), canonical(row), history=(), expected=0), ("quarantine", None))
            current = pins(ACCEPTED)
            self.assertEqual(plan(current, canonical(ACCEPTED), history=(), expected=0),
                             ("canonical_etl", (current,)))
        self.assertEqual(canonical(active), before)
