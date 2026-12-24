"""R32. Private, local, synthetic-only OCI handoff. No dependency downloads."""
import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tarfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).absolute().parents[1]
OUT = ROOT / "out"
BASE = "8262a997ef6bd84fe6c79e8a30975d846c72ebc186c590e50416be6755c74474"
WHEELS = "8a27704130f07f76930d437458823e0c4f80ac56878fbb9a5838a118417a40ed"
MODELS = {"tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
          "model.onnx": "4b8205be2a3c5fc53c6534d76a2012064f7309c162b806f2889c6ec8ec4fdcba"}
ROLES = {"ingest": "extract", "search": "rank"}
MODULES = "__init__ core discovery facets intent nlp plan evidence query store connection graph handlers".split()
SHA = r"[0-9a-f]{64}"
TEMPLATE = [
    {"question": "Show P8", "mode": "support", "expected": ["P8"]},
    {"question": "Show the seal", "mode": "ambiguous", "expected": ["inboard seal", "outboard seal"]},
    {"question": "Crop P8", "mode": "abstain", "expected": []},
]
README = """# Private synthetic rehearsal

Keep this kit on the approved local computer in private storage. No external
sharing, upload, public registry, cloud calls or real documents. The trusted
operator supplies a clean checkout of the commit in kit.json, Python 3.12,
the approved host dependencies, English Tesseract and local Linux amd64
Podman with the pinned Python base and Neo4j Community images already present.
Use the repository runbook. Check SHA256SUMS and its separately recorded
digest before use. Local checksums do not authenticate an untrusted sender.
Only run reviewed code and images. Do not modify the kit during verification.

The OCI archives contain the application images. A configuration ID differs
from an archive hash. The search wheels are local repacks. Offline ingest
rebuilding requires a separate approved original package inventory. A null
ingest_lock means this prerequisite is missing and cold replay stays open.
An included ingest_lock must match an independently approved SHA-256.

## Prepare a separate operator pack

From the checkout, create out/operator/pdfs and place one synthetic manual.pdf
there. For bundles use two to four distinct slug.pdf names. No links or extra
files. Each PDF has at most 16 pages and 3 MiB. Draft once, for example

    python -B tools/draft_manifest.py --scope sample --edition r1 --pdf out/operator/pdfs/manual.pdf --out out/operator/manifest.json

For a bundle replace --pdf and its argument with repeated --doc slug=path.
Review the UTF-8 manifest against the originals using docs/asset-contract.md.
Check every digest, native or OCR quote, label, physical page, continuation,
table boundary, key and explicit reference. Use the draft source pins or
the approved file and SHA-256 transport. Local verification assigns fresh
versions. Each file must match one pin.

Write out/operator/cases.json from independent source truth. Adapt
template/cases.json to the actual pack. example/cases.json is an empty
starting point that must fail until at least one support case is added.
Use all three modes for sign-off. Support requires one to three distinct
case-sensitive seed keys, all their evidence paths and no extras. Ambiguous
requires two or three exact choices in any order without evidence. Abstain
requires an empty list and no evidence. Freeze inputs before testing.

    python -B tools/verify_handoff.py --pack out/operator
    python -B tools/verify_handoff.py --pack out/operator --models KIT/models

Replace KIT with the private kit directory. Keep reports local. Record lane,
stage, commit, dirty state, input and model hashes, case numbers, modes,
statuses, bounded errors, totals and reopened link counts. Require exit 0
and passed true in each lane, complete equal to support and positive,
clarified equal to ambiguous, abstained equal to negatives, zero extra links,
full and range byte checks, authorization checks and verified revocation.
A local pass does not authorize deployment.
"""


def require(test):
    if not test:
        raise ValueError("kit validation failed")


def checked(path, directory=False):
    path = Path(path).absolute()
    require(not path.drive.startswith("\\") and ".." not in path.parts)
    for p in (*reversed(path.parents), path):
        info = p.lstat()
        require(not stat.S_ISLNK(info.st_mode) and not getattr(info, "st_file_attributes", 0) &
                stat.FILE_ATTRIBUTE_REPARSE_POINT)
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return path


def digest(path):
    with checked(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def inventory(folder, suffix):
    files = {}
    for p in checked(folder, True).iterdir():
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_+.%~-]*\." + suffix, p.name))
        files[p.name] = digest(p)
    require(files and len({n.lower() for n in files}) == len(files))
    return files


def sums(files):
    return "".join(f"{files[k]}  {k}\n" for k in sorted(files)).encode("ascii")


