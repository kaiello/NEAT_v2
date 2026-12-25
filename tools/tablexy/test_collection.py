"""R42/R52. Keep non-table questions and explicit navigation on their original route."""
from unittest import TestCase
from unittest.mock import Mock

from tools.etl.edition_reader import Reader
from . import collection


class Dispatch(TestCase):
    def test_preserve_ordinary_route(self):
        client = Reader(Mock(engines={}), Mock())
        delegate = Mock(spec=client)
        delegate.live = client.live
        api = collection.enable(delegate, reviews={})
        for q in ("Show The Elm entry", "Show table T9", "What is F12 in the guide?",
                  "Which definition mentions the entry value?", "Show figure F12"):
            self.assertIs(api.ask(q), delegate.ask.return_value)
            delegate.ask.assert_called_once_with(q)
            delegate.ask.reset_mock()
        for q in ("Show table T8 row West/Lime", "XY T8 | X Dry (kg)/Low", "Calculate the sum in table T8",
                  "Find the entry in table T8", "What is the value in table T8 for row West/Lime?"):
            self.assertEqual(api.ask(q), dict(status="abstained"))
        delegate.ask.assert_not_called()


class Terminal(TestCase):
    def test_selected_proof_and_caption_use_whole_printed_words(self):
        caption = dict(role="caption", quote="Table T8: Seed inventory.")
        tail = dict(role="continuation", quote="Table T8 (continued): More seed.")
        asset = dict(kind="table", parts=[caption, tail])
        axis = dict(headers=[dict(text="Seed")])
        proof = dict(cell=dict(text="19"), row=axis, column=axis, footnote=None, span_scope=None)
        self.assertTrue(collection._terminal(asset, proof))
        for where in ("cell", "footnote", "span_scope", "row", "column"):
            for text in ("(See J4)", "1* [sEe J4]", "［Ｓｅｅ J4］"):
                node = dict(text=text)
                if where in ("row", "column"):
                    node = dict(headers=[node])
                with self.subTest(where=where, text=text):
                    self.assertFalse(collection._terminal(asset, dict(proof, **{where: node})))
        for n in (0, 1):
            parts = list(asset["parts"])
            parts[n] = dict(parts[n], quote=parts[n]["quote"] + " (See J4.)")
            self.assertFalse(collection._terminal(dict(asset, parts=parts), proof))
