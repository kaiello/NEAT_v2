"""R09, R17, R20. Exercise prebuilt Lambda artifacts locally, without credentials or uploads."""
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
from neat import facets, handlers

for module in (boto3, neo4j, facets, handlers):
    loader = module.__loader__
    if not isinstance(loader, zipimporter) or not os.path.samefile(loader.archive, archive):
        raise RuntimeError("module outside ZIP")
for name in ("extract", "rank", "router", "demo", "local", "fixtures", "bench"):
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

from neat import core, facets, handlers
from neat.store import LocalStore

for name in ("router", "fixtures", "bench"):
    if find_spec("neat." + name) is not None:
        raise RuntimeError("unexpected ingest module")

store = LocalStore("/tmp/work")


def document(key, item):
    source = store.put(key, base64.b64decode(item["pdf"], validate=True))
    return dict(source=source, labels=item["labels"], assets=item["assets"])


fixture = json.load(sys.stdin)
schema = int(sys.argv[1])
if schema == 1:
    scope = "stage"
    body = document("sources/stage/r1.pdf", fixture)
elif schema == 2 and set(fixture) == {"guide", "atlas"}:
    scope = "bench"
    body = {"documents": {name: document(f"sources/bench/r1/{name}.pdf", item)
                          for name, item in fixture.items()}}
else:
    raise RuntimeError("invalid package fixture")
manifest = dict(schema=schema, scope=scope, edition="r1", **body)
manifest_ref = store.put(f"manifests/{scope}/r1.json", json.dumps(manifest).encode())
runtime = handlers.Runtime(store=store, scope=scope)
result = handlers.ingest({"manifest": manifest_ref}, None, runtime=runtime)
if not re.fullmatch("[a-f0-9]{64}", result.get("build", "")) or result["edition"] != "r1":
    raise RuntimeError("invalid build or edition")
if handlers.ingest({"manifest": manifest_ref}, None, runtime=runtime) != result:
    raise RuntimeError("ingest retry changed the result")
if schema == 2:
    index, originals = core.load(store, scope, result["build"])
    for name, item in fixture.items():
        if (index["sources"][name] != manifest["documents"][name]["source"]
                or originals[name] != base64.b64decode(item["pdf"], validate=True)):
            raise RuntimeError("bundle source mismatch")
    assets = {asset["key"]: asset for asset in index["assets"]}
    redirect = assets["latch service"]
    if (redirect["document"] != "guide" or redirect["see"] != "F21A"
            or assets["F21A"]["document"] != "atlas"):
        raise RuntimeError("cross-document reference mismatch")
print(f"ingest-schema{schema}-ok")
"""


def fixture(schema: int = 1) -> bytes:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from neat import bench, fixtures

    def encode(raw, labels, assets):
        return {"pdf": base64.b64encode(raw).decode("ascii"), "labels": labels, "assets": assets}

    if schema == 1:
        data = encode(*fixtures.sample("r1"))
    elif schema == 2:
        data = {name: encode(*doc) for name, doc in bench.sample("r1").items()}
    else:
        raise ValueError("invalid fixture schema")
    return json.dumps(data).encode("ascii")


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
    command = ["podman", "run", "--rm", "--pull=never", "--read-only", "--tmpfs",
               "/tmp:rw,size=192m", "--network", "none", "--http-proxy=false", "--cap-drop=all",
               "-i", "--entrypoint", "python", IMAGE, "-B", "-c", INGEST]
    for schema in (1, 2):
        check(f"ingest-schema{schema}", [*command, str(schema)], fixture(schema))
        print(f"Ingest image passed synthetic r1 schema {schema} ingestion and identical retry.", flush=True)


if __name__ == "__main__":
    main()
