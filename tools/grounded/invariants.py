"""R34–R39. Public synthetic member for type, competition and preflight invariants."""

ASSETS = (
    ("guide", "day pass", "definition", "day pass: A card for visitors."),
    ("manual", "other-key", "definition", "day pass: A receipt for lunch."),
    ("guide", "label-a", "definition", "post box: A bin for storing letters."),
    ("manual", "label-b", "definition", "office box: A bin for storing letters indoors."),
    ("manual", "label-c", "definition", "gift bag: A sack for carrying presents."),
    ("guide", "bell-one", "text", "Events at the hall start at noon on Fridays."),
    ("manual", "bell-two", "text", "Events at hall start at five on Fridays."),
    ("guide", "bus-one", "text", "The bus stops at the west gate."),
    ("guide", "fare", "table", "Table T8: Ticket prices."),
    ("manual", "window", "figure", "Figure F6: Booth beside the park."),
    ("guide", "bell-three", "text", "The exhibit ends at sunset on Sundays."),
    ("manual", "box", "definition", "box: A plain container."),
)

QUESTIONS = (
    ("Find 12 + 6.", "blocked", ()),
    ("Find the sum of 12 and 6.", "blocked", ()),
    ("Find the number of seats visible in F6.", "blocked", ()),
    ("Find the count of signs in the drawing.", "blocked", ()),
    ("Find the entry in table fare.", "blocked", ()),
    ("Show the entry in fare.", "blocked", ()),
    ("Open fare.", "verified", ("fare",)),
    ("When do events at the hall start on Fridays?", "abstained", ()),
    ("What do you call a bin used to store letters?", "abstained", ()),
    ("What do you call a sack used to carry presents?", "sources", ("label-c",)),
    ("What is day pass?", "ambiguous", ("day pass", "other-key")),
    ("day pass", "ambiguous", ("day pass", "other-key")),
    ("Find day pass.", "ambiguous", ("day pass", "other-key")),
    ("How does the guide define day pass?", "sources", ("day pass",)),
    ("How does the manual define day pass?", "sources", ("other-key",)),
    ("How does the manual define post box?", "abstained", ()),
    ("Where does the bus stop?", "sources", ("bus-one",)),
    ("When does the exhibit end on Sunday?", "sources", ("bell-three",)),
    ("What does gift bag mean?", "sources", ("label-c",)),
    ("Open window.", "verified", ("window",)),
)
