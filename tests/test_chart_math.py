from app.vedic_chart import zodiac_position, nakshatra_position, normalize_degrees

def test_degree_normalization():
    assert normalize_degrees(370) == 10
    assert normalize_degrees(-10) == 350

def test_zodiac_position():
    p = zodiac_position(0)
    assert p["sign"] == "Aries"
    assert p["degree"] == 0
    p = zodiac_position(45.5)
    assert p["sign"] == "Taurus"
    assert p["degree"] == 15
    assert p["minute"] == 30

def test_nakshatra_boundaries():
    assert nakshatra_position(0)["name"] == "Ashwini"
    assert nakshatra_position(0)["pada"] == 1
    assert nakshatra_position(13 + 20/60)["name"] == "Bharani"
    assert nakshatra_position(360)["name"] == "Ashwini"

def test_last_nakshatra():
    assert nakshatra_position(359.999)["name"] == "Revati"
