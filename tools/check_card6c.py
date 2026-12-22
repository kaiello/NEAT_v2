"""R49. Isolated Windows public build and a separate one-shot review gate."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit
from uuid import uuid4

import check_card6b as gate
import export_kit as kit
from export_kit import require

BASE = "3fce0f61b45cfa31fa447ad7701623474a0d5d53"
MIN_TESTS = 234  # 205 frozen + 18 development/readback + 11 runner checks.
TOTALS = ("support", "ambiguous", "negatives")
FIELDS = (*TOTALS, "complete", "clarified", "abstained", "extra_links", "reopened_links",
          "passed", "revocation_checked")


def save(path, value):
    with path.open("x", encoding="ascii") as stream:
        json.dump(value, stream, sort_keys=True, indent=2)


def preflight(stats, commit):
    require(sys.platform == "win32" and sys.version_info[:2] == (3, 12))
    require(Path.cwd().resolve() == kit.ROOT.resolve() and kit.revision() == commit)
    require(commit != BASE)
    kit.run("git", "merge-base", "--is-ancestor", BASE, commit)
    stats["commit"] = commit
    common = kit.run("git", "rev-parse", "--path-format=absolute", "--git-common-dir")
    cache = kit.checked(Path(common).parent / "out", True)
    require(cache.samefile(kit.ROOT.parent))
    kit.checked(kit.ROOT, True)
    stats["stage"] = "cache"
    base = cache / "review-6801984/out/reader.zip"
    models = kit.checked(cache / "models", True)
    require(kit.digest(base) == kit.BASE)
    require({p.name for p in models.iterdir()} == set(kit.MODELS))
    require(all(kit.digest(models / n) == pin for n, pin in kit.MODELS.items()))
    wheels = kit.inventory(cache / "wheels5c", "whl")
    require(sha256(kit.sums(wheels)).hexdigest() == kit.WHEELS)
    os.environ.update(NEAT_READER_BASE=str(base), NEAT_MODEL_DIR=str(models),
                      PIP_NO_INDEX="1", AWS_EC2_METADATA_DISABLED="true",
                      AWS_CONFIG_FILE=os.devnull, AWS_SHARED_CREDENTIALS_FILE=os.devnull)
    stats["stage"] = "engine"
    require(not any(os.getenv(k) for k in ("CONTAINER_HOST", "CONTAINER_CONNECTION")))
    rows = json.loads(kit.run("podman", "system", "connection", "list", "--format", "json"))
    active, = [row for row in rows if row["Default"]]
    uri = urlsplit(active["URI"])
    require(active["IsMachine"] is True and uri.scheme == "ssh"
            and uri.hostname in ("localhost", "127.0.0.1", "::1"))
    os.environ["CONTAINER_CONNECTION"] = active["Name"]
    kit.run("podman", "info", "--format", "{{.Version.Version}}")
    return cache


def tag(role, run):
    require(role in kit.ROLES and re.fullmatch("[a-f0-9]{32}", run))
    return f"localhost/neat-{role}:card6c-{run}"


def build(role, cache, run):
    name = tag(role, run)
    args = ["podman", "build", "--pull=never", "--network=none", "--http-proxy=false",
            "--platform", "linux/amd64", "--target", role, "-t", name, "-f", "Containerfile"]
    if role == "search":
        args += ["--volume", str(cache / "wheels5c") + ":/opt/wheels:ro",
                 "--build-context", "models=" + str(cache / "models")]
    kit.run(*args, ".")
    return kit.inspect(role, name)


def check_suite(stats, suite):
    if suite.returncode:
        # A subtest header can contain the entire question. Retain only
        # method names also declared in this checkout's public tests.
        try:
            known = {name for path in (kit.ROOT / "tests").glob("test_*.py")
                     for name in re.findall(rb"(?m)^    def (test_[a-z0-9_]+)\(", kit.checked(path).read_bytes())}
            failed = set(re.findall(rb"(?m)^(?:FAIL|ERROR): (test_[a-z0-9_]+) \(", suite.stderr))
            save(kit.OUT / "card6c-graph-failure.json",
                 dict(commit=stats["commit"], run=stats["run"], returncode=suite.returncode,
                      failed=sorted(name.decode("ascii") for name in failed & known)))
        except (OSError, ValueError):
            # A missing or unwritable diagnostic must not mask the suite failure.
            pass
    suite.check_returncode()
    stats["tests"] = gate.suite_count(suite.stderr)
    require(stats["tests"] >= MIN_TESTS)
    for name in ("test_wind_e5", "test_review_e5", "test_card6c_reopen_and_revoke"):
        require(any(line.startswith(name + " (") and line.endswith(" ... ok")
                    for line in suite.stderr.decode("utf-8", "replace").splitlines()))


def public(stats, cache):
    stats["stage"] = "reader"
    require(not os.path.lexists(kit.OUT / "reader.zip"))
    gate.python("tools/package.py").check_returncode()
    reader = kit.OUT / "reader.zip"
    kit.check_reader(Path(os.environ["NEAT_READER_BASE"]), kit.checked(reader))
    stats["reader_sha256"] = kit.digest(reader)
    stats["run"] = uuid4().hex
    images = stats["images"] = {}
    for role in kit.ROLES:
        stats["stage"] = role
        images[role] = build(role, cache, stats["run"])
    require(images["ingest"] != images["search"])
    stats["stage"] = "packages"
    gate.python("-c", gate.PACKAGE_CHECKS, REPLAY_INGEST=images["ingest"],
                REPLAY_SEARCH=images["search"]).check_returncode()
    stats["stage"] = "graph_suite"
    suite = gate.python("-m", "unittest", "discover", "-s", "tests", "-v")
    check_suite(stats, suite)
    stats["stage"] = "smoke"
    gate.regression(stats)
    require(kit.revision() == stats["commit"] and kit.digest(reader) == stats["reader_sha256"])


def review(lanes):
    require(set(lanes) == set(gate.LANES))
    e5 = lanes["v3_e5"]
    return 10 * e5["complete"] >= 9 * e5["support"] and all(
        row["clarified"] == row["ambiguous"] and row["abstained"] == row["negatives"]
        and row["extra_links"] == 0 and row["reopened_links"] > 0 and row["revocation_checked"]
        for row in lanes.values())


def verify_population(pack, inputs):
    require(gate.read_seal(pack) == inputs)
    from verify_handoff import read_pack

    pins = {}
    _, originals, cases = read_pack(pack, inputs=pins)
    require(pins == inputs and len(originals) in (3, 4) and 30 <= len(cases) <= 36)
    require({c["mode"] for c in cases} == {"support", "ambiguous", "abstain"})


def paired(stats, folder, pack, inputs):
    # One reservation across all linked worktrees of this checkout.
    # A partial run spends it too. No cleanup or retry path.
    stats["stage"] = "reservation"
    folder.mkdir(mode=0o700, exist_ok=False)
    save(folder / "started.json", dict(commit=stats["commit"], inputs=inputs,
                                       public_sha256=stats["public_sha256"]))
    stats["stage"] = "population"
    verify_population(pack, inputs)
    lanes = stats["lanes"] = {}
    totals = None
    for lane in gate.LANES:
        stats["stage"] = lane
        require(kit.revision() == stats["commit"] and gate.read_seal(pack) == inputs)
        code, row = gate.run_lane(folder, pack, lane)
        require(kit.revision() == stats["commit"] and gate.read_seal(pack) == inputs)
        gate.validate(row, code, lane, stats["commit"], inputs)
        counts = tuple(row[k] for k in TOTALS)
        require(30 <= sum(counts) <= 36 and (totals is None or counts == totals))
        totals = counts
        lanes[lane] = {k: row[k] for k in FIELDS}
    stats["review"] = review(lanes)
    return "passed" if all(row["passed"] for row in lanes.values()) else "misses"


def sealed(stats, cache, receipt, digest):
    stats["stage"] = "unused"
    folder = cache / "card6c-sealed"
    require(not os.path.lexists(folder))
    stats["stage"] = "public_receipt"
    raw = kit.checked(receipt).read_bytes()
    stats["public_sha256"] = sha256(raw).hexdigest()
    prior = json.loads(raw)
    require(prior["stage"] == "done" and prior["result"] == "public_only"
            and prior["commit"] == stats["commit"] and prior["tests"] >= MIN_TESTS)
    require(kit.digest(kit.OUT / "reader.zip") == prior["reader_sha256"])
    for role in kit.ROLES:
        require(kit.inspect(role, tag(role, prior["run"])) == prior["images"][role])
    stats["stage"] = "seal"
    raw = kit.checked(kit.OUT / "card6c-author.json").read_bytes()
    require(sha256(raw).hexdigest() == digest)
    seal = json.loads(raw)
    require(set(seal) == {"commit", "public_sha256", "manifest", "cases"}
            and seal["commit"] == stats["commit"] and seal["public_sha256"] == stats["public_sha256"])
    inputs = {"manifest.json": seal["manifest"], "cases.json": seal["cases"]}
    require(all(re.fullmatch(kit.SHA, pin) for pin in inputs.values()))
    pack = kit.checked(kit.OUT / "operator6c", True)
    result = paired(stats, folder, pack, inputs)
    save(folder / "result.json", dict(stats, result=result, stage="done"))
    return result


def main():
    stats = dict(stage="args", result="blocked")
    try:
        cli = gate.Parser(allow_abbrev=False)
        cli.add_argument("--commit", required=True)
        cli.add_argument("--seal-sha256")
        args = cli.parse_args()
        require(re.fullmatch("[a-f0-9]{40}", args.commit))
        stats["stage"] = "checkout"
        cache = preflight(stats, args.commit)
        receipt = kit.OUT / "card6c-public.json"
        if args.seal_sha256 is None:
            stats["stage"] = "fresh_output"
            require(not os.path.lexists(kit.OUT))
            public(stats, cache)
            result = "public_only"
            save(receipt, dict(stats, stage="done", result=result))
            stats["public_sha256"] = kit.digest(receipt)
        else:
            require(re.fullmatch(kit.SHA, args.seal_sha256))
            result = sealed(stats, cache, receipt, args.seal_sha256)
        stats.update(stage="done", result=result)
    except (Exception, KeyboardInterrupt) as exc:
        # Only fixed class names may leave this process, never arbitrary
        # subclass names, arguments, paths or child stderr.
        known = (KeyboardInterrupt, ValueError, OSError, FileNotFoundError, PermissionError,
                 FileExistsError, RuntimeError, ImportError, ModuleNotFoundError,
                 json.JSONDecodeError, subprocess.CalledProcessError, subprocess.TimeoutExpired)
        stats.update(result="blocked", error=type(exc).__name__ if type(exc) in known else "Exception")
    print(json.dumps(stats, sort_keys=True))
    return {"blocked": 2, "misses": 1}.get(stats["result"], 0)


if __name__ == "__main__":
    sys.path.insert(0, str(kit.ROOT))
    raise SystemExit(main())
