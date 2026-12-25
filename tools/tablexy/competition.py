"""Second synthetic original. Sparse axes and literal qualifiers through Search and Source."""
from collections import Counter
import logging

from neat import core
from neat.core import require
from neat.local_client import ask
from tools.etl import embeddings
from tools.etl.hybrid.standalone import sandbox
from . import reader, sample
from .check import _pair, _deny


def _cases():
    # English and structured forms. Present and absent neighbors share a printed axis.
    row = "XY T8 | X Wet (kg)/High | Y South/Birch"
    col = "XY T8 | X Wet (kg)/High | Y West/Lime"
    dry = "XY T8 | X Dry (kg)/Low | Y West/Lime"
    for ordinal, expect in ((None, "ambiguous"), (5, "55"), (6, "absent")):
        yield row + (f" | ordinal {ordinal}" if ordinal else ""), expect
        english = "What is the value in table T8 for row South/Birch and column Wet (kg)/High"
        yield english + (f" on page 5 at ordinal {ordinal}" if ordinal else "") + "?", expect
    for leaf, suffix, states in (("Lime", "for blue bins", ("22*", "absent")),
                                 ("Pine", "", ("blank", "dash"))):
        for pos, expect in ((None, "ambiguous"), (5, states[0]), (6, states[1])):
            x = col.replace("/Lime", "/" + leaf) + (f" | column {pos}" if pos else "")
            yield x + (" | " + suffix if suffix else ""), expect
            english = f"In table T8, find the entry for row West/{leaf} and column Wet (kg)/High"
            yield english + (f" at column ordinal {pos}" if pos else "") + (
                " " + suffix if suffix else "") + "?", expect
    for tree in ("West/Lime", "West/Pine", "East/Lime"):
        yield f"Show the value in table T8 for row {tree} and column Dry (kg)/Low in kg?", "ambiguous"
    yield "What is the value in table T8 for row West/Lime and column Dry (kg)/Low in kg?", "ambiguous"
    yield "Find the entry in table T8 for row West/Lime and column Dry (kg)/Low in kg for blue bins", "ambiguous"
    yield dry, "12"
    yield dry + " | unit kg", "12"
    yield dry.replace("Low", "Low in kg"), "18"
    yield dry.replace("Low", "Low in kg") + " | column 4", "18"
    yield "In table T8, show the printed entry for row West/Lime and column Dry (kg)/Low on page 4 in kg?", "12"
    yield "XY T8 | X Dry (kg)/L in kg | Y North/Oak | ordinal 4", "21"
    yield "XY T8 | X Dry (kg)/L | Y North/Oak | ordinal 4 | unit kg", "17"
    yield col + " | column 5", "absent"
    yield col + " | column 5 | for red bins", "absent"
    yield dry + " | column 4", "absent"
    yield dry + " | unit g", "absent"
    yield "Show the value in table T8 for row West/Lime and column Dry (kg)/Low in g?", "absent"
    # Two logical identities can share one printed span. Neither chooses the other.
    for leaf in ("Low", "Low in kg"):
        yield f"XY T8 | X Dry (kg)/{leaf} | Y East/Lime", "30-35"
    for tree in ("Lime", "Ash"):
        yield f"XY T8 | X Wet (kg)/High | Y East/{tree}", "ambiguous"
        yield f"XY T8 | X Wet (kg)/High | Y East/{tree} | column 6", "50"


def run():
    logging.getLogger("neo4j").setLevel(logging.ERROR)
    embeddings.initialize()
    counts, links, merged = Counter(), set(), {}
    with sandbox() as graph:
        s = sample.Sample(graph, competing=True)
        reader.stage(s.rt, s.review, operator="reader")
        rt = reader.enable(s.rt, review=s.review)
        for text, expected in _cases():
            result = ask(rt, text)
            if expected == "ambiguous":
                require(result["status"] == expected and result["clarification"] is True
                        and set(result) == {"status", "clarification", "prompt"})
            elif expected in ("absent", "blank", "dash"):
                require(result == dict(status="abstained", disposition=expected))
            else:
                require(result["status"] == "verified")
                row, = result["evidence"]
                p = row["proof"]
                require(row["quote"] == p["cell"]["text"] == expected and p["unit"] == "kg")
                require(row["role"] == "support" and row["part_role"] == "cell")
                require((p["condition"] == "blue bins") == (expected == "22*"))
                if expected in ("50", "30-35"):
                    require(p["span_scope"] and merged.setdefault(expected, p["cell"]["id"]) == p["cell"]["id"])
                _pair(rt, row["link"], s.pdf, 5 if expected in ("55", "21", "17") else 4)
                links.add(row["link"])
                expected = "pairs"
            counts[expected] += 1
        s.allowed = False
        for link in links:
            _deny(rt, link)
        return dict(counts, revoked=len(links))


if __name__ == "__main__":
    print(core.canonical(run()).decode())
