from __future__ import annotations
from datetime import datetime, timedelta, timezone

# Standard 120-year Vimshottari sequence. Interpretive conventions can differ by lineage.
DASHA_SEQUENCE = [
    ("Ketu", 7), ("Venus", 20), ("Sun", 6), ("Moon", 10),
    ("Mars", 7), ("Rahu", 18), ("Jupiter", 16), ("Saturn", 19), ("Mercury", 17),
]
NAKSHATRA_LORDS = [lord for lord, years in DASHA_SEQUENCE] * 3
NAKSHATRA_SPAN = 360.0 / 27.0
DAYS_PER_DASHA_YEAR = 365.25
TOTAL_YEARS = 120


def _add_dasha_years(start: datetime, years: float) -> datetime:
    return start + timedelta(days=years * DAYS_PER_DASHA_YEAR)


def calculate_vimshottari(moon_longitude: float, birth_datetime: datetime, mahadasha_count: int = 9) -> dict:
    """Calculate birth balance and upcoming Mahadasha/Antardasha periods.

    Convention: sidereal Moon longitude; 120-year Vimshottari cycle; 365.25-day
    dasha year; Antardasha order begins with the Mahadasha lord. Dates are UTC.
    """
    if not 1 <= mahadasha_count <= 27:
        raise ValueError("mahadasha_count must be between 1 and 27")
    if birth_datetime.tzinfo is None:
        raise ValueError("birth_datetime must be timezone-aware")
    lon = moon_longitude % 360.0
    nak_index = min(int(lon // NAKSHATRA_SPAN), 26)
    nak_start = nak_index * NAKSHATRA_SPAN
    elapsed_fraction = (lon - nak_start) / NAKSHATRA_SPAN
    remaining_fraction = 1.0 - elapsed_fraction
    first_lord = NAKSHATRA_LORDS[nak_index]
    seq_index = next(i for i, item in enumerate(DASHA_SEQUENCE) if item[0] == first_lord)
    first_years = DASHA_SEQUENCE[seq_index][1]
    balance_years = first_years * remaining_fraction
    birth_utc = birth_datetime.astimezone(timezone.utc)
    first_start = birth_utc - timedelta(days=(first_years - balance_years) * DAYS_PER_DASHA_YEAR)

    periods = []
    current_start = first_start
    for offset in range(mahadasha_count):
        lord, years = DASHA_SEQUENCE[(seq_index + offset) % len(DASHA_SEQUENCE)]
        current_end = _add_dasha_years(current_start, years)
        antardashas = []
        ad_start = current_start
        lord_idx = next(i for i, item in enumerate(DASHA_SEQUENCE) if item[0] == lord)
        for ad_offset in range(9):
            ad_lord, ad_years = DASHA_SEQUENCE[(lord_idx + ad_offset) % 9]
            ad_duration = years * ad_years / TOTAL_YEARS
            ad_end = _add_dasha_years(ad_start, ad_duration)
            if ad_end > birth_utc:
                antardashas.append({
                    "lord": ad_lord,
                    "start_utc": max(ad_start, birth_utc).isoformat(),
                    "end_utc": ad_end.isoformat(),
                    "duration_years": round(ad_duration, 6),
                    "ongoing_at_birth": ad_start <= birth_utc < ad_end,
                })
            ad_start = ad_end
        if current_end > birth_utc:
            periods.append({
                "lord": lord,
                "start_utc": max(current_start, birth_utc).isoformat(),
                "astronomical_period_start_utc": current_start.isoformat(),
                "end_utc": current_end.isoformat(),
                "full_duration_years": years,
                "balance_at_birth_years": round(balance_years, 6) if offset == 0 else None,
                "ongoing_at_birth": current_start <= birth_utc < current_end,
                "antardashas": antardashas,
            })
        current_start = current_end

    current_md = next((p for p in periods if p["ongoing_at_birth"]), None)
    current_ad = None
    if current_md:
        current_ad = next((a for a in current_md["antardashas"] if a["ongoing_at_birth"]), None)
    return {
        "system": "Vimshottari",
        "sequence_years": TOTAL_YEARS,
        "year_length_days": DAYS_PER_DASHA_YEAR,
        "birth_nakshatra_index": nak_index + 1,
        "birth_nakshatra_lord": first_lord,
        "nakshatra_elapsed_percent": round(elapsed_fraction * 100, 6),
        "first_mahadasha_balance_years": round(balance_years, 6),
        "current_mahadasha_at_birth": current_md["lord"] if current_md else None,
        "current_antardasha_at_birth": current_ad["lord"] if current_ad else None,
        "periods": periods,
        "convention_notes": [
            "Dasha start is derived from the sidereal Moon's progress through its birth nakshatra.",
            "Dasha year is fixed at 365.25 days for reproducible date arithmetic.",
            "This is a traditional timing calculation, not a scientifically validated prediction.",
        ],
    }
