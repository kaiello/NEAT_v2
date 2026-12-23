"""R09, R17, R20, R24, R27. Exercise prebuilt Lambda artifacts locally, without credentials or uploads."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
IMAGE = "localhost/neat-ingest:pilot1"
SEARCH_IMAGE = "localhost/neat-search:pilot1"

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
from neat import evidence, facets, handlers, intent, nlp, plan

for module in (boto3, neo4j, evidence, facets, handlers, intent, nlp, plan):
    loader = module.__loader__
    if not isinstance(loader, zipimporter) or not os.path.samefile(loader.archive, archive):
        raise RuntimeError("module outside ZIP")
for name in ("extract", "rank", "router", "demo", "local", "fixtures", "bench", "relay", "valve"):
    if find_spec("neat." + name) is not None:
        raise RuntimeError("unexpected reader module")
if not all(callable(getattr(handlers, name)) for name in ("source", "index", "search")):
    raise RuntimeError("missing ZIP handler")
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

from neat import core, evidence, facets, handlers, intent, nlp, plan
from neat.store import LocalStore

if intent.__file__ != "/var/task/neat/intent.py":
    raise RuntimeError("unexpected intent module location")
if evidence.__file__ != "/var/task/neat/evidence.py" or plan.__file__ != "/var/task/neat/plan.py":
    raise RuntimeError("unexpected retrieval module location")

for name in ("rank", "router", "demo", "local", "fixtures", "bench", "relay", "valve"):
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
elif schema == 2:
    bundles = {frozenset(("guide", "atlas")): "bench",
               frozenset(("manual", "diagrams", "schedule")): "relay",
               frozenset(("guide", "schematics", "parts", "bulletin")): "valve"}
    scope = bundles[frozenset(fixture)]
    body = {"documents": {name: document(f"sources/{scope}/r1/{name}.pdf", item)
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
    if scope == "bench":
        redirect = assets["latch service"]
        if (redirect["document"] != "guide" or redirect["see"] != "F21A"
                or assets["F21A"]["document"] != "atlas"):
            raise RuntimeError("cross-document reference mismatch")
    elif scope == "relay":
        brush = assets["lint brush"]
        fault, = assets["fault lamp"]["parts"]
        if (brush["document"] != "manual" or brush["see"] != "D14B"
                or assets["D14B"]["document"] != "diagrams" or assets["S5"]["document"] != "schedule"
                or (fault["document"], fault["page"], fault["label"], fault["method"])
                != ("diagrams", 4, "9", "ocr")):
            raise RuntimeError("relay reference or stamped scan mismatch")
    elif scope == "valve":
        cloth = assets["chamois cloth"]
        beacon, = assets["fault beacon"]["parts"]
        if (cloth["document"] != "parts" or cloth["see"] != "V32B"
                or assets["V32B"]["document"] != "schematics"
                or [part["quote"] for part in assets["P8"]["parts"]]
                != ["Table P8: Seal kit.", "Retainer rings 4", "Wave springs 6"]
                or (beacon["document"], beacon["page"], beacon["label"], beacon["method"])
                != ("schematics", 4, "11", "ocr")):
            raise RuntimeError("valve reference, table or stamped scan mismatch")
print(f"ingest-schema{schema}-ok")
"""


def fixture(scope: str = "stage") -> bytes:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from neat import bench, fixtures, relay, valve

    def encode(raw, labels, assets):
        return {"pdf": base64.b64encode(raw).decode("ascii"), "labels": labels, "assets": assets}

    if scope == "stage":
        data = encode(*fixtures.sample("r1"))
    else:
        corpus = {"bench": bench, "relay": relay, "valve": valve}[scope]
        data = {name: encode(*doc) for name, doc in corpus.sample("r1").items()}
    return json.dumps(data).encode("ascii")


