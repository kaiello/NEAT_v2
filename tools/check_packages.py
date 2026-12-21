"""R09. Exercise prebuilt Lambda artifacts locally, without credentials or uploads."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
IMAGE = "localhost/neat-ingest:pilot1"

READER = r"""
from importlib.util import find_spec
import os
import sys
from zipimport import zipimporter

def offline(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
        raise RuntimeError("reader smoke is offline")

sys.addaudithook(offline)
archive = sys.argv[1]
sys.path.insert(0, archive)
import boto3
import neo4j
from neat import handlers

for module in (boto3, neo4j, handlers):
    loader = module.__loader__
    if not isinstance(loader, zipimporter) or not os.path.samefile(loader.archive, archive):
        raise RuntimeError("module outside ZIP")
for name in ("extract", "rank", "router", "demo", "local", "fixtures"):
    if find_spec("neat." + name) is not None:
        raise RuntimeError("unexpected reader module")
runtime = handlers.Runtime(store=None, scope="stage", graph=None, issuer="local", audience="local")
result = handlers.search({"requestContext": {}}, None, runtime=runtime)
if result.get("statusCode") != 404:
    raise RuntimeError("unauthenticated reader did not withhold")
print("reader-ok")
"""

INGEST = r"""
import base64
from importlib.util import find_spec
import json
import re
import sys

from neat import handlers
from neat.store import LocalStore

if find_spec("neat.router") is not None:
    raise RuntimeError("router packaged with ingest")
fixture = json.load(sys.stdin)
store = LocalStore("/tmp/work")
source = store.put("sources/stage/r1.pdf", base64.b64decode(fixture["pdf"], validate=True))
manifest = dict(schema=1, scope="stage", edition="r1", source=source,
                labels=fixture["labels"], assets=fixture["assets"])
manifest_ref = store.put("manifests/stage/r1.json", json.dumps(manifest).encode())
runtime = handlers.Runtime(store=store, scope="stage")
result = handlers.ingest({"manifest": manifest_ref}, None, runtime=runtime)
if not re.fullmatch("[a-f0-9]{64}", result.get("build", "")):
    raise RuntimeError("invalid build ID")
if handlers.ingest({"manifest": manifest_ref}, None, runtime=runtime) != result:
    raise RuntimeError("ingest retry changed the result")
print("ingest-ok")
"""


def fixture() -> bytes:
    sys.path.insert(0, str(ROOT))
    from neat.fixtures import sample

    raw, labels, assets = sample("r1")
    return json.dumps({"pdf": base64.b64encode(raw).decode("ascii"),
                       "labels": labels, "assets": assets}).encode("ascii")


def check(name: str, args: list[str], data: bytes = b"", env: dict | None = None) -> None:
    # Never forward child diagnostics, document bytes, or local paths to the receipt.
    try:
        run = subprocess.run(args, input=data, env=env, capture_output=True, timeout=180)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(f"{name} check failed ({type(exc).__name__})") from None
    if run.returncode or f"{name}-ok".encode() not in run.stdout.splitlines():
        raise SystemExit(f"{name} check failed (exit {run.returncode})")


def main() -> None:
    if sys.version_info[:2] != (3, 12) or len(sys.argv) != 1:
        raise SystemExit("Use Python 3.12 with tools/check_packages.py and no arguments")
    archive = ROOT / "out" / "reader.zip"
    if not archive.is_file() or any(p.is_symlink() or p.is_junction() for p in (archive.parent, archive)):
        raise SystemExit("Build out/reader.zip locally first")
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(AWS_EC2_METADATA_DISABLED="true", AWS_CONFIG_FILE=os.devnull,
               AWS_SHARED_CREDENTIALS_FILE=os.devnull)
    check("reader", [sys.executable, "-I", "-S", "-B", "-c", READER, str(archive)], env=env)
    print("Reader ZIP passed isolated imports and anonymous search denial (404).", flush=True)
    check("ingest", ["podman", "run", "--rm", "--pull=never", "--read-only", "--tmpfs",
                     "/tmp:rw,size=192m", "--network", "none", "--http-proxy=false", "--cap-drop=all",
                     "-i", "--entrypoint", "python", IMAGE, "-B", "-c", INGEST], fixture())
    print("Ingest image passed synthetic r1 ingestion and identical retry.")


if __name__ == "__main__":
    main()
