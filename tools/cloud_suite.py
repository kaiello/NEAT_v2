"""R69. Count distinct unittest methods and retain only public, qualified failure IDs."""
from hashlib import sha256
import json
import re
import sys
import unittest


# Review each changed method inventory before updating a pin. Match check_card6d.BASE_IDS.
PRIOR = "f88def668eb5006dedceb405b13c73fd96d8314649fb34aa89b042d5992135bc"
PINS = {
    "discovery": "0f2743908fe419b6ad3a9d676bd0aa9857261ed6c5bcc0f81737a47292d6c0c9",
    "targeted": "1bb23e1e904395b100f87b471596732c4183024de5f282c6b2da5a532371a93e",
    "offline": "dc28d2eb9cc060f9c706636ab1caecf0eb940640c0a9ec1f21b727db904e2a62",
    "engine": "c96f3669ded3ebd463a702a4db946d141d0860a10ac935806e2b6af6d00493db",
    "scans": "27efd0d5c7f315b5b37c0953132312849999ab811783cb8e50da91024e7635a1",
    "originals": "3613c7de0cbd43769963d23eebd0d1beabcf1e992d1708b9a10c8e8330cdb832",
    "controls": "a2526090d84d18b06cf1c86d71188ccf2e944765833f7edc31ccddce8309c33c",
}


def digest(ids):
    return sha256("\n".join(sorted(ids)).encode("ascii")).hexdigest()


def method(test):
    name = getattr(test, "test_case", test).id()
    return name if re.fullmatch(r"(?:tests\.)?\w+\.\w+\.test_\w+", name, re.ASCII) else "unknown"


class Count(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started = []
        self.succeeded = []

    def startTest(self, test):
        super().startTest(test)
        self.started.append(method(test))

    def addSuccess(self, test):
        super().addSuccess(test)
        self.succeeded.append(method(test))

    def summary(self, discovery=False):
        # Failing subtests may record several events for one executed method.
        failures = sorted({method(t) for t, _ in self.failures})
        errors = sorted({method(t) for t, _ in self.errors})
        skipped = sorted(method(t) for t, _ in self.skipped)
        unexpected = [method(t) for t in self.unexpectedSuccesses]
        unexpected.extend(method(t) for t, _ in self.expectedFailures)
        outcomes = self.succeeded + failures + errors + skipped + unexpected
        valid = ("unknown" not in self.started and self.testsRun == len(set(self.started))
                 and sorted(self.started) == sorted(outcomes))
        row = dict(total=self.testsRun, passed=len(self.succeeded), skipped=skipped,
                   failures=failures, failure_events=len(self.failures), errors=errors,
                   error_events=len(self.errors), unexpected=unexpected, valid=valid,
                   ids_sha256=digest(self.started))
        if discovery:
            # Card 6d added only modules matching test_*6d*.py.
            prior = [i for i in self.started if "6d" not in i.split(".", 1)[0]]
            row.update(prior_sha256=digest(prior), valid=valid and len(prior) == 234)
        return row


def passed(counts, expected, skips, name):
    group = name.removesuffix("-O")
    return (group in PINS and counts.get("ids_sha256") == PINS[group]
            and (group != "discovery" or counts.get("prior_sha256") == PRIOR)
            and counts.get("valid") is True
            and type(counts.get("total")) is int and counts["total"] == expected
            and type(counts.get("passed")) is int and counts["passed"] == expected - len(skips)
            and counts.get("skipped") == skips
            and all(counts.get(k) == [] for k in ("failures", "errors", "unexpected"))
            and not counts.get("failure_events") and not counts.get("error_events"))


if __name__ == "__main__":
    runner = unittest.TextTestRunner(resultclass=Count)
    result = unittest.main(module=None, exit=False, testRunner=runner).result
    summary = result.summary(discovery="discover" in sys.argv)
    print("R69=" + json.dumps(summary), flush=True)
    sys.exit(0 if result.wasSuccessful() and summary["valid"] else 1)
