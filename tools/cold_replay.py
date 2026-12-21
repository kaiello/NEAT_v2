"""R32. Private offline rebuild. A partial replay always exits nonzero."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from export_kit import verify

ROOT = Path(__file__).resolve().parents[1]
CONTAINERFILE = "9fd616d36db9f43f8e4d69ca72846e30c7e20a95dcf861c8fa33714b776115d2"


def run(cwd, *args, **settings):
    env = dict(os.environ, GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
               PIP_NO_INDEX="1", PIP_DISABLE_PIP_VERSION_CHECK="1", **settings)
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=900, check=True)
    return result.stdout.decode("utf-8", "replace").strip()


def offline_ingest(repo):
    """Change only dependency acquisition in the disposable checkout."""
    source = (repo / "Containerfile").read_bytes()
    if sha256(source).hexdigest() != CONTAINERFILE:
        raise ValueError("review offline dependency recipe for this revision")
    text = source.decode()
    start = text.index("RUN sed ")
    end = text.index("# Supply the pinned", start)
    # Only explicitly approved original archives on a read-only mount.
    fragment = r"""RUN apt-get --no-download install -y --no-install-recommends /opt/cache/debs/*.deb \
    && test "$(dpkg-query -W -f='${Version}' tesseract-ocr)" = 5.3.0-2 \
    && test "$(dpkg-query -W -f='${Version}' tesseract-ocr-eng)" = 1:4.1.0-2 \
    && tesseract --list-langs | grep -qx eng
COPY requirements-ingest.txt ./
RUN python -m pip install --no-index --find-links=/opt/cache/wheels --no-cache-dir \
    --only-binary=:all: -r requirements-ingest.txt && python -m pip check

"""
    (repo / "Containerfile.ingest").write_bytes((text[:start] + fragment + text[end:]).encode())


def rebuild(repo, kit, stage, tag):
    args = ["podman", "build", "--pull=never", "--no-cache", "--network=none",
            "--http-proxy=false", "--platform", "linux/amd64", "--target", stage, "-t", tag]
    if stage == "search":
        args += ["--volume", f"{kit / 'wheels'}:/opt/wheels:ro",
                 "--build-context", f"models={kit / 'models'}", "-f", "Containerfile"]
    else:
        offline_ingest(repo)
        args += ["--volume", f"{kit / 'ingest-cache'}:/opt/cache:ro", "-f", "Containerfile.ingest"]
    run(repo, *args, ".")
    inspected = run(repo, "podman", "image", "inspect", tag,
                    "--format", "{{.Id}} {{.Os}}/{{.Architecture}}")
    if not re.fullmatch(r"[0-9a-f]{64} linux/amd64", inspected):
        raise ValueError("unexpected image")
    return inspected.split()[0]


# Use the clone's smoke tests with exact rebuilt IDs. Never substitute a
# prebuilt image when a dependency archive is missing.
PACKAGE_CHECKS = """
import os, sys
sys.path.insert(0, 'tools')
import check_packages as checks
checks.SEARCH_IMAGE = os.environ['REPLAY_SEARCH']
if os.environ['REPLAY_INGEST']:
    checks.IMAGE = os.environ['REPLAY_INGEST']
    checks.main()
else:
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR') if k in os.environ}
    env.update(AWS_EC2_METADATA_DISABLED='true', AWS_CONFIG_FILE=os.devnull,
               AWS_SHARED_CREDENTIALS_FILE=os.devnull)
    checks.check('reader', [sys.executable, '-I', '-S', '-B', '-c', checks.READER,
                            str(checks.ROOT / 'out/reader.zip')], env=env)
    checks.check('search', ['podman', 'run', '--rm', '--pull=never', '--read-only',
                            '--tmpfs', '/tmp:rw,size=192m', '--network', 'none',
                            '--http-proxy=false', '--cap-drop=all', '-i', '--entrypoint',
                            'python', checks.SEARCH_IMAGE, '-B', '-c', checks.SEARCH],
                 checks.search_fixture())
"""


def replay(kit, lock, stats):
    stats["stage"] = "kit"
    commit = run(ROOT, "git", "rev-parse", "HEAD")
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or run(ROOT, "git", "status", "--porcelain"):
        raise ValueError("clean checkout required")
    if (kit.drive.startswith("\\") or kit.name != commit or not kit.is_dir()
            or kit.is_junction() or kit.is_symlink()):
        raise ValueError("check kit revision")
    manifest = verify(kit)
    if manifest["commit"] != commit or manifest["ingest_lock"] != lock:
        raise ValueError("unapproved build inputs")
    stats.update(commit=commit, exported=manifest["images"], rebuilt={}, same_id={},
                 missing=[] if lock else ["ingest_debs", "ingest_wheels"])
    kit = kit.resolve(strict=True)
    stats["stage"] = "clone"
    with TemporaryDirectory() as temp:
        repo = Path(temp) / "checkout"
        run(ROOT, "git", "clone", "--no-hardlinks", "--no-checkout", str(ROOT), str(repo))
        run(repo, "git", "-c", "core.autocrlf=false", "checkout", "--detach", commit)
        if run(repo, "git", "rev-parse", "HEAD") != commit or run(repo, "git", "status", "--porcelain"):
            raise ValueError("unexpected checkout")
        stats["stage"] = "reader"
        run(repo, sys.executable, "-B", "tools/package.py",
            NEAT_READER_BASE=str(kit / "deps/reader-base.zip"))
        if (repo / "out/reader.zip").read_bytes() != (kit / "reader.zip").read_bytes():
            raise ValueError("reader mismatch")
        stats["reader_identical"] = True
        tags = []
        try:
            for stage in (("search", "ingest") if lock else ("search",)):
                stats["stage"] = stage
                tag = f"localhost/neat-{stage}:replay-{uuid4().hex}"
                tags.append(tag)
                image = rebuild(repo, kit, stage, tag)
                stats["rebuilt"][stage] = image
                stats["same_id"][stage] = image == stats["exported"][stage]
            stats["stage"] = "checks"
            run(repo, sys.executable, "-B", "-c", PACKAGE_CHECKS,
                REPLAY_SEARCH=stats["rebuilt"]["search"], REPLAY_INGEST=stats["rebuilt"].get("ingest", ""))
            stats["checked"] = ["reader", *stats["rebuilt"]]
        finally:
            for tag in tags:
                subprocess.run(["podman", "untag", tag, tag], capture_output=True, timeout=60)
    stats.update(stage="done" if lock else "missing_ingest_inputs", passed=bool(lock))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path)
    parser.add_argument("--ingest-lock", help="independently approved digest of the ingest inventory")
    args = parser.parse_args()
    stats = {"passed": False}
    try:
        replay(args.kit, args.ingest_lock, stats)
    except Exception as exc:
        stats["error"] = type(exc).__name__
    print(json.dumps(stats, sort_keys=True))
    return 0 if stats["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
