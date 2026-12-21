"""R19. Frozen Lumen r1 evidence requirements, independent of query code.

A project collaborator supplied HOLDOUT from the source map. The split is
visible to the developers. No claim of independent or blind validation.
"""
DEV = [
    ("What is purge lamp?", "support", ["purge lamp"]),
    ("Find latch service", "support", ["latch service"]),
    ("Compare the inlet and outlet filters.", "support", ["inlet filter", "outlet filter"]),
    ("Which filter is made of mesh?", "support", ["inlet filter"]),
    ("Show the outlet filter, not the inlet filter.", "support", ["outlet filter"]),
    ("Find the closed latch rather than the open latch.", "support", ["F21A"]),
    ("What is the carriage track called?", "support", ["focus rail"]),
    ("List what is included in the service kit.", "support", ["T7"]),
    ("Find F21B, T7 and I8.", "support", ["F21B", "T7", "I8"]),
    ("Which cloth should be used to polish the reflective surface?", "support", ["lens cloth"]),
    ("Where is the red maintenance warning?", "support", ["status flag"]),
    ("Compare purge lamp and latch service.", "support", ["purge lamp", "latch service"]),
    ("Show the filter.", "ambiguous", ["inlet filter", "outlet filter"]),
    ("Show F21", "ambiguous", ["F21A", "F21B"]),
    ("What pressure is the inlet filter rated for?", "abstain", []),
    ("Show the middle filter.", "abstain", []),
    ("Find the latch that is neither open nor closed.", "abstain", []),
    ("Find F21C.", "abstain", []),
    ("When is the next solar eclipse?", "abstain", []),
    ("Compare the focus rail and a missing thermostat.", "abstain", []),
]

HOLDOUT = [
    ("What lights up green once the air cycle has finished?", "support", ["ready light"]),
    ("The operator called it the purge lamp. Which entry should I look under?", "support", ["purge lamp"]),
    ("What kind of filter sits upstream of the fan?", "support", ["inlet filter"]),
    ("I'm replacing the filter on the outlet side, not the inlet. What material should I expect?",
     "support", ["outlet filter"]),
    ("What does the lens carriage slide along?", "support", ["focus rail"]),
    ("What should I wipe the mirror with, and should the cloth be wet or dry?", "support", ["lens cloth"]),
    ("Where does the guide's latch service entry send me in the atlas?", "support", ["latch service"]),
    ("Which drawing shows the shut latch and continues with a view of its locking pin?", "support", ["F21A"]),
    ("List the contents of the service kit and the quantity of each item.", "support", ["T7"]),
    ("What is the red flag telling the technician?", "support", ["status flag"]),
    ("What is the bench's filter made of?", "ambiguous", ["inlet filter", "outlet filter"]),
    ("I need the latch drawing but only wrote down F21. Which figure is it?", "ambiguous", ["F21A", "F21B"]),
    ("How many seconds does the air cycle take before the green beacon comes on?", "abstain", []),
    ("What does an amber status flag mean?", "abstain", []),
    ("Which bus route stops closest to the observatory?", "abstain", []),
]

# Original, physical viewer page, printed label, one-based line and exact text.
TRUTH = {
    "purge lamp": [("guide", 1, "G-1", 3, "purge lamp: See ready light.")],
    "ready light": [("guide", 1, "G-1", 4, "ready light: a green beacon after the air cycle.")],
    "latch service": [("guide", 1, "G-1", 5, "latch service: See F21A.")],
    "inlet filter": [("guide", 2, "G-2", 2, "inlet filter: a mesh screen before the fan.")],
    "outlet filter": [("guide", 2, "G-2", 3, "outlet filter: a felt pad after the fan.")],
    "focus rail": [("guide", 2, "G-2", 4, "focus rail: the sliding track for the lens carriage.")],
    "lens cloth": [("guide", 3, "G-3", 2, "Use a dry lens cloth to clean the mirror.")],
    "F21A": [("atlas", 1, "S-1", 3, "Figure F21A: Closed latch."),
             ("atlas", 2, "S-2", 2, "Figure F21A (continued): Locking pin on the closed latch.")],
    "F21B": [("atlas", 3, "S-3", 2, "Figure F21B: Open latch.")],
    "I8": [("atlas", 3, "S-3", 3, "Image I8: Alignment target.")],
    "T7": [("atlas", 4, "S-4", 2, "Table T7: Service kit."),
           ("atlas", 4, "S-4", 3, "Lens caps 2"), ("atlas", 4, "S-4", 4, "Foam pads 3")],
    "status flag": [("atlas", 5, "8", 2, "Red status flag means service is due.")],
}
REDIRECT = {"purge lamp": ("SEE_ALSO", "ready light"), "latch service": ("REFERENCES", "F21A")}
