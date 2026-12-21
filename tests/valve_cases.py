"""Card 5d. Valve r1 evidence requirements, fixed before v4 routing changes.

Both splits are project-authored from the same synthetic source inventory.
Only DEV is for calibration. HOLDOUT is a project test, not independent validation.
"""

DEV = [
    ("From the guide, where does seat check point in the schematics?", "support", ["seat check"]),
    ("What comes in the seal kit and how many of each component are included?", "support", ["P8"]),
    ("Show the current seal kit.", "support", ["P8"]),
    ("What current for solenoid rating?", "support", ["solenoid rating"]),
    ("Which part shields the flow port?", "support", ["baffle plate"]),
    ("What does the amber warning light tell the technician to check?", "support", ["fault beacon"]),
    ("Which figure does the chamois cloth instruction reference?", "support", ["chamois cloth"]),
    ("How many seconds should I wait during purge hold before opening the bonnet?",
     "support", ["purge hold"]),
    ("What is bleed valve?", "support", ["bleed valve"]),
    ("Where should I rest the guide pin?", "support", ["guide pin"]),
    ("Compare the inboard and outboard seals.", "support", ["inboard seal", "outboard seal"]),
    ("How many retainer rings are listed in P8?", "support", ["P8"]),
    ("Show the seal.", "ambiguous", ["inboard seal", "outboard seal"]),
    ("I only wrote V32. Which drawing is that?", "ambiguous", ["V32A", "V32B"]),
    ("What is the quantity of gaskets in P8?", "abstain", []),
    ("What current is inspection note rated for?", "abstain", []),
    ("How many seconds does the bleed valve take to vent the chamber?", "abstain", []),
    ("Crop the return spring in V32A.", "abstain", []),
    ("Explain what the lifted plug in V32B means.", "abstain", []),
    ("Which birds migrate across the Arctic Ocean?", "abstain", []),
]

HOLDOUT = [
    ("Which figure in the schematics does the guide's seat check entry refer to?", "support", ["seat check"]),
    ("List the contents of P8 and the number supplied for each item.", "support", ["P8"]),
    ("Where can I find the seal kit in the current edition?", "support", ["P8"]),
    ("What is the rated current draw of the solenoid in milliamps?", "support", ["solenoid rating"]),
    ("What component protects the flow port with a steel screen?", "support", ["baffle plate"]),
    ("The amber warning lamp has come on. What inspection is due?", "support", ["fault beacon"]),
    ("What should I wipe the stem with and should it be wet or dry?", "support", ["chamois cloth"]),
    ("The operator calls it a bleed valve. Which entry should I consult?", "support", ["bleed valve"]),
    ("Where do I place the test probe?", "support", ["test probe"]),
    ("What material is the valve's seal made of?", "ambiguous", ["inboard seal", "outboard seal"]),
    ("My diagram number starts with V32 but the suffix is missing.", "ambiguous", ["V32A", "V32B"]),
    ("How many gaskets does the seal kit contain?", "abstain", []),
    ("What is the electrical current in amperes specified by the inspection note?", "abstain", []),
    ("How long does it take for the purge Poppet to vent the chamber?", "abstain", []),
    ("Crop Figure V32B and interpret the position of the plug.", "abstain", []),
    ("Where can I park a bicycle near the concert hall?", "abstain", []),
]

# Document slug, physical viewer page, printed label, one-based line and exact text.
TRUTH = {
    "bleed valve": [("guide", 1, "G-1", 2, "bleed valve: See purge Poppet.")],
    "purge Poppet": [("guide", 1, "G-1", 3, "purge Poppet: a spring-loaded plug that vents the chamber.")],
    "seat check": [("guide", 1, "G-1", 4, "seat check: See V32A.")],
    "inboard seal": [("guide", 2, "G-2", 2, "inboard seal: a rubber collar before the flow port.")],
    "outboard seal": [("guide", 2, "G-2", 3, "outboard seal: a bronze ring after the flow port.")],
    "baffle plate": [("guide", 2, "G-2", 4, "baffle plate: a steel screen that shields the flow port.")],
    "spare part": [("guide", 3, "G-3", 2, "spare part: PTFE washer for the bonnet.")],
    "inspection note": [("guide", 3, "G-3", 3, "inspection note: check 2 a day.")],
    "guide pin": [("guide", 3, "G-3", 4, "Rest the guide pin on the silver pad.")],
    "V32A": [("schematics", 1, "V-1", 2, "Figure V32A: Seated plug."),
             ("schematics", 2, "V-2", 2, "Figure V32A (continued): Return spring on the seated plug.")],
    "V32B": [("schematics", 3, "V-3", 2, "Figure V32B: Lifted plug.")],
    "M6": [("schematics", 3, "V-3", 3, "Image M6: Bonnet emblem.")],
    "fault beacon": [("schematics", 4, "11", 2, "Amber fault beacon means seat check is due.")],
    "P8": [("parts", 1, "P-1", 2, "Table P8: Seal kit."),
           ("parts", 1, "P-1", 3, "Retainer rings 4"),
           ("parts", 1, "P-1", 4, "Wave springs 6")],
    "chamois cloth": [("parts", 1, "P-1", 5, "Wipe the stem with a dry chamois cloth; see Figure V32B.")],
    "solenoid rating": [("bulletin", 1, "B-1", 2, "solenoid rating: draws 250 mA at 24 V.")],
    "purge hold": [("bulletin", 1, "B-1", 3, "purge hold: wait 20 seconds before opening the bonnet.")],
    "test probe": [("bulletin", 1, "B-1", 4, "Place the test probe on the silver pad.")],
}
EDGES = {
    "bleed valve": ("SEE_ALSO", "purge Poppet"),
    "seat check": ("REFERENCES", "V32A"),
    "chamois cloth": ("REFERENCES", "V32B"),
}
REDIRECT = EDGES
