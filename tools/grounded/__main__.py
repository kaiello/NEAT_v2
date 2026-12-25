"""Ask the opt-in reader against the disposable public book only."""
import argparse

from neat import core
from neat.local_client import ask
from tools.indexed.__main__ import launcher, _reopen
from . import sample, reader


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--standalone", action="store_true")
    parser.add_argument("--question", required=True, action="append")
    parser.add_argument("--reopen", action="store_true")
    args = parser.parse_args()
    with launcher(args.standalone) as graph:
        rt = reader.enable(sample.build(graph)[0])
        for question in args.question:
            result = ask(rt, question)
            report = dict(result=result)
            if args.reopen:
                report["reopened"] = [_reopen(rt, row["link"]) for row in result.get("evidence", [])]
            print(core.canonical(report).decode())
            if result["status"] in ("invalid", "withheld", "unavailable"):
                return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
