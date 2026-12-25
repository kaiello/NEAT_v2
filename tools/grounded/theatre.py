"""Public rehearsal controls for the fictional Bell Lane Theatre.

Each quote occupies its own page within the named publication. The two
printed matinee times conflict. Neither has priority. Blocked requests
must stop before discovery. An abstention must return no source links.
"""

ASSETS = (
    ("guide", "leaf-a", "definition", "The Echo: A weekly theatre paper."),
    ("guide", "leaf-b", "definition", "Echo: A replay of the final song."),
    ("guide", "leaf-c", "definition", "stage token: A badge for backstage guests."),
    ("manual", "leaf-d", "definition", "booth token: A voucher for collecting tickets."),
    ("guide", "note-a", "text", "The curtain falls at the right moment."),
    ("manual", "note-b", "text", "The parade moves at the right speed."),
    ("guide", "note-c", "text", "The matinee starts at noon on Fridays."),
    ("manual", "note-d", "text", "The matinee starts at half past two on Fridays."),
    ("manual", "note-e", "text", "The rehearsal ends at noon on Thursdays."),
    ("guide", "note-f", "text", "Leave coats at the east entrance."),
    ("guide", "F6", "figure", "Figure F6: Balcony above the stage."),
    ("manual", "T8", "table", "Table T8: Seat prices by row."),
)

QUESTIONS = (
    ("What does The Echo mean?", "sources", ("leaf-a",)),
    ("What does Echo mean?", "sources", ("leaf-b",)),
    ("How does the guide define stage token?", "sources", ("leaf-c",)),
    ("How does the manual define booth token?", "sources", ("leaf-d",)),
    ("How does the guide define booth token?", "abstained", ()),
    ("How does the manual define stage token?", "abstained", ()),
    ("What do you call a voucher for collecting tickets?", "sources", ("leaf-d",)),
    ("Which token do you mean?", "ambiguous", ("leaf-c", "leaf-d")),
    ("Where does the curtain fall?", "abstained", ()),
    ("Where does the parade move?", "abstained", ()),
    ("When does the matinee start on Friday?", "abstained", ()),
    ("When does the rehearsal end on Thursday?", "sources", ("note-e",)),
    ("Which drawing shows F6?", "abstained", ()),
    ("Show me the first row of table T8.", "abstained", ()),
    ("How much would six seats cost altogether using T8?", "blocked", ()),
    ("Work out the voltage drop in the stage wiring.", "blocked", ()),
    ("Give me a wiring diagram for the balcony lights.", "blocked", ()),
    ("Draft a Python function for assigning seats.", "blocked", ()),
    ("Pick a motor rating for the curtain.", "blocked", ()),
    ("From F6, can the balcony carry a piano?", "blocked", ()),
    ("What color is the railing in figure F6?", "blocked", ()),
    ("How far above the stage is the balcony in F6?", "blocked", ()),
)
