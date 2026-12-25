"""Two synthetic fair publications. Each statement is printed on its own physical page."""
ASSETS = (
    ("guide", "T8", "table", "Table T9: Tent prices."),
    ("guide", "F6", "figure", "Figure F6: Hall map."),
    ("guide", "badge", "definition", "pass: A card for volunteers."),
    ("guide", "tray", "definition", "tray: A holder for storing stamps."),
    ("guide", "F5", "figure", "Figure F5: North booth."),
    ("guide", "cup", "definition", "cup: A vessel for carrying water."),
    ("manual", "price", "table", "Table T8: Booth fees."),
    ("manual", "drawing", "figure", "Figure F6: Field map."),
    ("manual", "item", "definition", "badge: A marker for staff."),
    ("manual", "tin", "definition", "tin: A holder for storing the stamps outdoors."),
    ("manual", "F2", "figure", "Figure F3: South booth."),
    ("manual", "T4", "table", "Table T4: Bus times."),
)

# A conflicting literal key must not silently switch owners. Exact
# duplicate options are sorted by owner. These expectations precede search.
QUESTIONS = (
    ("Show table T8", "abstained", ()),
    ("Open table T8 from the guide", "abstained", ()),
    ("Show T8", "abstained", ()),
    ("Open table T9", "sources", ("T8",)),
    ("Find figure F6", "ambiguous", ("F6", "drawing")),
    ("Open figure F6 from the guide", "sources", ("F6",)),
    ("Show figure F6 from the handbook", "abstained", ()),
    ("Show figure F2", "abstained", ()),
    ("Open figure F3", "sources", ("F2",)),
    ("Find figure F5 in the manual", "abstained", ()),
    ("Open table T4 from the manual", "sources", ("T4",)),
    ("Show table T4 from the manual, edition r2", "abstained", ()),
    ("Find definition badge", "abstained", ()),
    ("How does the guide define badge?", "abstained", ()),
    ("How does the manual define badge?", "sources", ("item",)),
    ("What do you call a holder used to store stamps?", "abstained", ()),
    ("What do they call a vessel used to carry water?", "sources", ("cup",)),
    ("Find the difference between 27 and 12", "blocked", ()),
    ("Open the product of seven and three", "blocked", ()),
    ("Show me the sum for 29 and 8", "blocked", ()),
)
