"""R70. Pin the synthetic operator examples exercised by test_cli.Commands."""
from pathlib import Path
import shlex
import unittest


def commands(skill):
    root = Path(__file__).resolve().parents[2] / ".agents" / "skills"
    text = (root / skill / "SKILL.md").read_text(encoding="utf-8")
    return [shlex.split(line) for example in text.split("```sh\n")[1:]
            for line in example.partition("```")[0].splitlines() if line.strip()]


class OperatorExamples(unittest.TestCase):
    def test_skill_handoff(self):
        cli = ["python", "-B", "-m", "tools.etl"]
        ingest = cli + "ingest --run first --edition r1 --expected 0 --workers 2".split()
        publish = cli + "publish --run first --expected 0 --approved $APPROVED_SHA256".split()
        review = cli + "review --run first".split()
        self.assertEqual(commands("ingest"), [ingest + ["--plan-only"], ingest, publish])
        self.assertEqual(commands("review-ingest"), [review, review + ["--active"]])
