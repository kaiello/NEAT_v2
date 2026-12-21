"""R21–R24. Helios relay r1 questions and source truth, fixed before v3.

The project authored both groups from the same synthetic source map.
Use DEV for calibration. HOLDOUT is a project evaluation, not a blind trial.
"""

DEV = [
    ("Where does the manual's contact wipe entry point in the diagrams?", "support", ["contact wipe"]),
    ("What should I clean the silver contact pad with, and should the brush be wet or dry?",
     "support", ["lint brush"]),
    ("Which drawing shows the seated armature and continues with its return spring?", "support", ["D14A"]),
    ("List the spare kit contents and the count of each part.", "support", ["S5"]),
    ("I'm wiring the terminal on the lower side, not the upper. Which connector is it?",
     "support", ["lower terminal"]),
    ("How many seconds should I wait during cooldown delay before opening the cover?",
     "support", ["cooldown delay"]),
    ("What does the amber warning light tell the operator?", "support", ["fault lamp"]),
    ("What is trip latch?", "support", ["trip latch"]),
    ("Compare the upper and lower terminals.", "support", ["upper terminal", "lower terminal"]),
    ("How many spring clips come in the spare kit?", "support", ["S5"]),
    ("Which part forms a ceramic barrier over the contacts?", "support", ["arc chute"]),
    ("Show D14B, P3 and S5.", "support", ["D14B", "P3", "S5"]),
    ("What is the relay's terminal made of?", "ambiguous", ["lower terminal", "upper terminal"]),
    ("I only noted D14 on the worksheet. Which drawing do I need?", "ambiguous", ["D14A", "D14B"]),
    ("How many seconds does line reset take before the amber solenoid energizes?", "abstain", []),
    ("What torque in newton-metres is the brass lug tightened to?", "abstain", []),
    ("Explain what Figure D14A means.", "abstain", []),
    ("Crop the return spring in D14A.", "abstain", []),
    ("Which coral species live in the deepest part of the reef?", "abstain", []),
    ("When does the next relay inspection begin?", "abstain", []),
]

HOLDOUT = [
    ("I need to lift the cover. How long must I wait for the cooldown delay?", "support", ["cooldown delay"]),
    ("I'm working from the manual's contact wipe note. Which figure does it reference in the diagrams?",
     "support", ["contact wipe"]),
    ("Which tool is listed for inspecting the silver contact pad and should it be dry?",
     "support", ["lint brush"]),
    ("Find the illustration of the seated armature and its continuation showing the spring.",
     "support", ["D14A"]),
    ("What comes in the spare kit, and how many of each item are supplied?", "support", ["S5"]),
    ("I'm checking the terminal on the upper side, not the lower. What is it made from?",
     "support", ["upper terminal"]),
    ("The amber fault lamp is on. What check is called for?", "support", ["fault lamp"]),
    ("Where does the trip latch entry send me?", "support", ["trip latch"]),
    ("Which picture shows the crest on the nameplate?", "support", ["P3"]),
    ("My sketch says D14 but the last letter is smudged. Which diagram is that?",
     "ambiguous", ["D14A", "D14B"]),
    ("Which metal is used for the terminal?", "ambiguous", ["lower terminal", "upper terminal"]),
    ("How long does it take the hold coil to energize after resetting the line?", "abstain", []),
    ("What is the voltage across the upper terminal?", "abstain", []),
    ("Interpret the position of the armature in D14B.", "abstain", []),
    ("Zoom in on the nameplate crest in image P3.", "abstain", []),
    ("Which platform serves the airport express train?", "abstain", []),
]

# Original, physical viewer page, printed label, one-based line and exact text.
TRUTH = {
    "trip latch": [("manual", 1, "M-1", 3, "trip latch: See hold coil.")],
    "hold coil": [("manual", 1, "M-1", 4, "hold coil: an amber solenoid energized after line reset.")],
    "contact wipe": [("manual", 1, "M-1", 5, "contact wipe: See D14A.")],
    "upper terminal": [("manual", 2, "M-2", 2, "upper terminal: a brass lug above the busbar.")],
    "lower terminal": [("manual", 2, "M-2", 3, "lower terminal: a copper clamp below the busbar.")],
    "arc chute": [("manual", 2, "M-2", 4, "arc chute: the ceramic baffle over the contacts.")],
    "lint brush": [("manual", 3, "M-3", 2,
                    "Inspect the silver contact pad with a dry lint brush; see Figure D14B.")],
    "D14A": [("diagrams", 1, "D-1", 3, "Figure D14A: Seated armature."),
             ("diagrams", 2, "D-2", 2, "Figure D14A (continued): Return spring on the seated armature.")],
    "D14B": [("diagrams", 3, "D-3", 2, "Figure D14B: Lifted armature.")],
    "P3": [("diagrams", 3, "D-3", 3, "Image P3: Nameplate crest.")],
    "fault lamp": [("diagrams", 4, "9", 2, "Amber fault lamp means coil check is required.")],
    "S5": [("schedule", 1, "K-1", 2, "Table S5: Spare kit."),
           ("schedule", 1, "K-1", 3, "Spring clips 4"),
           ("schedule", 1, "K-1", 4, "Ceramic shims 6")],
    "cooldown delay": [("schedule", 2, "K-2", 2, "cooldown delay: wait 15 seconds before opening the cover.")],
}
REDIRECT = {
    "trip latch": ("SEE_ALSO", "hold coil"),
    "contact wipe": ("REFERENCES", "D14A"),
    "lint brush": ("REFERENCES", "D14B"),
}
