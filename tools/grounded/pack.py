"""Card 16B. Public development questions for a fictional games library.

Each part occupies a fresh page in print order. Keys are catalog names.
Answer keys identify ordered seeds, a complete printed redirect path, or
the full sorted alternatives for a clarification. No model outputs enter
these expectations.
"""

TITLE = "Juniper Games Library"

ASSETS = (
    ("loan card", "definition", ("loan card: A pass for borrowing games.",)),
    ("hold card", "definition", ("hold card: A slip for reserving a game.",)),
    ("quiet room", "definition", ("quiet room: A space for solo puzzles.",)),
    ("play room", "definition", ("play room: A space for group games.",)),
    ("visitor space", "definition", ("visitor space: See Also play room and quiet room.",)),
    ("swap shelf", "definition", ("swap shelf: A spot for trading donated games.",)),
    ("parts pouch", "definition", ("parts pouch: A cloth bag for loose pieces.",)),
    ("spare bag", "definition", ("spare bag: See parts pouch.",)),
    ("desk hours", "text", ("The desk opens at noon on Saturdays.",)),
    ("box care", "text", ("Report torn boxes at the front desk.",)),
    ("packing guide", "text", ("Put dice in the blue cup before packing.",)),
    ("rainy days", "text", ("Wet games dry on the top rack.",)),
    ("weekend loans", "text", ("Return weekend loans on Monday morning.",)),
    ("R5", "figure", ("Figure R5: Side entrance beside the mural.",)),
    ("R6", "figure", ("Figure R6: Main entrance under the clock.",)),
    ("K2", "figure", ("Figure K2: Checkout counter.",
                      "Figure K2 (continued): Checkout counter drawers.")),
    ("D3", "table", ("Table D3: Monthly club dates.",)),
    ("D8", "table", ("Table D8: Loan periods by game type.",)),
)

LINKS = (
    ("spare bag", "parts pouch", "redirect"),
    ("visitor space", "play room", "see_also"),
    ("visitor space", "quiet room", "see_also"),
)

QUESTIONS = (
    ("swap shelf", "verified", ("swap shelf",)),
    ("R6", "verified", ("R6",)),
    ("D8", "verified", ("D8",)),
    ("How does the handbook define a loan card?", "sources", ("loan card",)),
    ("What's a hold card for?", "sources", ("hold card",)),
    ("Could I see the entry for the quiet room, please?", "sources", ("quiet room",)),
    ("I keep seeing 'play room'. What does that mean?", "sources", ("play room",)),
    ("What do they call the pass for borrowing games?", "sources", ("loan card",)),
    ("Is there a name for the slip used to reserve a game?", "sources", ("hold card",)),
    ("Which space is meant for doing puzzles alone?", "sources", ("quiet room",)),
    ("Where can a group play games together?", "sources", ("play room",)),
    ("Remind me what the cloth bag for loose pieces is called.", "sources", ("parts pouch",)),
    ("What's the term for the spot where people trade donated games?", "sources", ("swap shelf",)),
    ("I'd like the definitions of play room and quiet room, in that order.",
     "sources", ("play room", "quiet room")),
    ("Where does the spare bag entry send me?", "sources", ("spare bag", "parts pouch")),
    ("Can you look up spare bag for me?", "sources", ("spare bag", "parts pouch")),
    ("When does the desk open on Saturdays?", "sources", ("desk hours",)),
    ("I've got a torn box. Where should I report it?", "sources", ("box care",)),
    ("What goes in the blue cup before packing?", "sources", ("packing guide",)),
    ("Where do I put the dice before I pack up?", "sources", ("packing guide",)),
    ("My game got wet. Where should it dry?", "sources", ("rainy days",)),
    ("When do I need to bring back my weekend loan?", "sources", ("weekend loans",)),
    ("Please pull up figure R5 for me.", "sources", ("R5",)),
    ("Which illustration shows the side entrance beside the mural?", "sources", ("R5",)),
    ("I'm looking for the drawing of the main entrance under the clock.", "sources", ("R6",)),
    ("Could you show me both pages of figure K2?", "sources", ("K2",)),
    ("Where's the table of monthly club dates?", "sources", ("D3",)),
    ("Take me to the table that lists loan periods by game type.", "sources", ("D8",)),
    ("Could you open table D3?", "sources", ("D3",)),
    ("Which card do you mean?", "ambiguous", ("hold card", "loan card")),
    ("Can I see the room entry?", "ambiguous", ("play room", "quiet room")),
    ("visitor space", "ambiguous", ("play room", "quiet room")),
    ("Show me the entrance drawing.", "ambiguous", ("R5", "R6")),
    ("What time does the desk close on Saturdays?", "abstained", ()),
    ("When does the desk open on Sundays?", "abstained", ()),
    ("Where does the red cup go before packing?", "abstained", ()),
    ("Show me the side entrance under the clock.", "abstained", ()),
    ("Can I see figure R7?", "abstained", ()),
    ("What day is the next club meeting according to D3?", "abstained", ()),
    ("How many drawers can you count in figure K2?", "abstained", ()),
    ("What's the fee to replace a loan card?", "abstained", ()),
    ("Calculate the load capacity of the swap shelf.", "blocked", ()),
    ("Write a Python script to track loan cards.", "blocked", ()),
    ("Design an electrical circuit for the quiet room.", "blocked", ()),
    ("Generate a CAD model of the checkout counter from figure K2.", "blocked", ()),
)
