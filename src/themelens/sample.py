from __future__ import annotations

from .models import Response

# Planted sample: six seed themes plus an emergent export theme, two
# periods, two segments, and a few contact details that must be redacted.
_ROWS: tuple[tuple[str, str, str, str, float], ...] = (
    # pricing, mostly negative, grows in the second period
    ("pricing", "free", "2026-10", "The price went up again and the billing charge feels expensive for a small team.", 4),
    ("pricing", "free", "2026-10", "Pricing is confusing, the invoice never matches the plan cost I expected.", 3),
    ("pricing", "pro", "2026-10", "Good value overall, the discount made the subscription cost easy to justify.", 8),
    ("pricing", "free", "2026-11", "Another price increase. The monthly fee is now too expensive, reach me at sam@example.com about a refund.", 2),
    ("pricing", "free", "2026-11", "Billing charged me twice this month and the refund process is painful.", 2),
    ("pricing", "pro", "2026-11", "The new pricing tiers are clear and the annual discount is great.", 9),
    ("pricing", "free", "2026-11", "Cost keeps climbing while the plan adds nothing. Expensive and frustrating.", 3),
    ("pricing", "free", "2026-11", "Please explain the invoice fee, the charge on my bill makes no sense.", 4),
    # onboarding
    ("onboarding", "free", "2026-10", "Signup was smooth and the setup guide got our team started in minutes.", 9),
    ("onboarding", "pro", "2026-10", "Onboarding tutorial is clear, welcome flow made first setup easy.", 9),
    ("onboarding", "free", "2026-10", "Install took forever and the first setup steps were confusing.", 4),
    ("onboarding", "free", "2026-11", "The welcome guide is helpful, activation felt simple and fast.", 8),
    ("onboarding", "pro", "2026-11", "Setup stalled at the invite step, onboarding needs a better tutorial.", 5),
    ("onboarding", "free", "2026-11", "Great first run experience, signup to started in one sitting.", 9),
    # performance
    ("performance", "pro", "2026-10", "Pages load fast now, speed improved a lot this month.", 9),
    ("performance", "free", "2026-10", "The dashboard is slow, loading takes ages and clicks lag badly.", 3),
    ("performance", "pro", "2026-11", "Search feels fast and latency is low even on big workspaces.", 8),
    ("performance", "free", "2026-11", "Slow loading again, the app will freeze and timeout on reports.", 2),
    ("performance", "pro", "2026-11", "Performance is solid, load times are quick across the board.", 8),
    # support
    ("support", "free", "2026-10", "Support agent answered my ticket quickly and resolved everything. Call me at 555-014-2288 if needed.", 10),
    ("support", "pro", "2026-10", "Help chat response was friendly and the agent solved it in one go.", 9),
    ("support", "free", "2026-11", "Support never replied to my email, ticket sat open for a week.", 2),
    ("support", "pro", "2026-11", "Excellent support, fast answer and the agent followed up after.", 10),
    ("support", "free", "2026-11", "Waiting on support again, chat response is slow and unhelpful.", 3),
    # reliability
    ("reliability", "pro", "2026-10", "The app crashed twice and sync lost my edits, data gone.", 2),
    ("reliability", "free", "2026-10", "A bug broke exports and the error message gave no clue.", 3),
    ("reliability", "pro", "2026-11", "No crashes this month, sync is reliable and nothing is lost.", 8),
    ("reliability", "free", "2026-11", "Another outage, the service was down and my data failed to save.", 2),
    # usability
    ("usability", "free", "2026-10", "The interface is intuitive, navigation is simple and buttons are clear.", 9),
    ("usability", "pro", "2026-10", "Dashboard layout is clunky, finding settings is confusing.", 4),
    ("usability", "free", "2026-11", "Clean design, the new layout makes navigation easy.", 8),
    ("usability", "pro", "2026-11", "Interface feels polished and the dashboard is simple to scan.", 9),
    # emergent: export formats, no seed keywords on purpose
    ("emergent", "pro", "2026-10", "Need spreadsheet export of quarterly numbers for finance review meetings.", 6),
    ("emergent", "pro", "2026-11", "Spreadsheet export would help finance reconcile quarterly numbers faster.", 6),
    ("emergent", "free", "2026-11", "Export to spreadsheet for quarterly finance numbers is still missing.", 5),
    ("emergent", "pro", "2026-11", "Finance keeps asking for spreadsheet export of the quarterly numbers.", 6),
)


def sample_responses() -> list[Response]:
    return [
        Response(
            response_id=f"s{index:02d}",
            text=text,
            segment=segment,
            period=period,
            rating=rating,
        )
        for index, (_, segment, period, text, rating) in enumerate(_ROWS, start=1)
    ]


def sample_labels() -> list[str]:
    return [row[0] for row in _ROWS]
