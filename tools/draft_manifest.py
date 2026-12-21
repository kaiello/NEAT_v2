"""R23/R26/R29. Draft a canonical manifest from local PDFs for operator review only.

Object versions belong to a disposable LocalStore. Replace those pins with
real immutable versions before use. Review inferred headings, table row
boundaries, OCR transcriptions, prose keys and references against the PDFs.
"""
import argparse
from collections import Counter
import os
from pathlib import Path
import re
import sys
from tempfile import gettempdir, TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from neat import core
from neat.extract import extract
from neat.store import LocalStore, MAX_BYTES


MARKER = re.compile(r"Page ([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)")
CAPTION = re.compile(r"(Figure|Image|Table) (.+?)( \(continued\))?: .+")

# A period can terminate a quantity or unit. Bare references such as
# "per Figure K9" use a code, unlike stock names such as "Image sensor 1".
PROSE = re.compile(
    r";|\bsee\s+(?:figure|image|table)\s+\w|\b(?:see|figure|image|table)\s+[a-z]*[0-9]"
    r"|^(?=.*\s)[^0-9]*[.!?]$", re.I)


def _text_key(line):
    """Use a short literal phrase before a clause boundary, never a generated label."""
    phrase = re.split(r"[;,:.]|\b(?:means?|indicates?|inside|outside|before|after|to|is|are)\b",
                      line, maxsplit=1, flags=re.I)[0]
    # Prefer the end of the phrase. Preserve adjacent words and their exact separators.
    tail = re.search(r"\b([a-z0-9]+(?:-[a-z0-9]+)*(?: [a-z0-9]+(?:-[a-z0-9]+)*)?)\s*$",
                     phrase)
    if not tail:
        tail = re.search(r"\b([A-Za-z0-9]+)\b", line)
    core.require(tail)
    return tail[1]


def _other_keys(line):
    """Offer short, exact spans, preferring pairs within a phrase."""
    words = list(re.finditer(r"\b[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*\b", line))
    glue = {"a", "an", "the", "of", "on", "in", "to", "with", "under", "and", "see"}
    for size in (2, 1, 3):
        for i in reversed(range(len(words) - size + 1)):
            span = words[i:i + size]
            if any(word[0].lower() in glue for word in span):
                continue
            key = line[span[0].start():span[-1].end()]
            if len(key) <= 80 and key == " ".join(word[0] for word in span):
                yield key


def _assign_keys(assets):
    # Reserve typed names and unique defaults before considering any fallback.
    counts = Counter(a["key"].lower() for a in assets)
    used = {a["key"].lower() for a in assets if a["kind"] != "text"}
    for asset in assets:
        if asset["kind"] != "text":
            continue
        key = asset["key"]
        if counts[key.lower()] > 1 or len(key) > 80:
            options = _other_keys(asset["parts"][0]["quote"])
            key = next((k for k in options if k.lower() not in counts and k.lower() not in used), key)
        core.require(key.lower() not in used and len(key) <= 80)
        asset["key"] = key
        used.add(key.lower())


def _inventory(pages, source):
    labels, assets, captions = [], [], {}
    for index, page in enumerate(pages):
        label = table = None
        for line in page["lines"]:
            marker = MARKER.fullmatch(line)
            if marker:
                core.require(label is None)
                label = marker[1]
                table = None
                continue
            core.require(len(line) <= 1024)
            part = dict(index=index, quote=line)
            caption = CAPTION.fullmatch(line)
            key, colon, body = line.partition(": ")
            if caption:
                title, key, continued = caption.groups()
                kind = title.lower()
                if continued:
                    core.require(key in captions and captions[key]["kind"] == kind)
                    asset = captions[key]
                    asset["parts"].append(part)
                else:
                    core.require(key not in captions)
                    asset = dict(kind=kind, key=key, parts=[part])
                    captions[key] = asset
                    assets.append(asset)
                table = asset if kind == "table" else None
            elif colon:
                table = None
                asset = dict(kind="definition", key=key, parts=[part])
                redirect = re.fullmatch(r"See (.+)\.", body)
                if redirect:
                    asset["see"] = redirect[1]
                assets.append(asset)
            elif table is not None and not PROSE.search(line):
                table["parts"].append(part)
            else:
                # Do not resume row inference below a prose instruction.
                table = None
                assets.append(dict(kind="text", key=_text_key(line), parts=[part]))
            core.require(len(assets) <= 128)
        labels.append(label)
    return dict(source=source, labels=labels, assets=assets)


