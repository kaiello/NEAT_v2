"""R68–R71. Check the repository engineering index and render its human views offline."""
import argparse
from functools import cache
from graphlib import TopologicalSorter
import os
from pathlib import Path
import posixpath
import re
import subprocess
import sys
import tomllib


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs/engineering.toml"
BOARD = ROOT / "docs/board.md"
REVIEWED = "a753baa77ce398439220dfde581f9cf37294eeae"
FIRST_CLOUD = "61875dfa088b2f8185942e4779b1b1c7a7bf99e6"
# First integrated verifier with the restored source bytes and strict evidence checks.
CORRECTED_RUNTIME = "73cb8a07d08669e60afe29ed533e3d469fff11b4"
# Each record has a path. Singular relations point to the named table.
FIELDS = {
    "goal": "", "requirement": "goal", "card": "requirements title status needs gates",
    "component": "card", "test": "component", "result": "test release status",
    "release": "status", "experiment": "result status", "decision": "result status",
}
MANY = {"requirements": "requirement", "needs": "card", "gates": "release"}
BUILT = ("implemented", "experimental")
COLUMNS = ("review", "proposed", "deferred", *BUILT)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_ALLOW_PROTOCOL="")
    return subprocess.check_output(["git", *args], cwd=ROOT, env=env).decode("utf-8")


@cache
def git_files(*args):
    return set(git(*args).splitlines())


@cache
def document(name):
    return (ROOT / name).read_text(encoding="utf-8")