SEARCH = r"""
import base64
from importlib.util import find_spec
import json
import os
import sys
from contextlib import nullcontext
from pathlib import Path
from stat import S_IMODE
from unittest.mock import patch, Mock

import boto3
import neo4j
from neat import core, evidence, handlers, intent, nlp, plan, rank
from neat.store import LocalStore

if intent.__file__ != "/var/task/neat/intent.py":
    raise RuntimeError("unexpected intent module location")
if evidence.__file__ != "/var/task/neat/evidence.py" or plan.__file__ != "/var/task/neat/plan.py":
    raise RuntimeError("unexpected retrieval module location")

for name in ("router", "demo", "local", "fixtures", "bench", "relay", "valve", "extract"):
    if find_spec("neat." + name) is not None:
        raise RuntimeError("unexpected search module")
if os.environ.get("NEAT_MODEL_DIR") != "/var/task/models":
    raise RuntimeError("model directory missing")
models = Path(os.environ["NEAT_MODEL_DIR"])
core.require(not models.is_symlink() and {p.name for p in models.iterdir()} == {"model.onnx", "tokenizer.json"})
for path in models.iterdir():
    core.require(path.is_file() and not path.is_symlink() and S_IMODE(path.stat().st_mode) == 0o444)
    rank._read(path)

# Host-generated Stagecraft extraction, projected again inside the reader.
data = json.load(sys.stdin)
store = LocalStore("/tmp/search")
source = store.put("sources/stage/r1.pdf", base64.b64decode(data["pdf"], validate=True))
doc = dict(schema=1, scope="stage", edition="r1", source=source,
           labels=data["labels"], assets=data["assets"])
manifest = store.put("manifests/stage/r1.json", core.canonical(doc))
index = core.project(doc, data["pages"], manifest, "stage")
build = index["build"]
artifact = store.put(f"artifacts/stage/{build}.json", core.canonical(index))
core.require(store.cas("BUILD#stage#" + build, 0, dict(generation=1, artifact=artifact)))


class Direct:
    # Test double for this offline package smoke only. The CLI suite uses Neo4j.
    def prepare(self, snapshot, ticket, readers):
        core.require(snapshot == index and readers == ["reader"])
        self.ticket = ticket

    def resolve(self, scope, active, edition, ticket, subject, key):
        core.require((scope, active, edition, ticket, subject) ==
                     ("stage", build, "r1", self.ticket, "reader"))
        asset, = [a for a in index["assets"] if a["key"] == key and "see" not in a]
        return [dict(id=asset["id"], via="DIRECT", evidence=[p["id"] for p in asset["parts"]])]


graph = Direct()
core.publish(store, "stage", graph, dict(build=build, expected=0,
                                       access=dict(read=["reader"], source=["reader"])))
event = dict(requestContext={}, body=json.dumps({"question": "Where is the blue pen kept?"}))
config = dict(NEAT_BUCKET="test", NEAT_TABLE="test", NEAT_SCOPE="stage",
              NEAT_ISSUER="local", NEAT_AUDIENCE="local")
# Replace only the external services. The production loader and scorer run in the image.
observed = Mock()
factory = handlers._default_ranker


def track_ranker():
    scorer = factory()
    core.require(callable(scorer))
    observed.side_effect = scorer
    return observed


with (patch.dict(os.environ, config),
      patch.object(handlers, "AWSStore", return_value=store),
      patch.object(handlers, "remote_graph", side_effect=lambda: nullcontext(graph)),
      patch.object(handlers, "_default_ranker", side_effect=track_ranker) as load):
    core.require(handlers.search(event, None)["statusCode"] == 404)
    load.assert_not_called()
    observed.assert_not_called()
    event["requestContext"]["authorizer"] = {"claims": dict(
        iss="local", aud="local", token_use="id", sub="reader")}
    response = handlers.search(event, None)
    load.assert_called_once_with()
result = json.loads(response["body"])
core.require(response["statusCode"] == 200 and observed.called and result["status"] == "candidates")
hit, = result["hits"]
part, = result["evidence"]
core.require(hit["basis"] in ("semantic", "hybrid") and hit["relevance"] == "related")
core.require(part["asset"] == "marker" and part["quote"] == "Blue marker inside green tray."
             and part["method"] == "ocr" and part["link"].endswith("#page=6"))
print("search-ok")
"""


def search_fixture() -> bytes:
    data = json.loads(fixture())
    from neat.extract import extract
    data["pages"] = extract(base64.b64decode(data["pdf"], validate=True))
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
               "-i", "--entrypoint", "python"]
    for scope, schema in (("stage", 1), ("bench", 2), ("relay", 2), ("valve", 2)):
        check(f"ingest-schema{schema}", [*command, IMAGE, "-B", "-c", INGEST, str(schema)],
              fixture(scope))
        print(f"Ingest passed {scope} r1 schema {schema} and identical retry.", flush=True)
    check("search", [*command, SEARCH_IMAGE, "-B", "-c", SEARCH], search_fixture())
    print("Search passed baked E5 verification, anonymous denial and authorized lookup with a test graph.",
          flush=True)


if __name__ == "__main__":
    main()
