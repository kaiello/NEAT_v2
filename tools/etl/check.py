"""R70. Run only the cheap PR13 checks with the local Python standard library."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


OFFLINE = (
    "tools.etl.test_source_blocks", "tools.etl.test_skills", "tools.etl.test_embeddings", "tools.etl.test_runtime",
    "tools.etl.hybrid.test_volumes", "tools.etl.hybrid.test_import", "tools.etl.hybrid.test_search", "tools.etl.hybrid.test_mixed",
    "tools.etl.hybrid.test_r70", "tools.etl.hybrid.test_standalone", "tools.etl.hybrid.test_visual",
)


def environment(scratch: Path) -> dict[str, str]:
    keep = ("PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT", "SYSTEMDRIVE")
    child = {key: os.environ[key] for key in keep if key in os.environ}
    for key in ("TMP", "TEMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA"):
        child[key] = str(scratch)
    return dict(child, AWS_EC2_METADATA_DISABLED="true", HF_HUB_OFFLINE="1", PIP_NO_INDEX="1")


def prepare_collection() -> None:
    """Opted-in native tests share one interpreter across PDF and E5 modules."""
    if sys.platform == "win32" and os.environ.get("NEAT_RANK_TEST") == "1":
        from . import embeddings
        embeddings.runtime()


def main() -> int:
    root = Path(__file__).resolve().parents[2]
    flags = ["-O"] if not __debug__ else []
    with TemporaryDirectory() as folder:
        return subprocess.call([sys.executable, "-B", "-S", *flags, "-m", "unittest", *OFFLINE],
                               cwd=root, env=environment(Path(folder)))


if __name__ == "__main__":
    raise SystemExit(main())
