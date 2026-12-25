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
