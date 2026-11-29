from __future__ import annotations

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
]
# Parashari graha drishti by whole-sign counting. All seven classical planets
# have the 7th aspect; Mars also 4th/8th, Jupiter 5th/9th, Saturn 3rd/10th.
# Rahu/Ketu special aspects are intentionally omitted because traditions differ.
SPECIAL_ASPECTS = {"Mars": [4, 7, 8], "Jupiter": [5, 7, 9], "Saturn": [3, 7, 10]}
CLASSICAL_PLANETS = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def calculate_graha_drishti(planets: dict, houses: list[dict]) -> dict:
    house_by_sign = {h["sign"]: h["house"] for h in houses}
    results = []
    for planet in CLASSICAL_PLANETS:
        if planet not in planets:
            continue
        source_sign_index = planets[planet]["sign_index"]
        offsets = SPECIAL_ASPECTS.get(planet, [7])
        aspects = []
        for count in offsets:
            target_sign_index = ((source_sign_index - 1 + count - 1) % 12)
            target_sign = SIGNS[target_sign_index]
            target_house = house_by_sign.get(target_sign)
            occupants = next((h["planets"] for h in houses if h["house"] == target_house), [])
            aspects.append({
                "count_from_planet": count,
                "target_sign": target_sign,
                "target_house": target_house,
                "planets_in_target_house": [p for p in occupants if p != planet],
            })
        results.append({"planet": planet, "from_sign": planets[planet]["sign"], "aspects": aspects})
    return {
        "method": "Parashari whole-sign graha drishti",
        "included_planets": CLASSICAL_PLANETS,
        "rahu_ketu_special_aspects": "not included; tradition-dependent",
        "results": results,
    }
