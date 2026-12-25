"""Explicit synthetic expectations. Independent of reader parsing and graph construction."""
from . import fixture as f


def cases():
    for n, matrix in f.DECLARED.items():
        key = "T9" if n == 6 else "T8"
        for i, row in enumerate(matrix, 2):
            y = "/".join(f.ROWS[n][i-2])
            for j, expected in enumerate(row, 2):
                x = "/".join(f.COLS[j-2])
                cond = " for blue bins" if expected == "22*" else ""
                exact = f"XY {key} | X {x} | Y {y} | page {n} | ordinal {i+1} | unit kg"
                question = f"What is the value in table {key} for row {y} and column {x}"
                queries = (exact + (" |" + cond if cond else ""),
                           question + f" on page {n} at ordinal {i+1} in kg{cond}?")
                yield key, n, i, j, expected, queries


NEGATIVES = (
    "XY T8 | X Wet (kg)/Low | Y West/Lime",
    "XY T8 | X Wet (kg)/Low | Y West/Lime | for red bins",
    "XY T8 | X Dry (kg)/Low | Y West/Lime | for blue bins",
    "XY T8 | X Dry (kg)/Low | Y West/Lime | unit g",
    "XY T8 | X Dry (kg)/Low | Y West/Lime | page 5",
    "XY T8 | X Dry (kg)/Low | Y West/Lime | ordinal 4",
    "XY T8 | X Dry (kg)/Low | Y East/Pine",
    "XY T8 | X Wet (kg)/High | Y South/Pine",
    "XY T8 | X Wet (kg)/Middle | Y South/Pine",
    "XY T8 | X Dry (kg)/High | Y Mill/Pine",
    "XY T9 | X Wet (kg)/High | Y North/Oak",
    "XY T10 | X Wet (kg)/High | Y North/Oak",
    "XY T8 | X Dry (kg)/Low | Y West/Lime | page 4 | page 5",
    "What is the value in table T8 for row West/Lime and column Wet (kg)/Low?",
    "What is the value in table T8 for row West/Lime and column Dry (kg)/Low in g?",
    "What is the value in table T8 for row West/Lime and column Dry (kg)/Low plus 1?",
    "What is the value in table T8 for row West/Lime?",
    "Add the values in table T8 for row West/Lime and column Dry (kg)/Low.",
    "Calculate the average value of table T8.",
    "Show the entry in table T8.",
)
