"""Card 8A. Offline inventory, original-page review and synthetic checks."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from neat import core
from neat.core import require


def _read(path: Path, limit: int) -> bytes:
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= limit)
    with path.open("rb") as stream:
        data = stream.read(limit+1)
    require(0 < len(data) <= limit)
    return data


def _write(path: Path, data: bytes) -> None:
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(data)


def _arguments():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    commands = parser.add_subparsers(required=True, dest="command")
    for command in ("inventory", "preview", "fixture", "synthetic", "reader", "public", "portable"):
        p = commands.add_parser(command, allow_abbrev=False)
        if command in ("inventory", "preview", "fixture"):
            p.add_argument("--output", required=True, type=Path)
        if command in ("inventory", "preview"):
            p.add_argument("--pdf", required=True, type=Path)
        if command == "inventory":
            for field in ("sha256", "scope", "edition", "document", "version"):
                p.add_argument("--"+field, required=True)
            p.add_argument("--pages", type=int, nargs="+")
        if command == "fixture":
            p.add_argument("--edition", default="r1", choices=("r1", "r2"))
        if command == "preview":
            p.add_argument("--manifest", type=Path, required=True)
            p.add_argument("--pin", required=True)
            p.add_argument("--asset", required=True)
            p.add_argument("--review", type=Path)
            p.add_argument("--review-pin")
        if command == "reader":
            p.add_argument("--model-dir", type=Path, required=True)
        if command == "public":
            p.add_argument("--graph", action="store_true")
            p.add_argument("--originals", type=Path, required=True)
    return parser.parse_args()


def _offline(args) -> dict:
    from .geometry import MAX_BYTES
    from .inventory import inventory
    from .preview import preview, review

    if args.command == "fixture":
        from tests.card8a_fixture import fixture
        raw = fixture(args.edition)
        _write(args.output, raw)
        return dict(sha256=sha256(raw).hexdigest(), size=len(raw))
    raw = _read(args.pdf, MAX_BYTES)
    if args.command == "inventory":
        require(sha256(raw).hexdigest() == args.sha256)
        doc = inventory(raw, args.scope, args.edition, args.document, args.version, args.pages)
        body = core.canonical(doc)
        require(len(body) <= 32*1024*1024)
        _write(args.output, body)
        return dict(pin=sha256(body).hexdigest(), pages=len(doc["pages"]), assets=len(doc["assets"]))
    payload = _read(args.manifest, 32*1024*1024)
    require(sha256(payload).hexdigest() == args.pin)
    doc = core.decode(payload)
    require((args.review is None) == (args.review_pin is None))
    approved = None
    if args.review is not None:
        raw_review = _read(args.review, 65536)
        require(sha256(raw_review).hexdigest() == args.review_pin)
        decision = core.decode(raw_review)
        core.shape(decision, "schema manifest ids")
        require(decision["schema"] == "review8a/v1" and decision["manifest"] == args.pin)
        approved = review(doc, args.pin, decision["ids"])
    result = preview(raw, doc, args.pin, args.asset, approved)
    _write(args.output, result.png)
    return dict(mode=result.mode, sha256=result.sha256, size=len(result.png))


def _comparison(args) -> tuple[dict, int]:
    from .geometry import MAX_BYTES
    from .inventory import inventory
    from .metrics import measure, score
    from time import perf_counter
    rows, inputs = {}, []
    for edition, synthetic_count in (("r1", 9), ("r2", 10)):
        if args.command == "synthetic":
            from tests.card8a_fixture import fixture, gold
            from tools.cloud_evidence import observe
            pages = list(range(1, synthetic_count+1))
            raw = fixture(edition)
            rows[edition] = measure(raw, "pavilion", edition, "manual", pages,
                                    gold(edition), page_count=synthetic_count)
            rows[edition]["input"] = observe("pavilion/manual", edition, raw)
        else:
            from tests.card8a_public import PUBLIC
            item = PUBLIC[edition]
            raw = _read(args.originals / (edition+".pdf"), MAX_BYTES)
            digest = sha256(raw).hexdigest()
            require(len(raw) == item["size"] and digest == item["sha256"])
            start = perf_counter()
            m = inventory(raw, "public", edition, "handbook", digest, item["pages"].copy())
            elapsed = round((perf_counter()-start)*1000)
            require(m["page_count"] == item["page_count"])
            rows[edition] = dict(score(raw, m, item["gold"], pages=item["pages"],
                                       page_count=item["page_count"]), inventory_ms=elapsed)
            if args.graph:
                inputs.append((raw, m, sha256(core.canonical(m)).hexdigest()))
    complete = all(row["complete"] is True for row in rows.values())
    report = dict(editions=rows, complete=complete)
    if inputs and complete:
        from .projection import rehearse
        report["graph"] = rehearse(inputs)
    return report, 0 if complete else 1


def main() -> int:
    # Keep library diagnostics, filenames and extracted content off stdout and stderr.
    args = _arguments()
    with os.fdopen(os.dup(1), "w") as out, open(os.devnull, "w") as sink:
        os.dup2(sink.fileno(), 1)
        os.dup2(sink.fileno(), 2)
        try:
            code = 0
            if args.command in ("synthetic", "public"):
                report, code = _comparison(args)
            elif args.command == "portable":
                from .portable import smoke
                report = smoke()
            elif args.command == "reader":
                from .guard import smoke
                report = smoke(args.model_dir)
            else:
                report = _offline(args)
        except Exception:
            code, report = 2, {"error": "blocked"}
        print(json.dumps(dict(report, command=args.command), sort_keys=True), file=out)
    return code


if __name__ == "__main__":
    sys.exit(main())