def _references(documents):
    # A later document may bind an earlier prose citation. Never choose
    # arbitrarily between two destinations on a single text asset.
    assets = [a for name in sorted(documents) for a in documents[name]["assets"]]
    _assign_keys(assets)
    captions = [a for a in assets if a["kind"] in ("figure", "image", "table")]
    for asset in assets:
        if asset["kind"] != "text":
            continue
        quote = asset["parts"][0]["quote"]
        for target in captions:
            key = target["key"]
            if core.prose_citation(quote, key):
                core.require("see" not in asset and core.prose_citation(quote, key, target["kind"]))
                asset["see"] = key


def draft(scope, edition, originals):
    """Use {None: bytes} for one original or {slug: bytes} for a bundle."""
    core.require(core.matches(core.SLUG, scope) and core.matches(core.SLUG, edition))
    single = set(originals) == {None}
    core.require(single or (2 <= len(originals) <= 4
                             and all(core.matches(core.SLUG, name) for name in originals)))
    pages, documents = {}, {}
    with TemporaryDirectory() as tmp:
        store = LocalStore(tmp)
        for name, raw in originals.items():
            key = f"sources/{scope}/{edition}" + (".pdf" if single else f"/{name}.pdf")
            pin = store.put(key, raw)
            pages[name] = extract(store.get(pin))
            documents[name] = _inventory(pages[name], pin)
        _references(documents)
        body = documents[None] if single else dict(documents=documents)
        doc = dict(schema=1 if single else 2, scope=scope, edition=edition, **body)
        ref = store.put(f"manifests/{scope}/{edition}.json", core.canonical(doc))
        core.project(doc, pages[None] if single else pages, ref, scope)
        return doc


def destination(path):
    """Allow a new local file only in out/ or an external scratch directory."""
    path = Path(path).absolute()
    core.require(".." not in path.parts and not path.drive.startswith("\\"))
    core.require(all(":" not in part and not part.endswith((" ", ".")) for part in path.parts[1:]))
    core.require(not path.is_reserved() and ".git" not in (part.lower() for part in path.parts))
    for item in (path, *path.parents):
        core.require(not item.is_symlink() and not item.is_junction())
    resolved = path.resolve()
    temp = Path(gettempdir()).resolve()
    if resolved.is_relative_to(ROOT):
        core.require(resolved.parent.is_relative_to(ROOT / "out"))
    else:
        core.require(resolved.parent.is_relative_to(temp))
    for parent in resolved.parents:
        if parent in (ROOT, temp):
            break
        core.require(not (parent / ".git").exists())
    return resolved


def _read(path):
    path = Path(path)
    core.require(not path.drive.startswith("\\") and not path.is_symlink() and path.is_file())
    with path.open("rb") as stream:
        return stream.read(MAX_BYTES + 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", required=True)
    parser.add_argument("--edition", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--pdf", type=Path)
    group.add_argument("--doc", action="append", metavar="SLUG=PATH")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        path = destination(args.out)
        core.require(not path.exists())
        files = {None: args.pdf} if args.pdf else {}
        if args.doc:
            core.require(2 <= len(args.doc) <= 4)
            for spec in args.doc:
                name, sep, pdf = spec.partition("=")
                core.require(sep and pdf and core.matches(core.SLUG, name) and name not in files)
                files[name] = pdf
        doc = draft(args.scope, args.edition, {name: _read(pdf) for name, pdf in files.items()})
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with open(destination(path), "xb", opener=lambda file, flags: os.open(file, flags, 0o600)) as output:
            output.write(core.canonical(doc))
    except (ValueError, OSError):
        print("Draft rejected. Check PDF inventory, references and unused output path.", file=sys.stderr)
        return 2
    print("Validated draft only. Review the extraction and replace all temporary source pins.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
