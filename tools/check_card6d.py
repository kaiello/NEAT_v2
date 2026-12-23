"""R54. Offline public build, structural preflight and separately guarded paired evaluation."""
import ast
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

import check_card6c as prior
from check_card6c import gate, kit, require, save

if __name__ == "__main__":
    sys.path.insert(0, str(kit.ROOT))

from neat import core
from project6d import population

BASE = "168275d8489e04bb3a1ae1f03e2abe89edcea460"
BASE_TESTS = 234
# SHA-256 of sorted unittest IDs discovered at BASE, joined by LF without a trailing LF.
BASE_IDS = "f88def668eb5006dedceb405b13c73fd96d8314649fb34aa89b042d5992135bc"
METRICS = ("exact_evidence", "wrong_evidence", "wrong_parts", "missing_parts", "unsupported_answers",
           "gold_seeds", "gold_parts", "candidate_seed_hits", "candidate_part_hits",
           "candidate_seed_complete", "candidate_part_complete", "cold_us", "warm_p50_us", "warm_p95_us")


def preflight(stats: dict, commit: str) -> Path:
    require(commit != BASE)
    kit.run("git", "merge-base", "--is-ancestor", BASE, commit)
    return prior.preflight(stats, commit)


def tag(role: str, run: str) -> str:
    require(role in kit.ROLES and re.fullmatch("[a-f0-9]{32}", run))
    return f"localhost/neat-{role}:card6d-{run}"


def build(role: str, cache: Path, run: str) -> str:
    name = tag(role, run)
    args = ["podman", "build", "--pull=never", "--network=none", "--http-proxy=false",
            "--platform", "linux/amd64", "--target", role, "-t", name, "-f", "Containerfile"]
    if role == "search":
        args += ["--volume", str(cache / "wheels5c") + ":/opt/wheels:ro",
                 "--build-context", "models=" + str(cache / "models")]
    kit.run(*args, ".")
    return kit.inspect(role, name)


