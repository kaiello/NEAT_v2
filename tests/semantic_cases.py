"""Frozen synthetic r1 questions and independent literal locator truth for R13–R16.

A companion agent authored HOLDOUT against fixtures.py before implementation.
Both splits are visible to the project. Neither is an independent blind trial.
"""
DEV = [
    ("What is pull angle?", "exact", ["pull angle"]),
    ("Show B23(J)", "exact", ["B23(J)"]),
    ("Where does toe temper point?", "exact", ["toe temper"]),
    ("What is the tilt of the paper kite called?", "related", ["drag angle"]),
    ("Where is the blue pen kept?", "related", ["marker"]),
    ("Locate the list of marionettes.", "related", ["T4"]),
    ("Find the lantern foot fastener.", "related", ["B23(J)"]),
    ("What is the symbol on the stage?", "related", ["I4"]),
    ("Compare B16A and B16C.", "multi", ["B16A", "B16C"]),
    ("Find pull angle and toe temper.", "multi", ["pull angle", "toe temper"]),
    ("Find B16.", "ambiguous", ["B16A", "B16B", "B16C"]),
    ("Explain what Figure B23(J) means.", "abstain", []),
    ("Show me Figure B16Z.", "abstain", []),
    ("What is the ticket price for the puppet show?", "abstain", []),
    ("How far away is Mars?", "abstain", []),
    ("Crop the left panel of B23(J).", "abstain", []),
]

HOLDOUT = [
    ("What term describes the slant of the paper kite while it is stationary?", "related", ["drag angle"]),
    ("Which illustration shows the paper wing spread out rather than folded up?", "related", ["B16B"]),
    ("Where do I find the fastening piece for the base of the lantern?", "related", ["B23(J)"]),
    ("What colour is the tray holding the blue marker?", "related", ["marker"]),
    ("How many blue ribbons are listed among the puppet supplies?", "related", ["T4"]),
    ("Which entry does the glossary send me to under toe temper?", "exact", ["toe temper"]),
    ("Can I see the full caption for Figure B16C?", "exact", ["B16C"]),
    ("Which two figures depict the paper wing folded up and the paper wing tied, respectively?",
     "multi", ["B16A", "B16C"]),
    ("Which image shows the stage emblem, and which table lists the puppets' supplies?",
     "multi", ["I4", "T4"]),
    ("My notes say Figure B16 but omit the final letter. Which wing drawing is it?",
     "ambiguous", ["B16A", "B16B", "B16C"]),
    ("How long is each of the blue ribbons in centimetres?", "abstain", []),
    ("When does the box office close on Sundays?", "abstain", []),
]

# Each row records the physical page, printed label, one-based line and quote.
TRUTH = {
    "pull angle": [(1, "A-1", 2, "pull angle: See drag angle.")],
    "drag angle": [(1, "A-1", 3, "drag angle: the tilt of the paper kite at rest.")],
    "toe temper": [(1, "A-1", 4, "toe temper: See B23(J).")],
    "B16A": [(2, "A-2", 2, "Figure B16A: Folded paper wing.")],
    "B16B": [(2, "A-2", 3, "Figure B16B: Open paper wing.")],
    "B16C": [(2, "A-2", 4, "Figure B16C: Tied paper wing.")],
    "B23(J)": [(3, "B-1", 2, "Figure B23(J): Lantern foot template."),
               (4, "B-2", 2, "Figure B23(J) (continued): Lantern foot fastener.")],
    "T4": [(5, "C-1", 2, "Table T4: Puppet inventory."), (5, "C-1", 3, "Blue ribbons 3")],
    "I4": [(5, "C-1", 4, "Image I4: Stage emblem.")],
    "marker": [(6, "7", 2, "Blue marker inside green tray.")],
}
REDIRECT = {"pull angle": ("SEE_ALSO", "drag angle"), "toe temper": ("REFERENCES", "B23(J)")}
