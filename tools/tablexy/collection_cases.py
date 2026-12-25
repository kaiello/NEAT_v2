"""R42/R52. Explicit collection expectations independent of retrieval and review parsing."""

FIRST = dict(document="ledger", edition="r1", version="v1")
SECOND = dict(document="ledger", edition="r2", version="v2")
GUIDE = dict(document="guide", edition="r1", version="v1")
SHARED = "XY T8 | X Dry (kg)/Low | Y West/Lime"
UNIQUE = "XY T9 | X Dry (kg)/Low | Y Bay/Birch"
LITERAL = "Show the entry in table T8 for row Delta/Elm and column Dry (kg)/Ready?"


def positives():
    # Page, logical row, logical column, printed cell, row path, column path.
    for pin in (FIRST, SECOND):
        yield pin, SHARED, (4, 2, 2, "12", "West/Lime", "Dry (kg)/Low")
    yield FIRST, "What is the value in table T8 for row West/Lime and column Wet (kg)/Low for blue bins?", (
        4, 2, 4, "22*", "West/Lime", "Wet (kg)/Low")
    yield SECOND, "XY T8 | X Dry (kg)/Low in kg | Y West/Lime", (4, 2, 3, "18", "West/Lime", "Dry (kg)/Low in kg")
    for j, col in enumerate(("Low", "High"), 2):
        yield FIRST, f"XY T8 | X Dry (kg)/{col} | Y East/Lime", (4, 4, j, "30-35", "East/Lime", "Dry (kg)/"+col)
    for i, row in enumerate(("Lime", "Ash"), 4):
        yield FIRST, f"XY T8 | X Wet (kg)/High | Y East/{row}", (4, i, 5, "50", "East/"+row, "Wet (kg)/High")
    yield FIRST, "XY T8 | X Wet (kg)/High | Y West/Lime", (4, 2, 5, "28", "West/Lime", "Wet (kg)/High")
    yield SECOND, "Find the value in table T8 for row South/Birch and column Wet (kg)/High on page 5 at ordinal 5?", (
        5, 4, 5, "55", "South/Birch", "Wet (kg)/High")
    yield FIRST, "XY T8 | X Dry (kg)/High | Y North/Oak | page 5 | ordinal 4 | unit kg", (
        5, 3, 3, "21", "North/Oak", "Dry (kg)/High")
    yield GUIDE, "XY T8 | X Dry (kg)/Ready? | Y Delta/Elm", (4, 2, 3, "18", "Delta/Elm", "Dry (kg)/Ready?")
    yield GUIDE, "XY T8 | X Dry (kg)/Ready | Y Delta/Elm", (4, 2, 2, "12", "Delta/Elm", "Dry (kg)/Ready")
    yield None, UNIQUE, (6, 2, 2, "13", "Bay/Birch", "Dry (kg)/Low")
    yield None, "In table T9, show the entry for row Bay/Birch and column Dry (kg)/Low?", (
        6, 2, 2, "13", "Bay/Birch", "Dry (kg)/Low")


def negatives():
    for text in (SHARED, LITERAL, "XY T8 | X Dry (kg)/Ready? | Y Delta/Elm",
                 "XY T8 | X Wet (kg)/High | Y West/Lime | page 4 | column 6"):
        yield None, text, "ambiguous"
    yield GUIDE, LITERAL, "ambiguous"
    yield SECOND, "XY T8 | X Wet (kg)/High | Y South/Birch", "ambiguous"
    yield SECOND, "XY T8 | X Wet (kg)/High | Y West/Lime | for blue bins", "ambiguous"
    yield SECOND, "Find the entry in table T8 for row West/Lime and column Dry (kg)/Low in kg?", "ambiguous"
    yield FIRST, "XY T8 | X Wet (kg)/High | Y North/Oak", "ambiguous"
    yield FIRST, "XY T8 | X Wet (kg)/Low | Y West/Pine", "blank"
    yield FIRST, "XY T8 | X Wet (kg)/High | Y West/Pine", "dash"
    yield SECOND, "XY T8 | X Wet (kg)/High | Y South/Birch | ordinal 6", "absent"
    yield SECOND, "XY T8 | X Wet (kg)/High | Y West/Lime | column 6", "absent"
    for text in (SHARED + " | unit g", SHARED + " | page 5",
                 "XY T8 | X Wet (kg)/Low | Y West/Lime",
                 "XY T8 | X Wet (kg)/Low | Y West/Lime | for red bins",
                 "XY T8 | X Wet (kg)/High | Y South/Pine",
                 "XY T8 | X Dry (kg)/Ready? | Y West/Lime", UNIQUE):
        yield FIRST, text, "absent"
    for text in ("XY T8 | X Dry (kg)/Low", "Show table T8 row West/Lime", "Calculate the sum in table T8",
                 "What is the value in table T8 for row West/Lime and column Dry (kg)/Low plus 1?",
                 "Show table T8 and find the value in row West/Lime", "Find the entry in table T8"):
        yield None, text, "abstained"


def grid():
    """Enumerate the fixture coordinates, including its five explicitly absent positions."""
    from .fixture import DECLARED, ROWS

    variants = [
        (FIRST, 4, ROWS[4], ("Low", "High", "Low", "High")),
        (FIRST, 5, ROWS[5], ("Low", "High", "Low", "High")),
        (SECOND, 4, ROWS[4], ("Low", "Low in kg", "High", "High")),
        (SECOND, 5, [("North", "Oak")]*2+[("South", "Birch")]*2, ("L", "L in kg", "Low", "High")),
        (GUIDE, 4, [("Delta", "Elm"), ("Delta", "Fir"), ("Vale", "Elm"), ("Vale", "Ash")],
         ("Ready", "Ready?", "Hold", "Hold")),
        (GUIDE, 5, [("Ridge", "Bramble")]*2+[("Glen", "Plum")]*2, ("Net", "Net in kg", "Low", "Hold")),
        (GUIDE, 6, ROWS[6], ("Low", "High", "Low", "High")),
    ]
    for pin, n, rows, leaves in variants:
        key = "T9" if n == 6 else "T8"
        for i, row in enumerate(DECLARED[n], 2):
            y = "/".join(rows[i-2])
            for j, cell in enumerate(row, 2):
                if pin != FIRST and (n, i, j) == (4, 2, 5):
                    cell = None
                x = ("Dry (kg)/" if j < 4 else "Wet (kg)/") + leaves[j-2]
                text = f"XY {key} | X {x} | Y {y} | page {n} | ordinal {i+1} | column {j+1} | unit kg"
                if cell == "22*":
                    text += " | for blue bins"
                yield pin, text, (n, i, j, cell, y, x)
