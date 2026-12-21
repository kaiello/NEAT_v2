"""Optional local CPU ranking of already-authorized candidates. No answer generation."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

# intfloat/e5-small-v2 (MIT). Pin both the tokenizer and ONNX encoder.
REVISION = "ffb93f3bd4047442299a41ebb6fa998a38507c52"
BASE = f"https://huggingface.co/intfloat/e5-small-v2/resolve/{REVISION}/"
FILES = {
    "tokenizer.json": ("tokenizer.json", 711396,
                       "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"),
    "model.onnx": ("onnx/model.onnx", 133093468,
                   "4b8205be2a3c5fc53c6534d76a2012064f7309c162b806f2889c6ec8ec4fdcba"),
}


def _verified(stream, name: str) -> bytes:
    _, size, expected = FILES[name]
    raw = stream.read(size + 1)
    if len(raw) != size or sha256(raw).hexdigest() != expected:
        raise ValueError("E5 asset differs from pin")
    return raw


def _read(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing or linked E5 asset")
    with path.open("rb") as stream:
        return _verified(stream, path.name)


def prepare(folder: Path = Path("out/models")) -> None:
    """The only network-capable operation. Never overwrite an existing cache file."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, (remote, _, _) in FILES.items():
        path = folder / name
        if not path.exists() and not path.is_symlink():
            with urlopen(BASE + remote, timeout=120) as response:
                raw = _verified(response, name)
            temp = NamedTemporaryFile(dir=folder, delete=False)
            try:
                with temp:
                    temp.write(raw)
                try:
                    os.link(temp.name, path)
                except FileExistsError:
                    pass  # Verify the concurrent winner below.
            finally:
                Path(temp.name).unlink(missing_ok=True)
        _read(path)


def _runner(tokenizer_bytes: bytes, model_bytes: bytes):
    """Build one CPU session and reuse passage batches only within this instance."""
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_str(tokenizer_bytes.decode("utf-8"))
    tokenizer.enable_truncation(max_length=512)
    tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    session = ort.InferenceSession(model_bytes, sess_options=options, providers=["CPUExecutionProvider"])
    names = {node.name for node in session.get_inputs()}

    def encode(batch):
        tokens = tokenizer.encode_batch(batch)
        mask = np.asarray([item.attention_mask for item in tokens], dtype=np.int64)
        inputs = {"input_ids": np.asarray([item.ids for item in tokens], dtype=np.int64),
                  "attention_mask": mask}
        if "token_type_ids" in names:
            inputs["token_type_ids"] = np.zeros_like(mask)
        hidden = session.run(None, inputs)[0]
        if hidden.shape != (*mask.shape, 384) or not mask.any(axis=1).all():
            raise ValueError("unexpected E5 output")
        # Mean-pool real tokens, excluding padding. Unit vectors turn dot products into cosines.
        weights = mask.astype(np.float32)
        pooled = (hidden * weights[:, :, None]).sum(axis=1) / weights.sum(axis=1, keepdims=True)
        lengths = np.linalg.norm(pooled, axis=1, keepdims=True)
        if not np.isfinite(lengths).all() or (lengths <= 0).any():
            raise ValueError("invalid E5 embedding")
        return pooled / lengths

    # One complete 128-asset inventory fits in sixteen batches. Keys include
    # every prefixed passage in order. Never cache a question, score or grant.
    @lru_cache(maxsize=16)
    def passages(batch):
        return encode(list(batch))

    def score(texts):
        query = encode(texts[:1])[0]
        scores = []
        for start in range(1, len(texts), 8):
            batch = tuple(texts[start:start + 8])
            values = passages(batch) @ query
            if values.shape != (len(batch),) or not np.isfinite(values).all():
                raise ValueError("invalid E5 scores")
            scores.extend(np.clip(values, -1, 1).tolist())
        return scores

    return score


def _texts(question: str, quotes: list[str]) -> list[str]:
    if not isinstance(quotes, list) or any(not isinstance(s, str) or not s.strip()
                                           for s in [question, *quotes]):
        raise ValueError("ranking requires nonempty text")
    return ["query: " + question, *("passage: " + quote for quote in quotes)]


def model_dir() -> Path:
    """Local read location only. Explicit setup never downloads to this override."""
    return Path(os.environ.get("NEAT_MODEL_DIR") or "out/models")


def scorer(folder: Path | None = None):
    """Verify the pinned pair once. Call only on freshly authorized passages."""
    if sys.platform == "win32" and "docling_parse" in sys.modules and "onnxruntime" not in sys.modules:
        raise RuntimeError("initialize the reusable E5 scorer before Docling on Windows")
    if folder is None:
        folder = model_dir()
    run = _runner(_read(folder / "tokenizer.json"), _read(folder / "model.onnx"))

    def score(question: str, quotes: list[str]) -> list[float]:
        texts = _texts(question, quotes)
        return run(texts) if quotes else []

    return score


def _score(texts: list[str], tokenizer_bytes: bytes, model_bytes: bytes, folder: Path) -> list[float]:
    # On Windows, loading Docling first can prevent ONNX's native DLL from
    # initializing. Use a fresh interpreter without changing global DLL paths.
    if sys.platform == "win32" and "docling_parse" in sys.modules and "onnxruntime" not in sys.modules:
        del model_bytes, tokenizer_bytes
        child = subprocess.run(
            [sys.executable, "-B", __file__, "_score"],
            input=json.dumps([texts, str(folder)]).encode(), stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=120, check=True,
        )
        return json.loads(child.stdout)

    return _runner(tokenizer_bytes, model_bytes)(texts)


def rank(question: str, quotes: list[str], folder: Path) -> list[float]:
    """One-shot scoring, including in a Docling-first Windows process."""
    texts = _texts(question, quotes)
    return _verified_scores(texts, folder) if quotes else []


def _verified_scores(texts: list[str], folder: Path) -> list[float]:
    # Verify in the loading process and pass exactly these bytes to both loaders.
    return _score(texts, _read(folder / "tokenizer.json"), _read(folder / "model.onnx"), folder)


if __name__ == "__main__":
    if sys.argv[1:] == ["_score"]:
        # Private Windows child entry. Candidate text stays off the command line.
        rows, directory = json.load(sys.stdin.buffer)
        print(json.dumps(_verified_scores(rows, Path(directory)), allow_nan=False))
        raise SystemExit(0)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["prepare"])
    cli.parse_args()
    try:
        prepare()
    except (OSError, ValueError):
        raise SystemExit("E5 setup failed. Check the download and cache pins.") from None
    print(f"Verified intfloat/e5-small-v2 at {REVISION}")
