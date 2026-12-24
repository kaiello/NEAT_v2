"""R69. Verify an exact public checkout. Emit one path-free JSON receipt on stdout."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import monotonic
from urllib.request import urlopen
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]

BASE = "a753baa77ce398439220dfde581f9cf37294eeae"
PYTHON = "3.12.14"
IMAGE_ID = "sha256:6e47503356fe6b0e8f3ba48afc714ed95475d0c32ac97c62b30737af2e8846bd"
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


def normalized(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def lock() -> dict:
    packages = {}
    include = "-r " + READER
    for path in (READER, LOCK):
        lines = (ROOT / path).read_text().splitlines()
        require(lines.count(include) == int(path == LOCK), "invalid reader include")
        for line in lines:
            if not line or line.startswith("#") or line == include:
                continue
            match = re.fullmatch(r"([\w.-]+)==([\w.]+) --hash=sha256:([a-f0-9]{64})", line)
            require(match and normalized(match[1]) not in packages, "invalid lock")
            packages[normalized(match[1])] = (match[2], match[3])
    return packages


def installed(rows, expected):
    observed = {normalized(name): version for name, version in rows}
    require(len(rows) == len(observed) and observed == expected, "distribution drift")
    return observed


def wheels(root: Path, pins: set):
    files = list(root.iterdir())
    require(len(files) == len(pins) and all(p.is_file() and not p.is_symlink()
            and p.suffix == ".whl" for p in files), "wheel inventory")
    observed = sorted(digest(p) for p in files)
    require(set(observed) == pins, "wheel cache mismatch")
    return observed


def check_cache(root: Path, key: str, pins: set, *, preparing=False):
    entries = {"models", "wheels"} if preparing else {"identity", "models", "wheels"}
    require(root.is_dir() and not root.is_symlink()
            and {p.name for p in root.iterdir()} == entries
            and not any(p.is_symlink() for p in root.iterdir())
            and (preparing or (root / "identity").read_text() == key), "cache identity mismatch")
    hashes = wheels(root / "wheels", pins)
    from neat import rank
    models = root / "models"
    require({p.name for p in models.iterdir()} == set(rank.FILES), "model inventory")
    return dict(wheel_sha256=hashes, e5_sha256={n: sha256(rank._read(models / n)).hexdigest()
                                              for n in rank.FILES})


class Run:
    def __init__(self, report, scratch):
        self.report = report
        self.scratch = scratch
        self.owner = uuid4().hex
        self.env = dict(environment(scratch), NEAT_RUN_ID=self.owner)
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
        with subprocess.Popen(command, cwd=ROOT, env=self.env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, start_new_session=True) as child:
            try:
                stdout, _ = child.communicate(timeout=2400)
            except BaseException:
                # Stop descendants before the parent sweeps only this run's graph containers.
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait(timeout=10)
                raise
            finally:
                stage.update(exit=child.returncode, seconds=round(monotonic() - start, 3))
        if tests:
            from tools.cloud_suite import passed
            row = next((s[4:] for s in reversed(stdout.splitlines()) if s.startswith(b"R69=")), None)
            if row is None:
                return
            counts = json.loads(row)
            stage["counts"] = counts
            if not passed(counts, tests, list(skips), name):
                return
        if capture:
            from tools.cloud_evidence import aggregate, benchmark_mismatch
            if not child.returncode:
                stage["result"] = aggregate(name, json.loads(stdout))
                if name.removesuffix("-O") == "portable":
                    synthetic = self.report["steps"][-2]
                    require(synthetic["name"] == name.replace("portable", "synthetic")
                            and synthetic["result"]["editions"]["r1"]["input"] == stage["result"]["input"],
                            "inconsistent synthetic input")
            elif name == "benchmark" and child.returncode == 1:
                stage["result"] = benchmark_mismatch(json.loads(stdout))
        stage["passed"] = child.returncode == 0

    def tests(self, name, expected, *modules, flags=(), skips=()):
        self.step(name, [self.python, "-B", *flags, "-m", "tools.cloud_suite", *modules],
                  tests=expected, skips=skips)

    def offline(self):
        self.step("board", [self.python, "-B", "-S", "tools/engineering.py", "--check"])
        for opt in ((), ("-O",)):
            self.tests("controls" + ("-O" if opt else ""), 54, "tests.engineering_checks",
                       "tests.cloud_checks", "tests.inventory_checks", "tests.evidence_checks", flags=("-S", *opt))
        self.tests("offline", 22, "tests.test_discovery", "tests.test_facets",
                   "tests.test_store", flags=("-S",))

    def graph(self, warm):
        from neat.local import DOCKER, IMAGE
        require(re.fullmatch(r"docker.io/library/neo4j@sha256:[a-f0-9]{64}", IMAGE), "image pin")
        server = self.output(*DOCKER, "info", "--format", "{{.ServerVersion}}")
        require(re.fullmatch(r"[0-9]+(?:[.][0-9]+){2}", server), "unexpected Docker version")
        inspect = (*DOCKER, "image", "inspect", "--format", "{{.Id}} {{.Os}} {{.Architecture}}", IMAGE)
        try:
            metadata = self.output(*inspect)
            prior = True
        except subprocess.CalledProcessError as error:
            if warm or "No such image:" not in error.stderr:
                raise
            prior = False
        if not warm:
            self.output(*DOCKER, "pull", "--platform", "linux/amd64", IMAGE)
            metadata = self.output(*inspect)
        identity, system, arch = metadata.split()
        require((identity, system, arch) == (IMAGE_ID, "linux", "amd64"), "image mismatch")
        version = self.output(*DOCKER, "run", "--rm", "--pull=never", "--network=none",
                              "--name", "neat-test-" + self.owner + "-" + uuid4().hex,
                              "--label", "neat.run=" + self.owner,
                              "--entrypoint", "neo4j", IMAGE, "--version")
        require(version == "5.26.12", "Neo4j version")
        return dict(engine="docker", version=server, id=identity, system=system,
                    architecture=arch, community=version, prior_presence=prior)

    def bootstrap(self, cache: Path, warm: bool):
        from neat import extract, local, rank
        info = self.report
        info["phase"] = "platform"
        require(platform.python_version() == PYTHON and platform.python_implementation() == "CPython"
                and sys.platform == "linux" and platform.machine() == "x86_64", "unsupported platform")
        packages = lock()
        pins = {h for version, h in packages.values()}
        expected = info["expected"] = dict(
            tesseract="tesseract 5.5.0", english_sha256=extract.ENG, e5_revision=rank.REVISION,
            e5_sha256={k: h for k, (_, size, h) in rank.FILES.items()},
            packages=dict({k: v for k, (v, h) in packages.items()}, pip="25.0.1"),
            wheel_sha256=sorted(pins), image=local.IMAGE, image_id=IMAGE_ID, platform="linux/amd64",
            community="5.26.12")
        observed = info["observed"] = {}
        version = self.output("tesseract", "--version").splitlines()[0]
        require(version == expected["tesseract"], "Tesseract version")
        english = digest(Path("/usr/share/tesseract-ocr/5/tessdata/eng.traineddata"))
        require(english == extract.ENG, "OCR weights")
        observed.update(tesseract=version, english_sha256=english)
        self.python = self.scratch / "venv/bin/python"
        self.output(sys.executable, "-I", "-m", "venv", self.scratch / "venv")
        pip = [self.python, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir"]
        require(self.output(*pip, "--version").split()[1] == "25.0.1", "unexpected pip")
        inputs = {p: digest(ROOT / p) for p in
                  (LOCK, READER, "requirements.txt", "requirements-rank.txt", "neat/local.py",
                   "neat/rank.py", "neat/extract.py", "neat/scans.py", "tests/fixtures/scan-sheets.bin",
                   "tools/cloud_suite.py", "tools/cloud_evidence.py", "tools/verify.py")}
        key = sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
        info.update(cache="warm" if warm else "clean", identity=key, inputs=inputs)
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
        info["phase"] = "validate cache"
        observed.update(check_cache(cache, key, pins, preparing=not warm))
        info["phase"] = "install"
        self.output(*pip, "install", "--no-index", "--find-links", wheel_dir, *opts)
        self.output(*pip, "check")
        rows = self.output(self.python, "-I", "-c",
                           "import importlib.metadata as m,json; print(json.dumps("
                           "[[d.metadata['Name'],d.version] for d in m.distributions()]))")
        observed["packages"] = installed(json.loads(rows), expected["packages"])
        info["phase"] = "Neo4j"
        observed["graph"] = self.graph(warm)
        info["phase"] = "cache recheck"
        check_cache(cache, key, pins, preparing=not warm)
        if not warm:
            with (cache / "identity").open("x") as marker:
                marker.write(key)
        observed["cache_verified"] = True
        self.env.update(NEAT_LOCAL_ENGINE="docker", NEAT_MODEL_DIR=str(models),
                        NEAT_GRAPH_TEST="1", NEAT_RANK_TEST="1", PIP_NO_INDEX="1")

    def runtime(self):
        self.tests("engine", 8, "tests.engine_checks")
        self.step("smoke", [self.python, "-B", "-m", "neat.demo", "smoke"], capture=True)
        self.step("benchmark", [self.python, "-B", "-m", "tools.cloud_benchmark"], capture=True)
        self.tests("scans", 6, "tests.scan_checks")
        self.tests("originals", 1, "tests.pdf_checks")
        for flags in ((), ("-O",)):
            suffix = "-O" if flags else ""
            self.tests("targeted" + suffix, 149, *("tests." + m for m in TARGETS), flags=flags)
            for command in ("synthetic", "portable", "reader"):
                args = ["--model-dir", self.env["NEAT_MODEL_DIR"]] if command == "reader" else []
                self.step(command + suffix, [self.python, "-B", *flags, "-m", "tools.assets8a",
                          command, *args], capture=True)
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
    report = dict(schema=2, mode=mode, started=datetime.now(timezone.utc).isoformat(), base=BASE,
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
                from neat import local
                try:
                    run.bootstrap(args.cache or run.scratch / "artifacts", bool(args.cache and not args.prepare))
                    report["bootstrap_seconds"] = round(monotonic() - start, 3)
                    if not args.prepare:
                        report["phase"] = "runtime"
                        run.runtime()
                finally:
                    if report["phase"] in ("Neo4j", "cache recheck", "runtime"):
                        report["owned_cleanup"] = False
                        local.cleanup("docker", run.owner)
                        report["owned_cleanup"] = True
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
