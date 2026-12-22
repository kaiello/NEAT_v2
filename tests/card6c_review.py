"""Visible R46–R48 review regressions and contrasting synthetic controls."""
from tests import card6c_cases as wind
from tests.test_context import record
from tests.test_navigation import ASSETS as CABINET, illustration
from tests.test_nlp import POOL


WIND = wind.ASSETS
PLATFORMS = [illustration(f"Q{i}", f"Figure Q{i}: Service platform.") for i in range(4)]
FLAGS = [illustration("F1", "Figure F1: Twin signal flags."),
         illustration("F2", "Figure F2: Square signal flag.")]
GATES = [record("east gate", "east gate: take-up roller."),
         record("west gate", "west gate: a return roller.")]
LOG = [record("D9", "Table D9: Inspection log.", "Phase one 5 seconds.",
              "Phase two 9 seconds.", "Chamber 4 supply 5 V.", "Chamber 8 supply 8 psi.",
              "Bay one brass rings.", "Bay two steel hooks.", kind="table"),
       record("test log", "test log: See D9.", see="D9")]

# Each support contains exactly one seed. Clarifications and abstentions
# must have no evidence seeds. All questions are public regression data.
SUPPORT = [
    (WIND, "Could you show the brass inlet bearing block?", wind.INLET),
    (WIND, "Retrieve the steel outlet bearing block.", wind.OUTLET),
    (WIND, "Is the outlet bearing block made of steel in the guide?", wind.OUTLET),
    (WIND, "Is the inlet bearing block in the guide made of brass?", wind.INLET),
    (WIND, "Show the guide's zero dial.", "zero dial"),
    (WIND, "Show the tunnel's inlet bearing block.", wind.INLET),
    (WIND, "Find the entry inlet bearing block.", wind.INLET),
    (WIND, "Find the parked flow rake caption in the atlas.", "R7A"),
    (WIND, "What pins are listed in J4?", "J4"),
    (FLAGS, "Find the twin signal flag drawing.", "F1"),
    (GATES, "Look up the west gate.", "west gate"),
    (POOL, "What does north gate mean?", "north gate"),
    (CABINET, "Follow the cabinet plan entry from the ledger to the plates and open both pages.",
     "cabinet plan"),
    (CABINET, "Follow the cabinet plan entry and show the continuation.", "cabinet plan"),
    (LOG, "What hooks are listed for bay two in D9?", "D9"),
    (LOG, "What does D9 show for bay one?", "D9"),
    (LOG, "What voltage does D9 list for chamber 4?", "D9"),
    (LOG, "What voltage does D9 specify for chamber 4?", "D9"),
    (LOG, "What voltage does D9 record for chamber 4?", "D9"),
    (LOG, "What pressure does D9 report for chamber 8?", "D9"),
    (LOG, "How long does phase one last in D9?", "D9"),
    (LOG, "How long does phase two take in D9?", "D9"),
]
CLARIFY = [
    (WIND, "Show the caption for the flow rake.", ["R7A", "R7B"]),
    (WIND, "Find the flow rake drawing in the atlas.", ["R7A", "R7B"]),
    (PLATFORMS[:2], "Find the service platform caption.", ["Q0", "Q1"]),
    (PLATFORMS[:3], "Show the service platform caption.", ["Q0", "Q1", "Q2"]),
    (FLAGS, "Find the signal flag drawing.", ["F1", "F2"]),
    (POOL, "What does gate mean?", ["north gate", "south gate"]),
    (GATES, "Look up the gate.", ["east gate", "west gate"]),
]
WITHHOLD = [
    (WIND, "Could you show the steel inlet bearing block?"),
    (WIND, "Retrieve the steel inlet bearing block."),
    (WIND, "Look up the titanium outlet bearing block."),
    (WIND, "Does the inlet bearing block in the guide have a grease port?"),
    (WIND, "Is the outlet bearing block in the guide made of brass?"),
    (WIND, "Is the inlet bearing block in the atlas made of brass?"),
    (WIND, "Is the outlet bearing block in the archive made of brass?"),
    (WIND, "Show the atlas's zero dial."),
    (WIND, "Show the guide's steel inlet bearing block."),
    (WIND, "What lubricant is listed in J4?"),
    (WIND, "Show the flow rake caption in the guide."),
    (WIND, "Retrieve the titanium outlet bearing block, not the inlet bearing block."),
    (PLATFORMS, "Find the service platform caption."),
    (FLAGS, "Find the round signal flag drawing."),
    (CABINET, "Find the closed shelf caption."),
    (CABINET, "Follow the cabinet plan entry from the plates and open both pages."),
    (CABINET, "Follow the cabinet plan entry and open both pages of Z7B."),
    (CABINET, "Follow the cabinet plan entry and open both pages and its color."),
    (CABINET, "What does Z7A show for the cabinet?"),
    (LOG, "Find the steel rings in D9."),
    (LOG, "What record for bay one in D9?"),
    (LOG, "What hooks are listed for bay one in D9?"),
    (LOG, "What finish is listed in D9?"),
    (LOG, "What steel rings are in D9?"),
    (LOG, "What record in D9 lists bay two?"),
    (LOG, "What voltage does D9 list for chamber 8?"),
    (LOG, "What pressure does D9 give for chamber 4?"),
    (LOG, "How long does phase three last in D9?"),
    (LOG, "Does D9 contain steel rings?"),
    (LOG, "Show the caption for the brass rings."),
    (LOG, "Which label is printed in D9?"),
    (LOG, "What is the color of the hooks in the test log?"),
]
