"""R12/R22. Offline E5 passage vectors for candidate discovery only."""
from functools import lru_cache
from hashlib import sha256
from itertools import batched
import math
from pathlib import Path

from neat import core, rank
from neat.core import require


def profile() -> dict:
    return dict(model="intfloat/e5-small-v2", revision=rank.REVISION, dimensions=384,
                files={k: digest for k, (_, _, digest) in rank.FILES.items()},
                prefix="passage: ", pooling="masked-mean-l2", max_tokens=512)


def _anchors(lines: list[str]) -> list[dict]:
    require(type(lines) is list and 1 <= len(lines) <= 128)
    require(all(type(t) is str and t.strip() for t in lines) and sum(map(len, lines)) <= 64000)
    return [dict(line=i, sha256=sha256(t.encode()).hexdigest()) for i, t in enumerate(lines, 1)]


def validate(lines: list[str], result: dict) -> None:
    anchors = _anchors(lines)
    core.shape(result, "profile rows")
    require(core.canonical(result["profile"]) == core.canonical(profile()))
    require(type(result["rows"]) is list and len(result["rows"]) == len(lines))
    for anchor, row in zip(anchors, result["rows"], strict=True):
        core.shape(row, "line sha256 vector")
        require(type(row["line"]) is int and all(row[k] == v for k, v in anchor.items()))
        v = row["vector"]
        require(type(v) is list and len(v) == 384 and all(type(x) is float and math.isfinite(x) for x in v))
        require(abs(math.hypot(*v) - 1) < 1e-5)


def runtime():
    """Load the native runtime before PyArrow in a mixed E5/PDF process."""
    import onnxruntime
    return onnxruntime


def initialize() -> None:
    """Open the pinned, reusable CPU session before importing a graph driver."""
    _load(rank.model_dir())


@lru_cache(maxsize=1)
def _load(folder: Path):
    config = rank._read(folder / "tokenizer.json")
    model = rank._read(folder / "model.onnx")
    ort = runtime()
    from tokenizers import Tokenizer

    tokenizer = Tokenizer.from_str(config.decode())
    tokenizer.no_truncation()
    tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = opts.inter_op_num_threads = 1
    session = ort.InferenceSession(model, sess_options=opts,
                                   providers=["CPUExecutionProvider"])
    return tokenizer, session


def _encode(lines: list[str], prefix: str) -> list[dict]:
    rows = _anchors(lines)
    tokenizer, session = _load(rank.model_dir())
    import numpy as np

    # neat.rank exposes similarity scores only. Retain the same CPU pooling
    # here for vector export and reject a truncated passage.
    config = profile()
    for batch in batched(rows, 8):
        tokens = tokenizer.encode_batch([prefix + lines[r["line"] - 1] for r in batch])
        require(all(0 < len(t.ids) <= config["max_tokens"] for t in tokens))
        mask = np.asarray([t.attention_mask for t in tokens], dtype=np.int64)
        feeds = dict(input_ids=np.asarray([t.ids for t in tokens], dtype=np.int64),
                     attention_mask=mask, token_type_ids=np.zeros_like(mask))
        hidden = session.run(None, {n.name: feeds[n.name] for n in session.get_inputs()})[0]
        require(hidden.shape == (*mask.shape, 384) and mask.any(axis=1).all())
        weights = mask.astype(np.float32)
        pooled = (hidden * weights[:, :, None]).sum(axis=1) / weights.sum(axis=1, keepdims=True)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        require(np.isfinite(norms).all() and (norms > 0).all())
        for row, vector in zip(batch, pooled / norms, strict=True):
            row["vector"] = vector.tolist()
    return rows


def query_vector(question: str) -> list[float]:
    """Use the same verified E5 session and pooling, with the query prefix."""
    return _encode([question], "query: ")[0]["vector"]


def encode(lines: list[str]) -> dict:
    config = profile()
    result = dict(profile=config, rows=_encode(lines, config["prefix"]))
    validate(lines, result)
    return result


def suggest(entries: dict, passages: dict) -> None:
    """One other-asset neighbor per eligible evidence line, for review only."""
    import numpy as np

    ids = sorted(passages)
    vectors = np.asarray([passages[key] for key in ids], dtype=np.float64)
    for key, vector in zip(ids, vectors, strict=True):
        scores = vectors @ vector
        options = [(round(float(score), 6), target) for target, score in zip(ids, scores, strict=True)
                   if score >= .8 and entries[key]["asset"] != entries[target]["asset"]]
        if options:
            score, target = max(options)
            entries[key]["candidate"] = dict(evidence=target, cosine=score)