def ingest_files(folder, lock):
    manifest = checked(folder / "SHA256SUMS").read_bytes()
    require(re.fullmatch(SHA, lock) and sha256(manifest).hexdigest() == lock)
    entries = {f"{sub}/{name}": pin for sub, ext in (("debs", "deb"), ("wheels", "whl"))
               for name, pin in inventory(folder / sub, ext).items()}
    # The lock binds byte order. Compare complete pairs with multiplicity.
    require(sorted(manifest.splitlines()) == sorted(sums(entries).splitlines()))
    return {"SHA256SUMS": lock, **entries}


def payload(wheels, models, base, reader, cache, lock):
    pins = inventory(wheels, "whl")
    require(sha256(sums(pins)).hexdigest() == WHEELS)
    require(digest(base) == BASE)
    for name, pin in MODELS.items():
        require(digest(models / name) == pin)
    result = {"deps/reader-base.zip": base, "reader.zip": checked(reader)}
    result.update({f"wheels/{n}": wheels / n for n in pins})
    result.update({f"models/{n}": models / n for n in MODELS})
    if lock is not None:
        result.update({f"ingest-cache/{n}": cache / n for n in ingest_files(cache, lock)})
    return result


def app(role=None):
    names = MODULES + ([ROLES[role]] if role else [])
    return {f"neat/{name}.py": digest(ROOT / "neat" / f"{name}.py") for name in names}


def check_reader(base, reader):
    with ZipFile(base) as old, ZipFile(reader) as new:
        expected = app()
        for name in old.namelist():
            if not name.startswith("neat/"):
                expected[name] = sha256(old.read(name)).hexdigest()
        require(sorted(new.namelist()) == sorted(expected))
        for name, pin in expected.items():
            require(sha256(new.read(name)).hexdigest() == pin)


def check_oci(path, ident):
    """Validate the single index -> manifest -> config path without extracting files."""
    sizes, small = {}, {}
    with tarfile.open(checked(path), "r|") as archive:
        for entry in archive:
            name = entry.name.removeprefix("./")
            if entry.isdir() and name in (".", "blobs", "blobs/sha256"):
                continue
            require(entry.isfile() and name not in sizes)
            require(name in ("index.json", "oci-layout") or re.fullmatch("blobs/sha256/" + SHA, name))
            sizes[name] = entry.size
            with archive.extractfile(entry) as stream:
                if entry.size <= 2**20:
                    small[name] = stream.read()
                    actual = sha256(small[name]).hexdigest()
                else:
                    actual = file_digest(stream, "sha256").hexdigest()
            if name.startswith("blobs/"):
                require(name == "blobs/sha256/" + actual)

    def blob(desc):
        require(re.fullmatch("sha256:" + SHA, desc["digest"]))
        key = "blobs/sha256/" + desc["digest"][7:]
        require(sizes[key] == desc["size"] > 0)
        return key

    image, = json.loads(small["index.json"])["manifests"]
    manifest = json.loads(small[blob(image)])
    require(manifest["layers"] and all(blob(layer) for layer in manifest["layers"]))
    config = blob(manifest["config"])
    require(config == "blobs/sha256/" + ident)
    data = json.loads(small[config])
    require(data["os"] == "linux" and data["architecture"] == "amd64")


def tree(folder, paths):
    """Only enumerate approved directories. Never descend into unknown entries."""
    children = {p.partition("/")[0] for p in paths}
    require({p.name for p in checked(folder, True).iterdir()} == children)
    for child in children:
        if child in paths:
            checked(folder / child)
        else:
            tree(folder / child, {p.split("/", 1)[1] for p in paths if p.startswith(child + "/")})


def encode(data):
    return (json.dumps(data, sort_keys=True, indent=2) + "\n").encode("ascii")


def metadata(info):
    return {"kit.json": encode(info), "README.md": README.encode("utf8"),
            "template/cases.json": encode(TEMPLATE), "example/cases.json": encode([])}


def verify(kit: Path) -> dict:
    kit = checked(kit, True)
    info = json.loads(checked(kit / "kit.json").read_bytes())
    require(set(info) == {"commit", "images", "ingest_lock"} and re.fullmatch("[0-9a-f]{40}", info["commit"]))
    images = info["images"]
    require(set(images) == set(ROLES) and len(set(images.values())) == 2)
    files = payload(kit / "wheels", kit / "models", kit / "deps/reader-base.zip",
                    kit / "reader.zip", kit / "ingest-cache", info["ingest_lock"])
    names = set(files) | metadata(info).keys() | {f"{role}.tar" for role in ROLES}
    tree(kit, names | {"SHA256SUMS"})
    for name, content in metadata(info).items():
        require((kit / name).read_bytes() == content)
    require((kit / "SHA256SUMS").read_bytes() == sums({p: digest(kit / p) for p in names}))
    check_reader(files["deps/reader-base.zip"], files["reader.zip"])
    for role, ident in images.items():
        require(re.fullmatch(SHA, ident))
        check_oci(kit / f"{role}.tar", ident)
    return info


