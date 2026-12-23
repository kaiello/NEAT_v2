"""R54. Structural checks for a pinned synthetic pack. No scoring or graph."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from neat import core
from neat.store import LocalStore
import verify_handoff as verify


def load(pack: Path, pins: dict[str, str]) -> tuple[dict, dict, dict[str, int]]:
    actual = {}
    doc, originals, cases = verify.read_pack(pack, inputs=actual)
    core.require(actual == pins and len(originals) in (3, 4) and 30 <= len(cases) <= 36)
    counts = {field: sum(case["mode"] == mode for case in cases)
              for field, mode in (("support", "support"), ("ambiguous", "ambiguous"), ("negatives", "abstain"))}
    core.require(all(counts.values()))
    return doc, originals, counts


def population(pack: Path, pins: dict[str, str]) -> dict[str, int]:
    # Recheck the exact directory and the PDF bytes too, including between lanes.
    return load(pack, pins)[2]


def project(pack: Path, pins: dict[str, str]) -> dict[str, int]:
    doc, originals, counts = load(pack, pins)
    with TemporaryDirectory() as tmp:
        ref = verify.staged(LocalStore(tmp), doc, originals)
        pages = {key: verify.extract(raw) for key, raw in originals.items()}
        core.project(doc, pages, ref, doc["scope"])
    core.require(population(pack, pins) == counts)
    return counts


def worker() -> int:
    # Keep even native decoder diagnostics out of the preflight receipt.
    with os.fdopen(os.dup(1), "w", encoding="ascii") as report, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            pack, manifest, cases = sys.argv[1:]
            counts = project(Path(pack), {"manifest.json": manifest, "cases.json": cases})
            print(json.dumps(counts, sort_keys=True), file=report)
        except Exception:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(worker())
