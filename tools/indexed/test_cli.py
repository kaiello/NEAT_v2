"""R71. Local command uses the two ordinary handlers, never a ranking report."""
from contextlib import redirect_stdout
from io import StringIO
import json
import unittest
from unittest.mock import Mock, patch

from neat.handlers import Runtime


class Command(unittest.TestCase):
    def test_search_and_open(self):
        from . import __main__ as cli

        reader = Mock()
        head = dict(scope="books", edition="r1", generation=1)
        reader.current.return_value = head
        link = "/pilot/v1/source/example?page=1#page=1"
        reader.lookup.return_value = dict(status="verified", evidence=[dict(link=link)])
        reader.reopen.return_value = (b"original", head)
        rt = Runtime(None, "books", None, "local", "local", indexed=reader)
        output = StringIO()
        with redirect_stdout(output), patch.object(cli, "session") as run:
            run.return_value.__enter__.return_value = rt
            self.assertEqual(cli.main(["--question", "A1", "--reopen"]), 0)
        self.assertEqual(json.loads(output.getvalue())["reopened"][0]["bytes"], 8)
        reader.lookup.assert_called_once_with("reader", dict(question="A1"))
        reader.reopen.assert_called_once_with("reader", "example", {"page": "1"})