def run(*args):
    return subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, text=True, check=True).stdout.strip()


def revision():
    require(not run("git", "status", "--porcelain", "--untracked-files=all"))
    run("git", "check-ignore", "-q", "--", "out/handoff-kit")
    commit = run("git", "rev-parse", "HEAD")
    require(re.fullmatch("[0-9a-f]{40}", commit))
    return commit


PROBE = """
from hashlib import file_digest
import json
from pathlib import Path
root = Path('/var/task')
def scan(name):
    result = {}
    for p in (root / name).iterdir():
        if p.is_symlink() or not p.is_file():
            raise ValueError()
        with p.open('rb') as stream:
            result[str(p.relative_to(root))] = file_digest(stream, 'sha256').hexdigest()
    return result
print(json.dumps(scan('neat') | (scan('models') if (root / 'models').exists() else {})))
"""


def inspect(role, image=None):
    image = image or f"localhost/neat-{role}:pilot1"
    ident, platform = run("podman", "image", "inspect", "--format",
                          "{{.Id}} {{.Os}}/{{.Architecture}}", image).split()
    ident = ident.removeprefix("sha256:")
    require(re.fullmatch(SHA, ident) and platform == "linux/amd64")
    expected = app(role)
    if role == "search":
        expected.update({f"models/{name}": pin for name, pin in MODELS.items()})
    observed = run("podman", "run", "--rm", "--network=none", "--pull=never", "--read-only",
                   "--cap-drop=all", "--security-opt=no-new-privileges", "--http-proxy=false",
                   "--entrypoint", "/usr/local/bin/python", ident, "-I", "-S", "-B", "-c", PROBE)
    require(json.loads(observed) == expected)
    return ident


def export(lock, stage=lambda name: None):
    stage("checkout")
    commit = revision()
    parent = checked(OUT, True) / "handoff-kit"
    parent.mkdir(mode=0o700, exist_ok=True)
    target = checked(parent, True) / commit
    require(not os.path.lexists(target))
    stage("payload")
    files = payload(OUT / "wheels5c", OUT / "models", OUT / "review-6801984/out/reader.zip",
                    OUT / "reader.zip", OUT / "ingest-cache", lock)
    stage("reader")
    check_reader(files["deps/reader-base.zip"], files["reader.zip"])
    images = {}
    for role in ROLES:
        stage(f"inspect_{role}")
        images[role] = inspect(role)
    info = dict(commit=commit, images=images, ingest_lock=lock)
    stage("copy")
    with TemporaryDirectory(dir=parent) as tmp:
        kit = Path(tmp)
        for name, path in files.items():
            (kit / name).parent.mkdir(mode=0o700, exist_ok=True, parents=True)
            shutil.copyfile(path, kit / name)
        for name, content in metadata(info).items():
            (kit / name).parent.mkdir(mode=0o700, exist_ok=True)
            (kit / name).write_bytes(content)
        for role, ident in info["images"].items():
            stage(f"save_{role}")
            run("podman", "save", "--format", "oci-archive", "--output", str(kit / f"{role}.tar"), ident)
        stage("checksums")
        names = set(files) | metadata(info).keys() | {f"{role}.tar" for role in ROLES}
        (kit / "SHA256SUMS").write_bytes(sums({p: digest(kit / p) for p in names}))
        stage("verify")
        require(verify(kit) == info)
        stage("finalize")
        require(revision() == commit and not os.path.lexists(target))
        kit.rename(target)
    return dict(info, status="exported", sums_sha256=digest(target / "SHA256SUMS"),
                ingest_cache="missing" if lock is None else "included")


class Options(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError("invalid arguments")


def main():
    cli = Options(description=__doc__, allow_abbrev=False)
    cli.add_argument("--ingest-lock", metavar="SHA256", help="approved hash of the ingest cache SHA256SUMS")
    failed = {"status": "failed", "error": "kit_export_failed", "stage": "arguments"}
    try:
        args = cli.parse_args()
        require(args.ingest_lock is None or re.fullmatch(SHA, args.ingest_lock))
        result = export(args.ingest_lock, lambda step: failed.update(stage=step))
    except Exception:
        print(json.dumps(failed))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
