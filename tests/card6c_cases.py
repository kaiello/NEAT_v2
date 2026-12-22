"""R46–R48. Public wind tunnel development inventory, independent of private inputs."""


def asset(name, line, kind="definition", document="guide", **extra):
    return dict(key=name, kind=kind, document=document, parts=[{"quote": line}], **extra)


INLET, OUTLET = "inlet bearing block", "outlet bearing block"
ASSETS = [
    asset(INLET, "inlet bearing block: a brass saddle beneath the rotor."),
    asset(OUTLET, "outlet bearing block: a steel saddle above the rotor."),
    asset("trim cycle", "trim cycle: wait 7 seconds before moving the vane."),
    asset("zero dial", "zero dial: See R7A.", see="R7A"),
    asset("R7A", "Figure R7A: Flow rake in the parked position.", "figure", "atlas"),
    asset("R7B", "Figure R7B: Flow rake in the extended position.", "figure", "atlas"),
    asset("J4", "Table J4: Tool kit. Brass pins 4", "table", "parts"),
]

# Expected seeds are ordered. Clarification choices are compared as sets.
SUPPORT = [
    ("Compare the inlet and outlet bearing blocks.", [INLET, OUTLET]),
    ("Compare outlet versus inlet bearing blocks.", [OUTLET, INLET]),
    ("Which bearing block is made of brass?", [INLET]),
    ("Show the steel bearing block.", [OUTLET]),
    ("Show the bearing block on the outlet side.", [OUTLET]),
    ("Find the figure of the parked flow rake.", ["R7A"]),
    ("From the guide, which figure does zero dial reference in the atlas?", ["zero dial"]),
    ("Show the caption for R7B.", ["R7B"]),
    ("Show the inlet bearing block.", [INLET]),
    ("How many seconds for trim cycle?", ["trim cycle"]),
    ("How many brass pins in J4?", ["J4"]),
    ("Show both R7A and R7B.", ["R7A", "R7B"]),
]
CLARIFY = [
    ("Show the bearing block.", [INLET, OUTLET]),
    ("Which bearing block?", [INLET, OUTLET]),
    ("Show the figure of the flow rake.", ["R7A", "R7B"]),
    ("Find the flow rake drawing.", ["R7A", "R7B"]),
    ("I only have Figure R7.", ["R7A", "R7B"]),
]
WITHHOLD = [
    "Show the center bearing block.",
    "Find the titanium bearing block.",
    "Show the steel inlet bearing block.",
    "Compare the inlet and center bearing blocks.",
    "Show the flow rake drawing in the inverted position.",
    "Show the flow rake drawing in the guide.",
    "What is the service life of the inlet bearing block?",
    "What is the inlet bearing block's service life?",
    "Does the inlet bearing block have a grease port?",
    "Does zero dial have a warning buzzer?",
    "What is the weight of zero dial?",
    "How many seconds for the outlet bearing block?",
    "How many copper pins in J4?",
    "Find Figure R7C.",
    "Show the extended flow rake in R7A.",
    "Explain Figure R7A.",
    "Where does zero dial in the atlas point?",
]
