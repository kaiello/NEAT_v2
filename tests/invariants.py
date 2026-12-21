"""R31. Frozen, source-derived routing checks. No graph or answer-generation claims."""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from . import bench_cases, relay_cases, semantic_cases, valve_cases


MATRICES = {"stage": semantic_cases, "bench": bench_cases, "relay": relay_cases, "valve": valve_cases}
ABSENT = ("gasket", "spacer", "washer", "bolt", "shim")
COUNTS = (
    "How many {N}s are in {T}?",
    "What is the {N} count in {T}?",
    "{N} quantity in {T}?",
    "What quantity is listed for {N}s in {T}?",
    "What number of {N}s are in {T}?",
    "Count the {N}s in {T}.",
    "{N} qty in {T}?",
)
# Case-sensitive SI symbols. In particular, the article in "2 a day" is not an ampere.
CURRENT = r"(?:mA|A|(?i:milliamps?|milliamperes?|amps?|amperes?))"
UNITS = (
    ("What amperage does {A} specify?", CURRENT),
    ("What is the {A} rating in milliamps?", CURRENT),
    ("How many volts does {A} list?", r"(?:mV|V|kV|(?i:volts?))"),
    ("What wattage is {A}?", r"(?:mW|W|kW|(?i:watts?))"),
    ("What pressure does {A} require?", r"(?i:pa|kpa|mpa|psi|bar|pascals?)"),
    ("What is the {A} temperature in celsius?", r"(?i:°C|degrees? C|celsius)"),
)


@dataclass(frozen=True, order=True)
class Case:
    scope: str
    family: str
    question: str
    expected: tuple[str, ...]

    @property
    def id(self):
        suffix = sha256(self.question.encode()).hexdigest()[:10]
        return f"{self.scope}-{self.family}-{suffix}"


def _counts(scope, key, quotes):
    # Every numbered row in the four approved r1 inventories has a regular plural head.
    heads = set()
    for line in quotes[1:]:
        match = re.search(r"\b([a-z]+)s \d+$", line.lower())
        if not match:
            raise ValueError("unrecognized frozen table row")
        heads.add(match[1])
    tokens = set(re.findall("[a-z]+", " ".join(quotes).lower()))
    missing = {n for n in ABSENT if not {n, n + "s"} & tokens}
    for noun in sorted(heads | missing):
        for template in COUNTS:
            yield Case(scope, "COUNT_POS" if noun in heads else "COUNT_NEG",
                       template.format(N=noun, T=key), (key,) if noun in heads else ())


def _locations(scope, key, src, dst, kind, documents):
    for doc in (src, dst):
        yield Case(scope, "SCOPE", f"In the {doc}, where does {key} point?", (key,))
    others = sorted(documents - {src, dst})
    if others:
        yield Case(scope, "SCOPE", f"In the {others[0]}, where does {key} point?", ())
    yield Case(scope, "SCOPE", f"From the {dst}, where does {key} point?", ())
    yield Case(scope, "SCOPE", f"Which {kind} does the {key} in the {src} point to?", (key,))
    yield Case(scope, "SCOPE", f"Which {kind} does {key} lead to in the {src}?", ())


def _generate(scope, matrix):
    # Expectations come from the pre-existing literal rows and typed redirects.
    # Neither projection code nor the selector supplies labels.
    truth = matrix.TRUTH
    docs = {k: (parts[0][0] if scope != "stage" else None) for k, parts in truth.items()}
    for key, parts in truth.items():
        quotes = [p[-1] for p in parts]
        first = quotes[0]
        yield Case(scope, "CURRENCY", f"Is {key} still current?", (key,))
        if first.startswith("Table "):
            title = first.partition(": ")[2].removesuffix(".").lower()
            yield Case(scope, "CURRENCY", f"Show the current {title}.", (key,))
            yield from _counts(scope, key, quotes)
        elif not first.startswith(("Figure ", "Image ")):
            chain = [key]
            while chain[-1] in matrix.REDIRECT:
                _, target = matrix.REDIRECT[chain[-1]]
                if target in chain or len(chain) >= 3:
                    raise ValueError("invalid frozen path")
                chain.append(target)
            text = "\n".join(p[-1] for name in chain for p in truth[name])
            for template, unit in UNITS:
                if not re.search(r"\b\d+(?:\.\d+)?[ \t]*" + unit + r"\b", text):
                    yield Case(scope, "UNIT_NEG", template.format(A=key), ())
            if docs[key] != docs[chain[-1]]:
                target = chain[-1]
                kind = truth[target][0][-1].split()[0].lower()
                if kind not in ("figure", "image", "table"):
                    raise ValueError("unexpected frozen destination")
                yield from _locations(scope, key, docs[key], docs[target], kind, set(docs.values()))


