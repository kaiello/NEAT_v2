"""R45. Verify the local Card 6b build before consuming a sealed evaluation."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import export_kit as kit
from cold_replay import PACKAGE_CHECKS
from export_kit import require

BASE = "6a5a04d729b772b2169190e532bc1f68df39db7f"
LANES = ("v3_lexical", "v3_e5")
# Support, lexical minimum, negatives, clarifications. E5 must recover all support.
FROZEN = {
    "stage": {"dev": (10, 7, 5, 1), "holdout": (9, 4, 2, 1)},
    "bench": {"dev": (12, 9, 6, 2), "holdout": (10, 5, 3, 2)},
    "relay": {"dev": (12, 9, 6, 2), "holdout": (9, 6, 5, 2)},
    "valve": {"dev": (12, 10, 6, 2), "holdout": (9, 6, 5, 2)},
}


def check_split(row, scope, split, lane):
    support, minimum, negatives, ambiguous = FROZEN[scope][split]
    require(row["support"] == support and row["negatives"] == row["abstained"] == negatives
            and row["ambiguous"] == row["clarified"] == ambiguous)
    floor = support if lane == "v3_e5" else minimum
    require(floor <= row["strict"] == row["complete"] <= support and row["links"] >= floor
            and row["extra_links"] == 0 and not row["extra"])


def python(*args, **settings):
    env = dict(os.environ, NEAT_RANK_TEST="1", NEAT_GRAPH_TEST="1",
               PIP_NO_INDEX="1", AWS_EC2_METADATA_DISABLED="true", **settings)
    env["NEAT_LOCAL_ENGINE"] = "podman"  # Keep the preflighted native runtime in child processes.
    return subprocess.run([sys.executable, "-B", *args], cwd=kit.ROOT, env=env,
                          stdin=subprocess.DEVNULL, capture_output=True, timeout=3600)


def regression(stats):
    from tests.relay_gate import MATRICES

    def demo(*args):
        proc = python("-m", "neat.demo", *args)
        proc.check_returncode()
        return json.loads(proc.stdout)

    smoke = demo("smoke")
    require(smoke["status"] == "passed" and smoke["stale_links_withheld"] == 2
            and smoke["graph_off_abstained"] == 2)
    stats["regression"] = {}
    for scope, splits in FROZEN.items():
        stats["stage"] = scope
        commands = [(("evaluate", s), {s}) for s in splits] if scope == "stage" else [
            ((scope + "-eval",), set(splits))]
        for args, expected in commands:
            report = demo(*args)
            require(report["corpus"] == scope and report["matrix_sha256"] == MATRICES[scope][1]
                    and set(report["splits"]) == expected)
            for split, rows in report["splits"].items():
                summary = stats["regression"][scope + "/" + split] = {}
                for lane in LANES:
                    row = rows[lane]
                    check_split(row, scope, split, lane)
                    summary[lane] = {k: row[k] for k in ("strict", "links", "clarified", "abstained")}


def models_dir():
    value = os.getenv("NEAT_MODEL_DIR")
    return kit.checked(Path(value) if value else kit.OUT / "models", True)


def public_checks(stats):
    stats["stage"] = "checkout"
    require(sys.version_info[:2] == (3, 12) and Path.cwd().resolve() == kit.ROOT.resolve())
    stats["commit"] = kit.revision()
    kit.run("git", "merge-base", "--is-ancestor", BASE, "HEAD")
    kit.run("git", "diff", "--exit-code", BASE, "HEAD", "--", "neat", "tests", "tools",
            "Containerfile", ".containerignore", "requirements*.txt",
            ":(exclude)tools/check_card6b.py", ":(exclude)tests/test_card6b.py")
    stats["stage"] = "reader"
    base = kit.checked(Path(os.environ["NEAT_READER_BASE"]))
    reader = kit.checked(kit.OUT / "reader.zip")
    require(kit.digest(base) == kit.BASE)
    kit.check_reader(base, reader)
    stats["reader_sha256"] = kit.digest(reader)
    stats["stage"] = "models"
    models = models_dir()
    for name, pin in kit.MODELS.items():
        require(kit.digest(models / name) == pin)
    stats["stage"] = "images"
    images = {role: kit.inspect(role) for role in kit.ROLES}
    require(images["ingest"] != images["search"])
    stats["images"] = images
    stats["stage"] = "packages"
    python("-c", PACKAGE_CHECKS, REPLAY_INGEST=images["ingest"],
           REPLAY_SEARCH=images["search"]).check_returncode()
    stats["stage"] = "graph_suite"
    suite = python("-m", "unittest", "discover", "-s", "tests", "-v")
    suite.check_returncode()
    stats["tests"] = suite_count(suite.stderr)
    stats["stage"] = "smoke"
    regression(stats)
    require(kit.revision() == stats["commit"] and kit.digest(reader) == stats["reader_sha256"])


def suite_count(stderr):
    lines = stderr.decode("utf-8", "replace").splitlines()
    # Discovery with a misspelled opt-in or zero discovered tests can exit 0.
    require(lines[-1:] == ["OK"])
    for test in ("test_graph_sample", "test_pinned_authorized_paths_and_immutable_replay",
                 "test_real_reusable_ranker", "test_reversed_clarification_is_equivalent"):
        require(any(line.startswith(test + " (") and line.endswith(" ... ok") for line in lines))
    return int(next(line.split()[1] for line in lines if line.startswith("Ran ")))


def read_seal(pack):
    from verify_handoff import read

    return {name: sha256(read(pack / name)).hexdigest() for name in ("manifest.json", "cases.json")}


def reserve(pack, inputs):
    # Only called after the public lane. Manifest pins protect the original PDFs.
    require(read_seal(pack) == inputs)
    folder = kit.checked(kit.OUT, True) / ("card6b-" + inputs["cases.json"])
    folder.mkdir(mode=0o700, exist_ok=False)
    return folder


def run_lane(folder, pack, lane):
    args = ["--models", str(models_dir())] if lane == "v3_e5" else []
    # Keep even an incomplete receipt private. Never retry an interrupted lane.
    with (folder / (lane + ".json")).open("xb") as receipt:
        run = python("tools/verify_handoff.py", "--pack", str(pack), *args)
        receipt.write(run.stdout)
    require(not run.stderr)
    return run.returncode, json.loads(run.stdout)


def validate(report, code, lane, commit, inputs):
    require(report["stage"] == "done" and "error" not in report and report["lane"] == lane
            and report["revision"] == {"commit": commit, "dirty": False}
            and report["inputs"] == inputs
            and report["model"] == (kit.MODELS if lane == "v3_e5" else {}))
    for field in ("support", "complete", "ambiguous", "clarified", "negatives", "abstained",
                  "extra_links", "reopened_links"):
        require(type(report[field]) is int and report[field] >= 0)
    require(isinstance(report["failed_cases"], list) and type(report["revocation_checked"]) is bool)
    ok = True
    for total, correct in (("support", "complete"), ("negatives", "abstained"),
                           ("ambiguous", "clarified")):
        require(0 < report[total] <= 256 and 0 <= report[correct] <= report[total])
        ok = ok and report[correct] == report[total]
    ok = (ok and not report["failed_cases"] and report["extra_links"] == 0
          and report["reopened_links"] > 0 and report["revocation_checked"] is True)
    require(report["passed"] is ok and code == int(not ok))
    return ok


def paired(pack, inputs, stats):
    stats.update(stage="seal", lanes={})
    folder = reserve(pack, inputs)
    totals = None
    for lane in LANES:
        stats["stage"] = lane
        require(kit.revision() == stats["commit"])
        code, row = run_lane(folder, pack, lane)
        require(kit.revision() == stats["commit"])
        passed = validate(row, code, lane, stats["commit"], inputs)
        counts = (row["support"], row["ambiguous"], row["negatives"])
        require(totals is None or totals == counts)
        totals = counts
        summary = stats["lanes"][lane] = {"passed": passed}
        for field in ("support", "complete", "negatives", "abstained", "ambiguous", "clarified",
                      "extra_links", "reopened_links", "revocation_checked"):
            summary[field] = row[field]
    return all(row["passed"] for row in stats["lanes"].values())


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("invalid arguments")


def main(argv=None):
    stats = {"stage": "args", "result": "blocked"}
    try:
        cli = Parser(description=__doc__, allow_abbrev=False)
        cli.add_argument("--pack", type=Path)
        cli.add_argument("--manifest-sha256")
        cli.add_argument("--cases-sha256")
        args = cli.parse_args(argv)
        inputs = {"manifest.json": args.manifest_sha256, "cases.json": args.cases_sha256}
        if args.pack is None:
            require(all(v is None for v in inputs.values()))
        else:
            require(all(v and re.fullmatch(kit.SHA, v) for v in inputs.values()))
        public_checks(stats)
        if args.pack is None:
            result = "public_only"
        else:
            result = "passed" if paired(args.pack, inputs, stats) else "misses"
        stats.update(stage="done", result=result)
    except Exception as exc:
        # Never echo child diagnostics or user-controlled exception names.
        known = (ValueError, KeyError, TypeError, OSError, PermissionError, FileNotFoundError,
                 FileExistsError, RuntimeError, ImportError, ModuleNotFoundError, json.JSONDecodeError,
                 subprocess.CalledProcessError, subprocess.TimeoutExpired)
        stats.update(result="blocked", error=type(exc).__name__ if type(exc) in known else "Exception")
    print(json.dumps(stats, sort_keys=True))
    return {"blocked": 2, "misses": 1}.get(stats["result"], 0)


if __name__ == "__main__":
    sys.path.insert(0, str(kit.ROOT))
    raise SystemExit(main())