def added_tests() -> set[str]:
    names = {f"{path.stem}.{cls.name}.{method.name}"
             for path in (kit.ROOT / "tests").glob("test_*6d*.py")
             for cls in ast.parse(kit.checked(path).read_bytes()).body if isinstance(cls, ast.ClassDef)
             for method in cls.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_")}
    require(names)
    return names


def failure_record(stats: dict, suite: subprocess.CompletedProcess) -> None:
    # Keep only known public methods, never subtest arguments or process diagnostics.
    known = {name for path in (kit.ROOT / "tests").glob("test_*.py")
             for name in re.findall(rb"(?m)^    def (test_[a-z0-9_]+)\(", kit.checked(path).read_bytes())}
    failed = set(re.findall(rb"(?m)^(?:FAIL|ERROR): (test_[a-z0-9_]+) \(", suite.stderr))
    save(kit.OUT / "card6d-graph-failure.json",
         dict(commit=stats["commit"], run=stats["run"], returncode=suite.returncode,
              failed=sorted(name.decode("ascii") for name in failed & known)))


def check_suite(stats: dict, suite: subprocess.CompletedProcess) -> None:
    if suite.returncode:
        try:
            failure_record(stats, suite)
        except (OSError, ValueError):
            pass
        suite.check_returncode()
    count = gate.suite_count(suite.stderr)
    # Discovery on Python 3.12 prints method (module.Class.method) before executing the test.
    names = re.findall(r"(?m)^test_\w+ \((test_\w+\.\w+\.test_\w+)\)", suite.stderr.decode("utf8", "replace"))
    added = added_tests()
    old = set(names) - added
    require(count == len(names) == len(set(names)) == BASE_TESTS + len(added))
    require(added <= set(names) and len(old) == BASE_TESTS)
    require(sha256("\n".join(sorted(old)).encode("ascii")).hexdigest() == BASE_IDS)
    stats["tests"] = count


def counters(row: dict, fields: tuple[str, ...]) -> None:
    require(all(type(row[k]) is int and row[k] >= 0 for k in fields))


def regression_floor(rows: dict) -> None:
    require(set(rows) == {f"{scope}/{split}" for scope, parts in gate.FROZEN.items() for split in parts})
    for name, lanes in rows.items():
        scope, split = name.split("/")
        support, minimum, neg, amb = gate.FROZEN[scope][split]
        require(set(lanes) == set(gate.LANES))
        for lane, row in lanes.items():
            counters(row, ("strict", "links", "clarified", "abstained"))
            floor = support if lane == "v3_e5" else minimum
            require(floor <= row["strict"] <= support and row["links"] >= row["strict"]
                    and row["clarified"] == amb and row["abstained"] == neg)


def public_row(row: dict) -> dict:
    counters(row, (*prior.FIELDS[:-2], *METRICS))
    require(type(row["authorization_checked"]) is bool and type(row["revocation_checked"]) is bool)
    require((row["support"], row["ambiguous"], row["negatives"]) == (18, 5, 13))
    require(row["complete"] <= 18 and row["clarified"] <= 5 and row["abstained"] <= 13)
    require(row["complete"] <= row["exact_evidence"] <= row["support"]
            and row["unsupported_answers"] <= row["negatives"] - row["abstained"]
            and row["wrong_parts"] == row["extra_links"]
            and row["reopened_links"] + row["missing_parts"] == row["gold_parts"] + row["wrong_parts"]
            and row["warm_p50_us"] <= row["warm_p95_us"])
    require(row["gold_seeds"] == 23 and row["gold_parts"] == 57
            and row["candidate_seed_hits"] <= row["gold_seeds"]
            and row["candidate_part_hits"] <= row["gold_parts"]
            and row["candidate_seed_complete"] <= 18 and row["candidate_part_complete"] <= 18)
    perfect = (row["complete"] == 18 and row["clarified"] == 5 and row["abstained"] == 13
               and row["extra_links"] == 0 and row["reopened_links"] > 0 and row["revocation_checked"]
               and row["authorization_checked"])
    require(row["passed"] is perfect)
    return {k: row[k] for k in (*prior.FIELDS, *METRICS, "authorization_checked")}


def checked_evaluation(result: dict, commit: str) -> dict:
    core.shape(result, "commit stage lanes review")
    require(result["stage"] == "done" and result["commit"] == commit)
    require(set(result["lanes"]) == set(gate.LANES))
    lanes = {lane: public_row(row) for lane, row in result["lanes"].items()}
    review = prior.review(lanes) and all(row["authorization_checked"] for row in lanes.values())
    require(result["review"] is review)
    return dict(commit=commit, stage="done", review=review, lanes=lanes)


def evaluate(commit: str) -> dict:
    proc = gate.python("tools/evaluate6d.py")
    result = checked_evaluation(core.decode(proc.stdout), commit)
    require(proc.returncode == int(not result["review"]))
    return result


def public(stats: dict, cache: Path) -> str:
    stats["stage"] = "fresh_output"
    kit.OUT.mkdir(mode=0o700, exist_ok=True)
    kit.checked(kit.OUT, True)
    reader = kit.OUT / "reader.zip"
    receipt = kit.OUT / "card6d-public.json"
    require(not os.path.lexists(reader) and not os.path.lexists(receipt))
    run = uuid4().hex
    save(kit.OUT / "card6d-started.json", dict(commit=stats["commit"], run=run))
    stats["run"] = run
    stats["stage"] = "reader"
    gate.python("tools/package.py").check_returncode()
    kit.check_reader(Path(os.environ["NEAT_READER_BASE"]), kit.checked(reader))
    stats["reader_sha256"] = kit.digest(reader)
    images = stats["images"] = {}
    for role in kit.ROLES:
        stats["stage"] = role
        images[role] = build(role, cache, stats["run"])
    require(images["ingest"] != images["search"])
    stats["stage"] = "packages"
    gate.python("-c", gate.PACKAGE_CHECKS, REPLAY_INGEST=images["ingest"],
                REPLAY_SEARCH=images["search"]).check_returncode()
    stats["stage"] = "graph_suite"
    check_suite(stats, gate.python("-m", "unittest", "discover", "-s", "tests", "-v"))
    stats["stage"] = "smoke"
    gate.regression(stats)
    regression_floor(stats["regression"])
    stats["stage"] = "evaluation"
    evaluation = stats["evaluation"] = evaluate(stats["commit"])
    require(kit.revision() == stats["commit"] and kit.digest(reader) == stats["reader_sha256"])
    result = "public_only" if evaluation["review"] else "misses"
    save(receipt, dict(stats, stage="done", result=result))
    stats["public_sha256"] = kit.digest(receipt)
    return result


def public_receipt(commit: str) -> str:
    raw = kit.checked(kit.OUT / "card6d-public.json").read_bytes()
    record = core.decode(raw)
    require(record["commit"] == commit and record["stage"] == "done" and record["result"] == "public_only")
    require(type(record["tests"]) is int and record["tests"] == BASE_TESTS + len(added_tests()))
    regression_floor(record["regression"])
    require(checked_evaluation(record["evaluation"], commit)["review"])
    require(kit.digest(kit.OUT / "reader.zip") == record["reader_sha256"])
    images = record["images"]
    require(set(images) == set(kit.ROLES) and images["ingest"] != images["search"])
    for role in kit.ROLES:
        require(kit.inspect(role, tag(role, record["run"])) == images[role])
    return sha256(raw).hexdigest()


def sealed_inputs(commit: str, public_pin: str, digest: str) -> dict[str, str]:
    raw = kit.checked(kit.OUT / "card6d-author.json").read_bytes()
    require(sha256(raw).hexdigest() == digest)
    seal = core.decode(raw)
    core.shape(seal, "commit public_sha256 manifest cases")
    require(seal["commit"] == commit and seal["public_sha256"] == public_pin)
    pins = {"manifest.json": seal["manifest"], "cases.json": seal["cases"]}
    require(all(core.matches(kit.SHA, pin) for pin in pins.values()))
    return pins


def project(pack: Path, pins: dict[str, str]) -> dict[str, int]:
    child = gate.python("tools/project6d.py", str(pack), pins["manifest.json"], pins["cases.json"])
    require(child.returncode == 0 and not child.stderr)
    counts = core.decode(child.stdout)
    core.shape(counts, "support ambiguous negatives")
    counters(counts, prior.TOTALS)
    require(min(counts.values()) > 0 and 30 <= sum(counts.values()) <= 36)
    return counts


def unchanged(record: dict, pack: Path) -> None:
    require(kit.revision() == record["commit"])
    require(kit.digest(kit.OUT / "card6d-public.json") == record["public_sha256"])
    require(kit.digest(kit.OUT / "card6d-author.json") == record["author_sha256"])
    require(population(pack, record["inputs"]) == record["counts"])


def paired(stats: dict, folder: Path, pack: Path, record: dict) -> str:
    stats["stage"] = "reservation"
    folder.mkdir(mode=0o700, exist_ok=False)
    save(folder / "started.json", record)
    lanes = stats["lanes"] = {}
    for lane in gate.LANES:
        stats["stage"] = lane
        unchanged(record, pack)
        code, row = gate.run_lane(folder, pack, lane)
        unchanged(record, pack)
        gate.validate(row, code, lane, record["commit"], record["inputs"])
        require(all(row[k] == record["counts"][k] for k in prior.TOTALS))
        lanes[lane] = {k: row[k] for k in prior.FIELDS}
    stats["review"] = prior.review(lanes)
    result = "passed" if all(row["passed"] for row in lanes.values()) else "misses"
    save(folder / "result.json", dict(stats, stage="done", result=result))
    return result


def operator(stats: dict, cache: Path, digest: str, preflight_only: bool) -> str:
    stats["stage"] = "unused"
    folder = cache / "card6d-sealed"
    require(not os.path.lexists(folder))
    stats["stage"] = "public_receipt"
    public_pin = stats["public_sha256"] = public_receipt(stats["commit"])
    stats["stage"] = "seal"
    pins = sealed_inputs(stats["commit"], public_pin, digest)
    receipt = kit.OUT / "card6d-preflight.json"
    if not preflight_only:
        kit.checked(receipt)
    stats["stage"] = "projection"
    pack = kit.checked(kit.OUT / "operator6d", True)
    counts = project(pack, pins)
    record = dict(commit=stats["commit"], public_sha256=public_pin, author_sha256=digest,
                  inputs=pins, counts=counts)
    require(kit.revision() == stats["commit"] and kit.digest(kit.OUT / "card6d-public.json") == public_pin
            and kit.digest(kit.OUT / "card6d-author.json") == digest)
    if preflight_only:
        save(receipt, record)
        return "preflight_only"
    require(core.canonical(core.decode(kit.checked(receipt).read_bytes())) == core.canonical(record))
    return paired(stats, folder, pack, record)


def main(argv: list[str] | None = None) -> int:
    stats = dict(stage="args", result="blocked")
    try:
        cli = gate.Parser(allow_abbrev=False)
        cli.add_argument("--commit", required=True)
        mode = cli.add_mutually_exclusive_group()
        mode.add_argument("--preflight")
        mode.add_argument("--seal-sha256")
        args = cli.parse_args(argv)
        require(core.matches("[a-f0-9]{40}", args.commit))
        digest = args.preflight if args.preflight is not None else args.seal_sha256
        require(digest is None or core.matches(kit.SHA, digest))
        stats.update(stage="checkout", commit=args.commit)
        cache = preflight(stats, args.commit)
        result = (public(stats, cache) if digest is None
                  else operator(stats, cache, digest, args.preflight is not None))
        stats.update(result=result, stage="done")
    except (Exception, KeyboardInterrupt) as exc:
        known = (KeyboardInterrupt, ValueError, OSError, FileNotFoundError, PermissionError,
                 FileExistsError, RuntimeError, ImportError, ModuleNotFoundError,
                 json.JSONDecodeError, subprocess.CalledProcessError, subprocess.TimeoutExpired)
        blocked = dict(stage=stats["stage"], result="blocked",
                       error=type(exc).__name__ if type(exc) in known else "Exception")
        if "run" in stats:
            try:
                save(kit.OUT / "card6d-blocked.json", dict(blocked, commit=stats["commit"], run=stats["run"]))
            except (OSError, ValueError):
                pass
        stats = blocked
    print(json.dumps(stats, sort_keys=True))
    return {"blocked": 2, "misses": 1}.get(stats["result"], 0)


if __name__ == "__main__":
    raise SystemExit(main())