def safety_cases():
    """R45. Independent extension so the original R31 sample and digest stay fixed."""
    checks = []
    for field, subject, at, table in (
            ("temperature", "tray", "at midday", "T9"),
            ("proof cycle duration", "plant", "", "T8")):
        for modifier in ("ceramic", "central", "copper", "harbor", "temporary"):
            for metric in ("", "highest "):
                for code in ("", f" in {table}"):
                    name = f"{modifier} {subject}"
                    q = " ".join(f"What is the {metric}{field} of the {name} {at}{code}?".split())
                    checks.append(Case("context", "TABLE_PROP_NEG", q, ()))
    for noun in ("entry", "note", "term", "instruction", "definition"):
        for prep in ("in", "within"):
            q = f"Which figure does the cabinet plan {noun} {prep} the plates point to?"
            checks.append(Case("navigation", "NAV_SCOPE", q, ()))
    for verb in ("carry", "contain", "hold", "have", "include"):
        for key in ("Z7A", "Z7B"):
            q = f"Which pages of the ledger {verb} Figure {key}?"
            checks.append(Case("navigation", "NAV_SCOPE", q, ()))
    return tuple(sorted(checks))


def safety_score(ranker):
    from tests.test_context import INVENTORY
    from tests.test_navigation import ASSETS

    return score(safety_cases(), {"context": INVENTORY, "navigation": ASSETS}, ranker)


def cases():
    """Return a deterministic tuple. An empty expected tuple means strict abstention."""
    items = tuple(sorted(c for scope, matrix in MATRICES.items() for c in _generate(scope, matrix)))
    prompts = {(c.scope, c.question.casefold()) for c in items}
    if not 0 < len(items) <= 800 or len(prompts) != len(items) or len({c.id for c in items}) != len(items):
        raise ValueError("invalid invariant inventory")
    return items


def digest(items):
    rows = [[c.scope, c.family, c.question, c.expected] for c in items]
    return sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def projections():
    from neat import bench, core, fixtures, relay, valve
    from neat.store import LocalStore
    from .relay_gate import MATRICES as frozen, PINS

    inventories = {}
    for scope, module in (("stage", fixtures), ("bench", bench), ("relay", relay), ("valve", valve)):
        matrix, pin = frozen[scope]
        if matrix is not MATRICES[scope] or sha256(Path(matrix.__file__).read_bytes()).hexdigest() != pin:
            raise ValueError("frozen matrix changed")
        with TemporaryDirectory() as directory:
            store = LocalStore(directory)
            ref = module.stage(store, "r1", scope)
            build = core.ingest(store, scope, {"manifest": ref})["build"]
            index, raw = core.load(store, scope, build)
            docs = {None: raw} if scope == "stage" else raw
            if {d: sha256(b).hexdigest() for d, b in docs.items()} != PINS[scope]["r1"]:
                raise ValueError("original changed")
            inventories[scope] = index["assets"]
    return inventories


def score(items, inventories, ranker):
    from neat.nlp import select

    families = defaultdict(lambda: {"total": 0, "passed": 0, "misses": []})
    for case in items:
        status, seeds = select(case.question, inventories[case.scope], ranker)
        if case.expected:
            ok = status in ("sources", "candidates") and tuple(k for k, _ in seeds) == case.expected
        else:
            ok = status == "abstained" and seeds == []
        row = families[case.family]
        row["total"] += 1
        row["passed"] += int(ok)
        if not ok:
            row["misses"].append(case.id)
    return dict(families)


def main():
    from neat.rank import scorer

    items = cases()
    ranker = scorer()  # Initialize before Docling on Windows. No downloads.
    inventories = projections()
    report = dict(total=len(items), sha256=digest(items), lexical=score(items, inventories, None),
                  e5=score(items, inventories, ranker))
    report["safety"] = {"lexical": safety_score(None), "e5": safety_score(ranker)}
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))

    if any(group["misses"] for groups in report["safety"].values() for group in groups.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
