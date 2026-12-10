"""Source of truth for evals/golden_set.jsonl. Edit here, then re-run."""
import json
from pathlib import Path

# (question, expected answer, exact-match strings or None, source doc, evidence substring)
# "a|b" in an exact string means either form is accepted.
CASES = [
    ("In what year was Kestrel Ridge Observatory founded?", "1962", ["1962"], "overview.md", "founded in 1962"),
    ("Who founded the observatory?", "Astronomer Wilhelmina Dray", ["Wilhelmina Dray"], "overview.md", "Wilhelmina Dray"),
    ("What is the elevation of the observatory?", "2,340 metres", ["2340"], "overview.md", "2,340 metres"),
    ("What happened in 1987, and what survived it?", "A wildfire destroyed the original dormitory, but the telescope domes survived.", None, "overview.md", "wildfire destroyed"),
    ("Who is the current director of the observatory?", "Dr. Imelda Raske", ["Raske"], "overview.md", "current director"),
    ("What is the annual operating budget?", "4.2 million dollars", ["4.2"], "overview.md", "4.2 million"),
    ("How large is the primary mirror of the Meridian Telescope?", "2.5 metres", ["2.5"], "telescopes.md", "2.5 metre primary mirror"),
    ("What is the resolving power of the HEXA spectrograph?", "48,000", ["48000"], "telescopes.md", "resolving power of 48,000"),
    ("What is the Corvid Survey Camera used for?", "It scans the whole visible sky every three nights looking for near-Earth asteroids.", None, "telescopes.md", "scans the whole visible sky"),
    ("How often is the Meridian primary mirror re-aluminised?", "Every 24 months", ["24 months|two years|2 years"], "telescopes.md", "every 24 months"),
    ("To what temperature is the HEXA detector cooled?", "Minus 110 degrees Celsius", ["110"], "telescopes.md", "minus 110 degrees"),
    ("What is the Dray Reflector used for today?", "Only for public outreach nights.", None, "telescopes.md", "public outreach nights"),
    ("On which days is the visitor centre closed?", "Mondays and Tuesdays", ["Monday", "Tuesday"], "visitor-guide.md", "closed on Mondays and Tuesdays"),
    ("How much does an adult day ticket cost?", "12 dollars", ["12"], "visitor-guide.md", "Adult day tickets cost 12"),
    ("How many guests can attend a stargazing night?", "40", ["40"], "visitor-guide.md", "limited to 40 guests"),
    ("Why are only red lights allowed after dark?", "Because red light preserves night vision.", None, "visitor-guide.md", "preserve night vision"),
    ("Is the Dray dome wheelchair accessible?", "No. It is reached by 31 steps and has no lift.", None, "visitor-guide.md", "31 steps"),
    ("Above what wind speed must the domes be closed?", "65 kilometres per hour", ["65"], "safety.md", "65 kilometres per hour"),
    ("Where are oxygen cylinders kept?", "In the lobby of Harlow Lodge and in the Meridian control room.", ["Harlow Lodge", "control room"], "safety.md", "Oxygen cylinders"),
    ("What is required before anyone fills a dewar with liquid nitrogen?", "Staff must have completed the cryogen course, two people must be present, and an oxygen monitor must be on.", None, "safety.md", "Two people must be present"),
    ("What is the on-site emergency extension?", "4444", ["4444"], "safety.md", "extension is 4444"),
    ("How many near-Earth asteroids has the Corvid programme discovered?", "217", ["217"], "research.md", "discovered 217"),
    ("What is the orbital period of Kestrel-3b?", "11.4 days", ["11.4"], "research.md", "every 11.4 days"),
    ("What are the deadlines for telescope time proposals?", "31 March and 30 September", ["March", "September"], "research.md", "31 March and 30 September"),
    ("How long does observation data stay private?", "12 months, after which it becomes public.", ["12 months|one year|1 year|twelve months"], "research.md", "private to the proposing team"),
    ("What time does the shuttle depart on stargazing nights?", "19:15", ["19:15|7:15"], "shuttle-service.md", "departs at 19:15"),
    ("How much does a star chart cost in the gift shop?", "8 dollars", ["8"], "gift-shop.md", "star chart costs 8"),
    ("What was the lowest temperature recorded at the weather station?", "Minus 27 degrees Celsius", ["27"], "weather-station.pdf", "minus 27 degrees"),
    ("How many clear nights does the summit average per year?", "212", ["212"], "weather-station.pdf", "212 clear nights"),
    ("When are the weather station sensors calibrated, and by whom?", "Every April, by the engineering team.", None, "weather-station.pdf", "every April"),
]

if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "evals" / "golden_set.jsonl"
    rows = [
        {"id": f"q{i:02d}", "type": "factual" if exact else "open", "question": q, "expected": expected,
         "exact": exact, "source": source, "evidence": evidence}
        for i, (q, expected, exact, source, evidence) in enumerate(CASES, 1)
    ]
    target.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    print(f"wrote {len(rows)} cases to {target}")
