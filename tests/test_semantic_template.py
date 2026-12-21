"""R24. Run the same network, identity, role and storage checks on semantic SAM."""
from pathlib import Path

import yaml

from tests import test_template as original


ROOT = Path(__file__).resolve().parents[1]


class SemanticLambdaTemplate(original.LambdaTemplate):
    @classmethod
    def setUpClass(cls):
        cls.template = yaml.safe_load((ROOT / "template-semantic.yaml").read_bytes())
        cls.resources = cls.template["Resources"]

    def test_separate_packages_and_required_settings(self):
        # The parent asserts the exact ZIP-only Search layout. Compare against
        # its entire frozen template, allowing only the semantic Search delta.
        expected = yaml.safe_load((ROOT / "template.yaml").read_bytes())
        params = expected["Parameters"]
        params["SearchImageUri"] = dict(
            params["IngestImageUri"],
            Description="Approved regional ECR image pinned by digest, with neat.handlers.search as CMD.")
        search = expected["Resources"]["Search"]["Properties"]
        for field in ("Handler", "Runtime", "CodeUri"):
            del search[field]
        search.update(MemorySize=1536, PackageType="Image", ImageUri=original.ref("SearchImageUri"))
        search["Environment"]["Variables"]["NEAT_MODEL_DIR"] = "/var/task/models"
        self.assertEqual(self.template, expected)
        jobs = self.typed("Serverless::Function")
        for name in ("Index", "Source"):
            self.assertEqual(jobs[name]["CodeUri"], "out/reader.zip")
        for name in ("Search", "Ingest"):
            self.assertEqual(jobs[name]["ImageUri"], original.ref(name + "ImageUri"))
            self.assertIn("@sha256:[a-f0-9]{64}", params[name + "ImageUri"]["AllowedPattern"])
