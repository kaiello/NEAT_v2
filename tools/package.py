"""Build out/reader.zip for Lambda Python 3.12 x86_64 without importing the app."""
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).absolute().parents[1]
OUT = ROOT / "out"
LOCK = ROOT / "requirements-reader.txt"
MODULES = ("__init__", "core", "discovery", "facets", "intent", "nlp", "plan", "evidence",
           "query", "store", "connection", "graph", "handlers")
PACKAGES = {"boto3", "botocore", "jmespath", "neo4j", "python-dateutil",
            "pytz", "s3transfer", "six", "urllib3"}


def checked(path: Path) -> Path:
    if path.is_symlink() or path.is_junction():
        raise ValueError("linked packaging path")
    return path


def sources() -> dict[str, Path]:
    folder = checked(ROOT / "neat")
    files = {}
    for module in MODULES:
        path = checked(folder / f"{module}.py")
        if not path.is_file():
            raise ValueError(f"missing reader module {module}")
        files[f"neat/{module}.py"] = path
    return files


def dependencies(work: Path) -> dict[str, Path]:
    # Card 5c can reuse the exact v2 dependency payload without contacting
    # PyPI. Never copy earlier application modules into the new reader.
    if os.environ.get("NEAT_READER_BASE"):
        previous = checked(Path(os.environ["NEAT_READER_BASE"]))
        if hashlib.sha256(checked(LOCK).read_bytes()).hexdigest() != (
                "eae71d368e58ec248a24cdeaa46bb25ff6cfab102e55e2adfd45aac6eac8f1cd"):
            raise ValueError("reader requirements changed")
        with previous.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != (
                    "8262a997ef6bd84fe6c79e8a30975d846c72ebc186c590e50416be6755c74474"):
                raise ValueError("unknown reader archive")
            stream.seek(0)
            with ZipFile(stream) as bundle:
                return {name: Path(bundle.extract(name, work)) for name in bundle.namelist()
                        if not name.startswith("neat/")}

    # Accept only exact pins and hashes, never additional indexes or local paths.
    pins = {}
    lock = checked(LOCK).read_text(encoding="ascii")
    for line in lock.splitlines():
        if not line or line.startswith("#"):
            continue
        pin = re.fullmatch(r"([a-z0-9-]+)==([0-9.]+(?:post[0-9]+)?) --hash=sha256:[0-9a-f]{64}", line)
        if not pin or pin[1] in pins:
            raise ValueError("invalid reader pin")
        pins[pin[1]] = pin[2]
    if pins.keys() != PACKAGES:
        raise ValueError("unexpected reader dependencies")

    snapshot = work / LOCK.name
    snapshot.write_text(lock, encoding="ascii")
    target = work / "site"
    env = {key: os.environ[key] for key in ("SYSTEMROOT", "WINDIR") if key in os.environ}
    env.update(TMP=str(work), TEMP=str(work), TMPDIR=str(work), PIP_CONFIG_FILE=os.devnull)
    subprocess.run([
        sys.executable, "-I", "-B", "-m", "pip", "--isolated", "--no-input",
        "--disable-pip-version-check", "--no-cache-dir", "install", "--quiet",
        "--index-url", "https://pypi.org/simple", "--require-hashes", "--only-binary=:all:",
        "--implementation", "cp", "--python-version", "3.12", "--platform", "manylinux2014_x86_64",
        # Skip diagnostics against the host environment. Resolve all target dependencies.
        "--no-warn-conflicts", "--no-compile", "--target", str(target), "-r", str(snapshot),
    ], check=True, cwd=work, env=env)

    roots = (PACKAGES - {"python-dateutil", "six"}) | {"dateutil", "six.py"}
    for name, version in pins.items():
        metadata = f"{name.replace('-', '_')}-{version}.dist-info"
        wheel = checked(checked(target / metadata) / "WHEEL").read_text(encoding="utf-8")
        if not {"Root-Is-Purelib: true", "Tag: py3-none-any"}.issubset(wheel.splitlines()):
            raise ValueError(f"expected pure wheel for {name}")
        roots.add(metadata)

    files = {}
    for root in sorted(roots):
        todo = [target / root]
        while todo:
            path = checked(todo.pop())
            if path.is_dir():
                todo.extend(path.iterdir())
                continue
            if not path.is_file() or path.suffix in {".so", ".pyd", ".exe", ".pyc"}:
                raise ValueError("unexpected reader file")
            # pip's generated records include paths to host-specific scripts.
            if root.endswith(".dist-info") and path.name in {"RECORD", "INSTALLER", "REQUESTED"}:
                continue
            files[path.relative_to(target).as_posix()] = path
    return files


def archive(files: dict[str, Path], target: Path) -> str:
    with ZipFile(target, "x") as bundle:
        for name, path in sorted(files.items()):
            entry = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = (stat.S_IFREG | 0o644) << 16
            bundle.writestr(entry, checked(path).read_bytes(), ZIP_DEFLATED, compresslevel=9)
        if sum(entry.file_size for entry in bundle.infolist()) > 250 * 1024**2:
            raise ValueError("unpacked Lambda size exceeded")
    if target.stat().st_size > 50 * 1024**2:
        raise ValueError("direct-upload size exceeded")
    with target.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main() -> None:
    if sys.version_info[:2] != (3, 12) or len(sys.argv) != 1:
        raise SystemExit("Use Python 3.12 with tools/package.py and no arguments")
    checked(ROOT)
    checked(ROOT / "tools")
    checked(Path(__file__))
    files = sources()
    checked(OUT).mkdir(exist_ok=True)
    destination = checked(OUT / "reader.zip")
    with TemporaryDirectory(dir=OUT) as directory:
        work = Path(directory)
        files.update(dependencies(work))
        candidate = work / "reader.zip"
        digest = archive(files, candidate)
        candidate.replace(destination)
    print(f"{digest}  out/reader.zip")


if __name__ == "__main__":
    main()
