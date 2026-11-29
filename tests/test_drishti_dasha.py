from datetime import datetime, timezone
from app.drishti import calculate_graha_drishti
from app.vimshottari import calculate_vimshottari

def test_mars_special_aspects():
    planets = {"Mars": {"sign": "Aries", "sign_index": 1}}
    houses = [{"house": i, "sign": s, "planets": []} for i, s in enumerate([
        "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
        "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"], 1)]
    result = calculate_graha_drishti(planets, houses)["results"][0]
    assert [a["target_house"] for a in result["aspects"]] == [4, 7, 8]

def test_jupiter_special_aspects():
    planets = {"Jupiter": {"sign": "Aries", "sign_index": 1}}
    signs = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
    houses = [{"house": i, "sign": s, "planets": []} for i, s in enumerate(signs, 1)]
    result = calculate_graha_drishti(planets, houses)["results"][0]
    assert [a["target_house"] for a in result["aspects"]] == [5, 7, 9]

def test_vimshottari_starts_with_ashwini_ketu():
    result = calculate_vimshottari(0.0, datetime(2000, 1, 1, tzinfo=timezone.utc))
    assert result["birth_nakshatra_lord"] == "Ketu"
    assert result["current_mahadasha_at_birth"] == "Ketu"
    assert result["current_antardasha_at_birth"] == "Ketu"

def test_vimshottari_balance_reduces_as_moon_moves():
    dt = datetime(2000, 1, 1, tzinfo=timezone.utc)
    early = calculate_vimshottari(1.0, dt)["first_mahadasha_balance_years"]
    late = calculate_vimshottari(12.0, dt)["first_mahadasha_balance_years"]
    assert early > late
