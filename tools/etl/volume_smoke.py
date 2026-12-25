"""R70/R71. Disposable synthetic parser and optional native graph, no external input."""
import argparse
from functools import partial
from hashlib import sha256
from io import BytesIO
from tempfile import TemporaryDirectory
from time import perf_counter

from neat.core import canonical, require
from . import capacity, volumes
from .pipeline import Objects, processes


def _fixture(store: Objects, count: int) -> tuple[bytes, list]:
    from reportlab.pdfgen.canvas import Canvas

    docs, probes = {}, []
    for i in range(1, 6):
        name, transcript = f"book{i}", sha256()
        buf, assets = BytesIO(), []
        canvas = Canvas(buf, pagesize=(240, 132), invariant=1, pageCompression=1)
        for page in range(1, count+1):
            label, key = str(page), f"L{i}{page:03}"
            quote = f"{key}: Blue sample strip."
            canvas.setFont("Helvetica", 11)
            canvas.drawString(16, 105, "Page " + label)
            canvas.drawString(16, 62, quote)
            canvas.showPage()
            transcript.update(canonical([page, label, "native", ["Page " + label, quote]]) + b"\n")
            part = dict(page=page, line=2, label=label, method="native", quote=quote,
                        role="passage", occurrence=None, region=None)
            assets.append(dict(key=key, kind="definition", parts=[part]))
            if (i, page) in ((1, 1), (5, count)):
                probes.append((key, name, page, quote))
        canvas.save()
        raw = buf.getvalue()
        source = store.put(f"sources/strips/r1/{name}.pdf", raw, version="printing-1")
        docs[name] = dict(source=source, assets=assets, pages=count, size=len(raw), transcript=transcript.hexdigest())
    return canonical(dict(schema="qualified/v3", scope="strips", edition="r1", documents=docs, links=[])), probes


def _original(store: Objects, ref: dict) -> tuple[dict, bytes]:
    return ref, store.get(ref)


def _stage(store: Objects, raw: bytes, approved: str) -> dict:
    return volumes.stage(store, raw, approved, partial(_original, store))


def trial(full: bool, native: bool) -> dict:
    count = 400 if full else 17
    with TemporaryDirectory() as folder:
        store = Objects(folder)
        raw, probes = _fixture(store, count)
        digest = sha256(raw).hexdigest()
        start = perf_counter()
        with processes(1) as pool:  # Keep the PDF parser out of the E5 process.
            seal = pool.submit(_stage, store, raw, digest).result()
        staged = perf_counter()
        original = partial(_original, store)
        require(volumes.stage(store, raw, digest, original, replay=True) == seal)
        reviewed = perf_counter()
        parent, child = capacity._peaks()
        result = dict(synthetic=True, documents=5, pages=5*count, windows=5*((count+15)//16),
                      manifest_bytes=len(raw), seal_bytes=len(store.get(seal)), seal_sha256=seal["sha256"],
                      stage_s=round(staged-start, 3), pages_per_s=round(5*count/(staged-start), 2),
                      replay_s=round(reviewed-staged, 3), reviewer_peak_kib=parent, parser_peak_kib=child)
        if native:
            from tools.indexed import __main__ as cli
            from . import volume_probe
            with cli.launcher(True) as graph:
                result["native"] = volume_probe.run(graph, store, raw, digest, seal, original, probes)
            result.update(graph_s=round(perf_counter()-reviewed, 3), process_peak_kib=capacity._peaks()[0])
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--full", action="store_true", help="five synthetic 400-page originals")
    parser.add_argument("--native", action="store_true", help="also run disposable Linux Neo4j and E5")
    print(canonical(trial(**vars(parser.parse_args()))).decode())
