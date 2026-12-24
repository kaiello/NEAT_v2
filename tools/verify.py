"""R69. Verify an exact public checkout. Emit one path-free JSON receipt on stdout."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]

BASE = "a753baa77ce398439220dfde581f9cf37294eeae"
PYTHON = "3.12.14"
LOCK = "requirements-cloud.txt"
READER = "requirements-reader.txt"
WINDOWS = "test_rank.LocalE5.test_windows_scoring_after_docling_import"
TARGETS = """
card8a_paper card8a_support card8a_qualifiers card8a_visibility
card8a_occurrences card8a_competing card8a_registry_review card8a_metrics_review card8a_release_review
card8a_checks card8a_guard card8a_catalog card8a_ocr card8a_portable card8a_frame card8a_layout card8a_projection
card7a_checks card7b_checks card8_checks card8_lifecycle
""".split()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def environment(scratch: Path) -> dict:
    return dict(PATH="/usr/local/bin:/usr/bin:/bin", HOME=str(scratch), TMPDIR=str(scratch),
                LANG="C.UTF-8", PYTHONDONTWRITEBYTECODE="1", PIP_CONFIG_FILE=os.devnull,
                OMP_THREAD_LIMIT="1", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1",
                AWS_EC2_METADATA_DISABLED="true", GIT_NO_REPLACE_OBJECTS="1",
                GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")


def preflight(root: Path, env=None) -> None:
    """No transport, even on older Git versions. Check objects before reading history."""
    settings = dict(os.environ if env is None else env, GIT_ALLOW_PROTOCOL="",
                    GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=root, env=settings, timeout=60,
                                       stderr=subprocess.PIPE, text=True).strip()

    keys = git("config", "--name-only", "--list").lower().splitlines()
    require(not any(k == "extensions.partialclone" or k.endswith((".promisor", ".partialclonefilter"))
                    for k in keys), "partial clone")
    objects = root / git("rev-parse", "--git-path", "objects")
    require(not (objects / "info/alternates").exists() and not any((objects / "pack").glob("*.promisor")),
            "borrowed or partial history")
    require(git("rev-parse", "--is-shallow-repository") == "false", "full history required")
    require("?" not in git("rev-list", "--objects", "--no-object-names", "--missing=print", "HEAD"),
            "missing historical objects")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def lock() -> dict:
    packages = {}
    for path in (READER, LOCK):
        for line in (ROOT / path).read_text().splitlines():
            if not line or line.startswith("#") or line == "-r " + READER:
                continue
            match = re.fullmatch(r"([\w.-]+)==([\w.]+) --hash=sha256:([a-f0-9]{64})", line)
            require(match and match[1] not in packages, "invalid lock")
            packages[match[1]] = (match[2], match[3])
    return packages


def wheels(root: Path, pins: set):
    files = list(root.iterdir())
    require(len(files) == len(pins) and all(p.is_file() and not p.is_symlink()
            and p.suffix == ".whl" for p in files) and {digest(p) for p in files} == pins,
            "wheel cache mismatch")


def check_cache(root: Path, key: str, pins: set):
    require(root.is_dir() and not root.is_symlink()
            and {p.name for p in root.iterdir()} == {"identity", "models", "wheels"}
            and not any(p.is_symlink() for p in root.iterdir())
            and (root / "identity").read_text() == key, "cache identity mismatch")
    wheels(root / "wheels", pins)
    from neat import rank
    models = root / "models"
    require({p.name for p in models.iterdir()} == set(rank.FILES), "model inventory")
    for name in rank.FILES:
        rank._read(models / name)


def passed(counts, minimum, skips):
    return (counts["total"] >= minimum and counts["skipped"] == skips and not counts.get("missing_passes")
            and not any(counts[k] for k in ("failures", "errors", "unexpected")))


def aggregate(name, row):
    """Keep only the expected numeric observations from successful runtime commands."""
    if name == "smoke":
        require(row["status"] == "passed" and row["stale_links_withheld"] == 2
                and [r["pages"] for r in row["history"]] == [[3, 4], [4, 5], [3, 4]], "smoke")
        return dict(generations=3, stale_links_withheld=2)
    if name == "benchmark":
        keys = ("cold_us", "warm_n", "warm_p50_us", "warm_p95_us",
                "warm_searches_per_second", "process_peak_rss_kib", "readbacks")
        require(row["passed"] is True and row["readbacks"] == 42 and row["warm_n"] == 20
                and all(type(row[k]) in (int, float) and row[k] > 0 for k in keys), "benchmark")
        return {k: row[k] for k in keys}
    calls = row["lanes"]["e5"]["scorer_calls"]
    lane = dict(searches=3, reopened=6, regions=6, scorer_calls=0)
    expected = dict(lanes=dict(lexical=lane, e5=dict(lane, scorer_calls=calls)),
                    denied=5, rollback=True, revoked=True, command="reader")
    require(type(calls) is int and calls > 0 and row == expected, "reader")
    return expected


def suite():
    """Use unittest's CLI loader and runner, retaining method IDs but no tracebacks or arguments."""
    import unittest

    def names(tests):
        result = []
        for test in tests:
            ident = getattr(test, "test_case", test).id()
            result.append(ident if re.fullmatch(r"[\w.]+", ident) else "unknown")
        return result

    class Count(unittest.TextTestResult):
        successes = 0
        required = {"test_graph_sample", "test_selectors", "test_real_reusable_ranker",
                    "test_pinned_authorized_paths_and_immutable_replay",
                    "test_reversed_clarification_is_equivalent"}

        def addSuccess(self, test):
            super().addSuccess(test)
            self.successes += 1
            self.required.discard(test.id().split(".")[-1])

    runner = unittest.TextTestRunner(resultclass=Count)
    result = unittest.main(module=None, exit=False, testRunner=runner).result
    counts = dict(total=result.testsRun, passed=result.successes, skipped=names(t for t, _ in result.skipped),
                  errors=names(t for t, _ in result.errors), failures=names(t for t, _ in result.failures),
                  unexpected=names([*result.unexpectedSuccesses, *(t for t, _ in result.expectedFailures)]))
    if "discover" in sys.argv:
        counts["missing_passes"] = sorted(result.required)
    print("R69=" + json.dumps(counts), flush=True)
    sys.exit(0 if result.wasSuccessful() else 1)