@cache
def prose(text):
    """Exclude fenced examples from both ends of local Markdown links."""
    lines = []
    fence = ""
    for line in text.splitlines():
        marker = re.match(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker and (marker[1][0] == "~" or "`" not in marker[2]):
            fence = marker[1]
        else:
            lines.append(line)
    return "\n".join(lines)


def reference(target, source=""):
    """Only canonical tracked files. Resolve relative Markdown links inside the checkout."""
    name, sep, fragment = target.partition("#")
    if source:
        name = posixpath.normpath(posixpath.join(posixpath.dirname(source), name)) if name else source
    path = ROOT / name
    require(name in git_files("ls-files") and path.resolve() == path and path.is_file(),
            f"{source or 'manifest'}: invalid repository file {target}")
    if sep:
        headings = re.findall(r"^#{1,6} (.+)$", prose(document(name)), re.M) if name.endswith(".md") else []
        require(fragment and any(re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") == fragment
                                 for h in headings), f"{source or 'manifest'}: missing heading {target}")
    return name


def check_docs():
    for name in sorted(git_files("ls-files", "*.md")):
        reference(name)
        # Repository convention: inline links outside fenced examples.
        for target in re.findall(r"\]\(([^)\n]*)\)", prose(document(name))):
            if not target.startswith(("https://", "http://")):
                reference(target, name)


def rows(data):
    require(set(data) == {"version", "adoption", *FIELDS} and type(data["version"]) is int
            and data["version"] == 1, "expected engineering manifest v1")
    used = set()
    for kind, fields in FIELDS.items():
        table = data[kind]
        require(isinstance(table, dict) and table, f"empty or malformed {kind}")
        for key, row in table.items():
            require(re.fullmatch("[A-Za-z][A-Za-z0-9-]*", key) and key not in used, f"invalid or duplicate ID {key}")
            used.add(key)
            expected = {"path", *fields.split()}
            require(isinstance(row, dict), f"{key}: expected a record")
            if kind == "result" and row.get("status") != "pending":
                expected.add("commit")
            require(set(row) == expected, f"{key}: expected fields {sorted(expected)}")
            for field, value in row.items():
                if field in MANY:
                    require(isinstance(value, list) and all(isinstance(v, str) for v in value)
                            and len(set(value)) == len(value), f"{key}: invalid {field}")
                else:
                    require(isinstance(value, str) and value.strip(), f"{key}: invalid {field}")
            yield kind, key, row


def check_result(data, key, result):
    require(result["status"] in ("pass", "missed", "error", "pending"), f"{key}: invalid outcome")
    if result["status"] == "pending":
        return
    sha = result["commit"]
    require(sha in git_files("rev-list", "HEAD"), f"{key}: unknown revision, use a full checkout")
    test = data["test"][result["test"]]
    files = git_files("ls-tree", "-r", "--name-only", sha)
    for item in (test, data["component"][test["component"]]):
        require(item["path"] in files, f"{key}: {item['path']} absent at {sha}")


@cache
def reviewed_manifest(revision):
    return tomllib.loads(git("show", f"{revision}:docs/engineering.toml"))


def check_history(data, revision):
    """Keep every measurement and its source bindings. New runs need new IDs."""
    reviewed = reviewed_manifest(revision)
    for key, result in reviewed["result"].items():
        if result["status"] == "pending":
            continue
        test = result["test"]
        component = reviewed["test"][test]["component"]
        for table, name in (("result", key), ("test", test), ("component", component)):
            require(data[table].get(name) == reviewed[table][name],
                    f"{key}: preserve historical {table} {name}")


def check_cloud(results):
    # These outcomes were measured after the first candidate's own manifest froze.
    for key, status in (("CloudA", "error"), ("Review12", "missed"), ("CI12", "pass")):
        require(results.get(key) == dict(test="CloudChecks", release="Cloud", status=status,
                                         commit=FIRST_CLOUD, path="docs/cloud.md#cloud-a"),
                f"{key}: preserve the first Cloud attempt")

    passes = set()
    for key in ("CorrectedPDF", "CorrectedA", "CorrectedB", "CorrectedReview", "CorrectedCI"):
        row = results.get(key)
        test = "Digests" if key == "CorrectedPDF" else "CloudChecks"
        require(row and row["test"] == test and row["release"] == "CorrectedCloud",
                f"{key}: missing or misdirected Cloud result")
        if row["status"] == "pass":
            passes.add(row["commit"])
    require(len(passes) <= 1, "corrected Cloud passes must share one revision")
    for sha in passes:
        require(CORRECTED_RUNTIME in git_files("rev-list", sha),
                "corrected Cloud passes need the corrected runtime")


def check_milestones(data):
    """Only the designated candidate and release can establish adoption."""
    cards, pin = data["card"], data["adoption"]
    milestones = {"LegacyMigration", "LegacyParity", "C16B", "Review16", "C9"}
    built = {k for k in milestones if cards[k]["status"] in BUILT}
    require(isinstance(pin, dict) and (pin or not built), "missing adoption designation")
    if not pin:
        return
    require(set(pin) == {"commit", "release"} and pin["release"] in cards["C17"]["gates"]
            and data["release"][pin["release"]]["status"] == "checked", "expected checked C17 gate")
    accepted = set()
    for result in data["result"].values():
        if result["release"] == pin["release"]:
            test = data["test"][result["test"]]
            owner = data["component"][test["component"]]["card"]
            require(owner in milestones and result["commit"] == pin["commit"], "mixed adoption evidence")
            accepted.add(owner)
    for key in built:
        require(cards[key]["status"] == "implemented" and key in accepted, f"{key}: missing acceptance")


def validate(data):
    records = list(rows(data))
    linked = set()
    numbers = set()
    for kind, key, row in records:
        name = reference(row["path"])
        if kind in ("test", "component"):
            roots = ("tests/", "tools/") if kind == "test" else ("neat/", "tools/")
            require(name.startswith(roots) and row["path"].endswith(".py"), f"{key}: expected {kind} source")
        else:
            require(name.endswith(".md"), f"{key}: expected documentation")
        for field, value in row.items():
            if field in MANY or field in FIELDS:
                target = MANY.get(field, field)
                for ref in value if field in MANY else [value]:
                    require(ref in data[target], f"{key}: {ref} is not a {target}")
                    linked.add(ref)
        if kind == "requirement":
            match = re.fullmatch(r"R(\d{2})(?:-R(\d{2}))?", key)
            require(match, f"{key}: invalid range")
            start, end = int(match[1]), int(match[2] or match[1])
            require(start <= end, f"{key}: reversed range")
            for n in range(start, end + 1):
                require(n not in numbers and re.search(rf"\bR{n:02}\b", document(name)),
                        f"{key}: duplicate or undocumented R{n:02}")
                numbers.add(n)
        if kind == "card":
            require(row["requirements"] and row["status"] in COLUMNS
                    and re.fullmatch(r"[A-Za-z0-9 .-]+", row["title"]), f"{key}: invalid card")
        if kind in ("experiment", "decision"):
            require(row["status"] in COLUMNS and row["status"] != "review", f"{key}: invalid status")
            if row["status"] == "implemented":
                require(data["result"][row["result"]]["status"] == "pass", f"{key}: missing evidence")
    require(numbers == set(range(1, 72)), "expected R01 through R71")
    cards = data["card"]
    require("PR13" in cards and "PR12" in cards["PR13"]["needs"]
            and "CorrectedCloud" in cards["PR13"]["gates"]
            and cards["PR12"]["status"] in ("review", "implemented"),
            "PR13 requires completed PR12 and corrected Cloud verification")
    require("C14" in cards and {"C14A", "C14B"} <= set(cards["C14"]["needs"])
            and {"ReaderChecks14", "RegistryChecks14", "ReaderReview14", "RegistryReview14"}
            <= set(cards["C14"]["gates"]), "C14 requires both components and independent reviews")
    require("Adopt14" in cards and "C14" in cards["Adopt14"]["needs"]
            and {"Synthetic14", "Review14", "NativeReview14"} <= set(cards["Adopt14"]["gates"]),
            "Adoption requires integrated checks and independent Cloud and Windows review")
    for key, needs in (("Corpus", {"PR13", "Adopt14"}), ("NLQ", {"Corpus"}),
                       ("C16", {"NLQ"}), ("LegacyPilot", {"C16", "LegacyMap", "LegacyScope"}),
                       ("LegacyMigration", {"LegacyPilot"}), ("LegacyParity", {"LegacyMigration"}),
                       ("C16B", {"LegacyMigration"}), ("Review16", {"LegacyMigration", "LegacyParity", "C16B"}),
                       ("C9", {"C8A", "NLQ", "C16", "Review16"}),
                       ("C17", {"LegacyMigration", "LegacyParity", "C16B", "Review16", "C9"})):
        require(key in cards and needs <= set(cards[key]["needs"]), f"{key}: missing roadmap prerequisites")
    require({"MatrixSynthetic", "MatrixAcceptance"} <= set(cards["C17"]["gates"]),
            "C17 requires synthetic and independent matrix acceptance")
    owners = {c["card"] for c in data["component"].values()}
    for kind, key, row in records:
        if kind == "card":
            require((key in owners) == (row["status"] in (*BUILT, "review")), f"{key}: component mismatch")
        elif kind == "result":
            check_result(data, key, row)
        elif kind not in ("experiment", "decision"):
            require(key in linked, f"{key}: orphan {kind}")
    results = data["result"]
    check_history(data, REVIEWED)
    check_history(data, FIRST_CLOUD)
    check_cloud(results)
    if cards["PR12"]["status"] == "implemented":
        require(data["release"]["CorrectedCloud"]["status"] == "checked",
                "PR12: missing corrected Cloud acceptance")
    for key, release in data["release"].items():
        outcomes = {r["status"] for r in results.values() if r["release"] == key}
        require(outcomes, f"{key}: no gate evidence")
        state = ("blocked" if outcomes & {"missed", "error"} else
                 "pending" if "pending" in outcomes else "checked")
        require(release["status"] == state, f"{key}: expected {state}")

    # Include dependencies through gates. A review cannot be its own prerequisite.
    graph = TopologicalSorter()
    for key, card in cards.items():
        graph.add(key, *card["needs"], *card["gates"])
        if card["status"] in BUILT:
            require(not unmet(data, card), f"{key}: built with unmet prerequisites")
    measured = set()
    for r in results.values():
        test = data["test"][r["test"]]
        owner = data["component"][test["component"]]["card"]
        graph.add(r["release"], owner)
        if r["status"] != "pending":
            measured.add(owner)
        else:
            require(cards[owner]["status"] != "implemented", f"{owner}: pending checks")
    check_milestones(data)
    require(all(c in measured or cards[c]["status"] == "review" for c in owners), "missing measurements")
    graph.prepare()


def unmet(data, card):
    return ([n for n in card["needs"] if data["card"][n]["status"] not in BUILT]
            + [g for g in card["gates"] if data["release"][g]["status"] != "checked"])


def ready(data):
    pin = data["adoption"]
    designation = (f"Lambda candidate `{pin['commit']}` on release gate `{pin['release']}`."
                   if pin else "No Lambda candidate or release designated.")
    lines = ["## Dry run", "", "Human review only. No actions or approvals.", "", designation, ""]
    for key, card in sorted(data["card"].items()):
        if card["status"] in BUILT:
            continue
        blockers = unmet(data, card)
        if card["status"] != "review":
            blockers.append(card["status"])
        label = f"Hold {key} ({', '.join(sorted(blockers))})" if blockers else f"Review {key}"
        lines.append(f"- {label} · [{card['title']}](../{card['path']})")
    return "\n".join(lines) + "\n"


def render(data):
    lines = ["# Engineering board", "", "Generated from [engineering.toml](engineering.toml). "
             "[Rules](engineering.md) · [Test index](test-index.md) · [Research](research-index.md)",
             "", "Implemented means present in the feature branch. Checked applies only to the listed "
             "evidence. No state authorizes a release.", "", ready(data),
             "## Kanban", "", "| Stage | Card | Requirements | Needs | Results |",
             "| --- | --- | --- | --- | --- |"]
    checks = {k: [] for k in data["card"]}
    for key, result in sorted(data["result"].items()):
        test = data["test"][result["test"]]
        owner = data["component"][test["component"]]["card"]
        checks[owner].append(f"[{key} ({result['status']})](../{result['path']})")
    for stage in COLUMNS:
        for key, card in sorted(data["card"].items()):
            if card["status"] == stage:
                req = ", ".join(f"[{r}](../{data['requirement'][r]['path']})" for r in card["requirements"])
                needs = ", ".join(sorted(card["needs"] + card["gates"])) or "—"
                results = ", ".join(checks[key]) or "—"
                lines.append(f"| {stage} | [{key} · {card['title']}](../{card['path']}) | {req} | {needs} | {results} |")
    lines += ["", "## Release gates", ""]
    for key, gate in sorted(data["release"].items()):
        evidence = ", ".join(sorted(k for k, r in data["result"].items() if r["release"] == key))
        lines.append(f"- [{key}](../{gate['path']}) · **{gate['status']}** · {evidence}")
    lines += ["", "## Experiments and decisions", "", "| Record | Status | Source | Check | Evidence |",
              "| --- | --- | --- | --- | --- |"]
    for kind in ("experiment", "decision"):
        for key, item in sorted(data[kind].items()):
            result = data["result"][item["result"]]
            test = data["test"][result["test"]]
            component = data["component"][test["component"]]
            revision = result.get("commit", "pending")[:7]
            lines.append(f"| [{key}](../{item['path']}) | {item['status']} | "
                         f"[{test['component']}](../{component['path']}) | [{result['test']}](../{test['path']}) | "
                         f"[{item['result']} ({revision})](../{result['path']}) |")
    return "\n".join(lines) + "\n"


def sync(path, text, *, write):
    require(path.resolve() == path, "refuse a linked board")
    raw = text.encode("utf-8")
    if write:
        path.write_bytes(raw)
    else:
        require(path.is_file() and path.read_bytes() == raw, "stale board, run tools/engineering.py --write")


def main():
    sys.path.insert(0, str(ROOT))
    from tools.verify import preflight

    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="validate the checkout (default)")
    modes.add_argument("--write", action="store_true", help="refresh docs/board.md only")
    modes.add_argument("--ready", action="store_true", help="print the human review queue only")
    args = parser.parse_args()
    preflight(ROOT)
    data = tomllib.loads(document(reference(MANIFEST.relative_to(ROOT).as_posix())))
    validate(data)
    sync(BOARD, render(data), write=args.write)
    check_docs()
    if args.ready:
        sys.stdout.buffer.write(ready(data).encode("utf-8"))
        return
    print(f"Engineering v1 OK · {len(data['card'])} cards · {len(data['result'])} results")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Engineering check failed: {exc}")
