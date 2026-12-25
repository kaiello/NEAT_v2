"""R70/R71. The two operator examples only exercise fixed public fixtures."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from unittest import TestCase
from unittest.mock import Mock, patch

from tools.etl.test_skills import commands
from . import rehearsal


class OperatorControls(TestCase):
    def invoke(self, *args):
        out, err = StringIO(), StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            status = rehearsal.main(list(args))
        self.assertEqual(err.getvalue(), "")
        return status, json.loads(out.getvalue())

    def test_examples(self):
        for skill in ("validate-corpus", "blind-eval"):
            self.assertEqual(commands(skill), [["python", "-B", "-m", "tools.indexed.rehearsal", skill]])

    def test_fixed_inputs(self):
        with patch.object(rehearsal.cli, "launcher") as start:
            for args in ([], ["private"], ["validate-corpus", "private"], ["blind-eval", "--pack"]):
                self.assertEqual(self.invoke(*args), (2, {"synthetic": True, "status": "invalid"}))
            start.assert_not_called()

    def test_closed_failure(self):
        with patch.object(rehearsal.cli, "launcher", side_effect=ValueError("private")):
            for skill in ("validate-corpus", "blind-eval"):
                self.assertEqual(self.invoke(skill), (1, {"synthetic": True, "status": "failed"}))

    def test_frozen_grants_and_release(self):
        from neat import core
        from .cases import BOOK, BUNDLE
        rt = Mock()
        for pin, readers in ((BOOK, ["reader", "limited"]), (BUNDLE, ["limited", "reader"])):
            head = dict(scope=pin.scope, edition=pin.edition, build=pin.build, generation=pin.generation,
                        access=dict(read=readers, source=["reader"]))
            head["ticket"] = core.identify("ticket", head)
            rt.indexed.current.return_value = head
            self.assertEqual(rehearsal._head(rt, pin), head)
            for change in (dict(build="other"), dict(generation=True), dict(ticket="other"),
                           dict(access=dict(read=readers, source=readers))):
                with self.assertRaises(ValueError), patch.dict(head, change):
                    rehearsal._head(rt, pin)

    def test_post_read_generation_type(self):
        from neat import core
        from .cases import BOOK
        rt = Mock()
        head = dict(scope=BOOK.scope, edition=BOOK.edition, build=BOOK.build, generation=BOOK.generation,
                    access=dict(read=["reader", "limited"], source=["reader"]))
        head["ticket"] = core.identify("ticket", head)
        rt.indexed.current.side_effect = [head, dict(head, generation=True)]
        with (patch.object(rehearsal.cli, "launcher"),
              patch.object(rehearsal.cli, "qualified", return_value=(rt, b"")),
              patch.object(rehearsal.check, "measure", return_value=({}, set())),
              patch.object(rehearsal, "aggregate"), self.assertRaises(ValueError)):
            rehearsal.evaluate()

    def test_aggregate(self):
        counts = dict(total=17, matched=17, disposition=17, routes=17, ordered=17, seeds=17,
                      typed=17, support=7, correct_support=7, ambiguous=1, correct_ambiguous=1,
                      abstain=9, correct_abstain=9, related=0, missing=0, surplus=0,
                      missing_links=0, context=0, reopened=10)
        self.assertEqual(rehearsal.aggregate(dict(counts, misses=[], detail="private")), counts)
        for key in counts:
            with self.subTest(key=key), self.assertRaises(ValueError):
                rehearsal.aggregate(dict(counts, misses=[], **{key: counts[key] + 1}))
        for change in (dict(misses=[1]), dict(ambiguous=True), dict(matched="17")):
            with self.assertRaises(ValueError):
                rehearsal.aggregate(dict(dict(counts, misses=[]), **change))

    def test_equal_count_substitution(self):
        from .cases import BUNDLE
        owners = {owner.evidence: dict(key=line.asset, kind=line.kind, role=owner.part_role,
                  header=owner.header, origin=owner.origin, occurrence=BUNDLE.occurrences.get(line),
                  document=line.document, page=line.page, label=line.label, line=line.line,
                  quote=line.quote, method=line.method, region=None)
                  for line, owner in BUNDLE.owners.items()}
        self.assertEqual(rehearsal.check_owners(owners), 7)
        for field in ("page", "occurrence", "role", "header", "region", "key", "document"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                with patch.dict(next(iter(owners.values())), {field: "wrong"}):
                    rehearsal.check_owners(owners)