class Run:
    def __init__(self, report, scratch):
        self.report = report
        self.scratch = scratch
        self.env = environment(scratch)
        self.python = sys.executable

    def output(self, *args, download=False):
        env = self.env.copy()
        if download:
            # Preserve the platform's HTTPS egress route only during public setup.
            for key in ("HTTPS_PROXY", "https_proxy", "SSL_CERT_FILE"):
                if key in os.environ:
                    env[key] = os.environ[key]
        return subprocess.check_output(args, cwd=ROOT, env=env, stderr=subprocess.PIPE,
                                       timeout=600, text=True).strip()

    def source(self):
        def git(*args):
            return self.output("git", *args)
        preflight(ROOT, self.env)
        git("merge-base", "--is-ancestor", BASE, "HEAD")
        require(all(line.startswith("H ") for line in git("ls-files", "-v").splitlines()),
                "unchecked index entries")
        require(not git("status", "--porcelain", "--ignored"), "dirty checkout")
        return dict(commit=git("rev-parse", "HEAD"), tree=git("rev-parse", "HEAD^{tree}"))

    def step(self, name, command, *, tests=0, skips=(), capture=False):
        print(name, file=sys.stderr, flush=True)
        start = monotonic()
        stage = dict(name=name, passed=False)
        self.report["steps"].append(stage)
        result = subprocess.run(command, cwd=ROOT, env=self.env, capture_output=True, timeout=2400)
        stage.update(exit=result.returncode, seconds=round(monotonic() - start, 3))
        if tests:
            row = next((s[4:] for s in reversed(result.stdout.splitlines()) if s.startswith(b"R69=")), None)
            if row is None:
                return
            counts = json.loads(row)
            stage["counts"] = counts
            if not passed(counts, tests, list(skips)):
                return
        if capture and not result.returncode:
            stage["result"] = aggregate(name, json.loads(result.stdout))
        stage["passed"] = result.returncode == 0

    def tests(self, name, minimum, *modules, flags=(), skips=()):
        self.step(name, [self.python, "-B", *flags, "-c", "from tools.verify import suite; suite()",
                         *modules], tests=minimum, skips=skips)

    def offline(self):
        self.step("board", [self.python, "-B", "-S", "tools/engineering.py", "--check"])
        for opt in ((), ("-O",)):
            self.tests("controls" + ("-O" if opt else ""), 34, "tests.engineering_checks",
                       "tests.cloud_checks", flags=("-S", *opt))
        self.tests("offline", 22, "tests.test_discovery", "tests.test_facets",
                   "tests.test_store", flags=("-S",))

    def bootstrap(self, cache: Path, warm: bool):
        from neat import extract, rank
        info = self.report
        info["phase"] = "platform"
        require(platform.python_version() == PYTHON and platform.python_implementation() == "CPython"
                and sys.platform == "linux" and platform.machine() == "x86_64", "unsupported platform")
        require(self.output("tesseract", "--version").splitlines()[0] == "tesseract 5.5.0",
                "Tesseract version")
        require(digest(Path("/usr/share/tesseract-ocr/5/tessdata/eng.traineddata")) == extract.ENG,
                "OCR weights")
        self.python = self.scratch / "venv/bin/python"
        self.output(sys.executable, "-I", "-m", "venv", self.scratch / "venv")
        pip = [self.python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir"]
        require(self.output(*pip, "--version").split()[1] == "25.0.1", "unexpected pip")
        packages = lock()
        pins = {h for version, h in packages.values()}
        inputs = {p: digest(ROOT / p) for p in
                  (LOCK, READER, "requirements.txt", "requirements-rank.txt", "neat/local.py",
                   "neat/rank.py", "neat/extract.py", "tools/verify.py")}
        key = sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        info.update(cache="warm" if warm else "clean", identity=key, inputs=inputs,
                    pip="25.0.1", packages={k: v for k, (v, h) in packages.items()},
                    tesseract="5.5.0", english_sha256=extract.ENG, e5_revision=rank.REVISION,
                    e5_sha256={k: h for k, (_, size, h) in rank.FILES.items()})
        wheel_dir = cache / "wheels"
        models = cache / "models"
        opts = ["--only-binary=:all:", "--require-hashes", "-r", LOCK]
        if not warm:
            info["phase"] = "download wheels"
            cache.mkdir(mode=0o700)
            self.output(*pip, "download", "--index-url", "https://pypi.org/simple",
                        "-d", wheel_dir, *opts, download=True)
            info["phase"] = "download E5"
            models.mkdir()
            # Both approved assets live at the pinned revision root.
            for name in rank.FILES:
                with urlopen(rank.BASE + name, timeout=180) as stream:
                    (models / name).write_bytes(rank._verified(stream, name))
            (cache / "identity").write_text(key)
        info["phase"] = "validate cache"
        check_cache(cache, key, pins)
        info["phase"] = "install"
        self.output(*pip, "install", "--no-index", "--find-links", wheel_dir, *opts)
        self.output(*pip, "check")
        info["phase"] = "Neo4j"
        image = self.output(self.python, "-B", "-c", "from neat.local import IMAGE; print(IMAGE)")
        require(re.fullmatch(r"docker.io/library/neo4j@sha256:[a-f0-9]{64}", image), "image pin")
        info["graph"] = dict(engine="docker", version=self.output("docker", "info", "--format",
                                                                 "{{.ServerVersion}}"), image=image)
        if not warm:
            self.output("docker", "pull", "--platform", "linux/amd64", image)
        version = self.output("docker", "run", "--rm", "--pull=never", "--network=none",
                              "--entrypoint", "neo4j", image, "--version")
        require(version == "5.26.12", "Neo4j version")
        info["graph"]["community"] = version
        self.env.update(NEAT_LOCAL_ENGINE="docker", NEAT_MODEL_DIR=str(models),
                        NEAT_GRAPH_TEST="1", NEAT_RANK_TEST="1", PIP_NO_INDEX="1")

    def runtime(self):
        self.tests("engine", 1, "tests.engine_checks")
        self.step("smoke", [self.python, "-B", "-m", "neat.demo", "smoke"], capture=True)
        self.step("benchmark", [self.python, "-B", "-m", "tools.cloud_benchmark"], capture=True)
        self.tests("originals", 1, "tests.pdf_checks")
        for flags in ((), ("-O",)):
            suffix = "-O" if flags else ""
            self.tests("targeted" + suffix, 149, *("tests." + m for m in TARGETS), flags=flags)
            for command in ("synthetic", "portable", "reader"):
                args = ["--model-dir", self.env["NEAT_MODEL_DIR"]] if command == "reader" else []
                self.step(command + suffix, [self.python, "-B", *flags, "-m", "tools.assets8a",
                          command, *args], capture=command == "reader")
        self.tests("discovery", 294, "discover", "-s", "tests", "-v", skips=(WINDOWS,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--offline", action="store_true", help="stdlib CI checks only")
    modes.add_argument("--prepare", action="store_true", help="populate new --cache, no runtime suite")
    parser.add_argument("--cache", type=Path, help="external prepared directory, no new downloads on reuse")
    parser.add_argument("--expect", help="require this exact commit")
    args = parser.parse_args()
    started = monotonic()
    mode = "offline" if args.offline else "prepare" if args.prepare else "full"
    report = dict(schema=1, mode=mode, started=datetime.now(timezone.utc).isoformat(), base=BASE,
                  python=platform.python_version(), system=platform.system(), architecture=platform.machine(),
                  phase="source", steps=[], exit=2)
    try:
        with TemporaryDirectory() as directory:
            run = Run(report, Path(directory))
            source = run.source()
            report.update(source)
            require((args.offline and args.expect is None) or args.expect == source["commit"],
                    "independent exact revision required")
            sys.path.insert(0, str(ROOT))
            require(sys.version_info[:2] == (3, 12), "need Python 3.12")
            require(not (args.offline and args.cache or args.prepare and not args.cache), "cache option")
            if args.cache:
                require(args.cache.is_absolute() and args.cache.resolve() == args.cache
                        and not args.cache.is_relative_to(ROOT), "external cache required")
            report["phase"] = "offline"
            run.offline()
            if not args.offline and all(s["passed"] for s in report["steps"]):
                start = monotonic()
                run.bootstrap(args.cache or run.scratch / "artifacts", bool(args.cache and not args.prepare))
                report["bootstrap_seconds"] = round(monotonic() - start, 3)
                if not args.prepare:
                    report["phase"] = "runtime"
                    run.runtime()
            report["phase"] = "source recheck"
            require(run.source() == source, "source drift")
            report["phase"] = "done"
            report["exit"] = int(not all(s["passed"] for s in report["steps"]))
    except Exception as exc:
        report.update(exit=2, error=type(exc).__name__)
        if isinstance(exc, subprocess.CalledProcessError):
            report["command_exit"] = exc.returncode
    report["seconds"] = round(monotonic() - started, 3)
    print(json.dumps(report, sort_keys=True, indent=2))
    return report["exit"]


if __name__ == "__main__":
    sys.exit(main())
