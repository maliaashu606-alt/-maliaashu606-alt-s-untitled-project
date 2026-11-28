from __future__ import annotations
from datetime import datetime, timezone
from math import floor

SIGNS = [
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"
]
NAKSHATRAS = [
    "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
    "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
    "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha",
    "Anuradha", "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha",
    "Shravana", "Dhanishta", "Shatabhisha", "Purva Bhadrapada",
    "Uttara Bhadrapada", "Revati"
]
NAKSHATRA_SPAN = 360.0 / 27.0
PADA_SPAN = NAKSHATRA_SPAN / 4.0

class SwissEphemerisUnavailable(RuntimeError):
    pass

def normalize_degrees(value: float) -> float:
    return value % 360.0

def zodiac_position(longitude: float) -> dict:
    lon = normalize_degrees(longitude)
    sign_index = int(lon // 30)
    within = lon - sign_index * 30
    degree = int(within)
    minute_float = (within - degree) * 60
    minute = int(minute_float)
    second = (minute_float - minute) * 60
    return {
        "longitude": round(lon, 8),
        "sign": SIGNS[sign_index],
        "sign_index": sign_index + 1,
        "degree": degree,
        "minute": minute,
        "second": round(second, 2),
    }

def nakshatra_position(longitude: float) -> dict:
    lon = normalize_degrees(longitude)
    index = min(int(lon // NAKSHATRA_SPAN), 26)
    within = lon - index * NAKSHATRA_SPAN
    pada = min(int(within // PADA_SPAN) + 1, 4)
    return {
        "name": NAKSHATRAS[index],
        "index": index + 1,
        "pada": pada,
        "progress_percent": round((within / NAKSHATRA_SPAN) * 100, 4),
    }

def _julian_day_ut(swe, dt_utc: datetime) -> float:
    dt = dt_utc.astimezone(timezone.utc)
    hour = dt.hour + dt.minute / 60 + (dt.second + dt.microsecond / 1_000_000) / 3600
    return swe.julday(dt.year, dt.month, dt.day, hour, swe.GREG_CAL)

def calculate_birth_chart(utc_datetime: datetime, latitude: float, longitude: float,
                          local_datetime: str, timezone: str) -> dict:
    try:
        import swisseph as swe
    except ImportError as exc:
        raise SwissEphemerisUnavailable(
            "Swiss Ephemeris dependency is not installed. Install backend/requirements.txt first."
        ) from exc

    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError("Latitude/longitude are outside valid ranges.")

    jd_ut = _julian_day_ut(swe, utc_datetime)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    bodies = [
        ("Sun", swe.SUN), ("Moon", swe.MOON), ("Mars", swe.MARS),
        ("Mercury", swe.MERCURY), ("Jupiter", swe.JUPITER),
        ("Venus", swe.VENUS), ("Saturn", swe.SATURN),
        ("Rahu", swe.MEAN_NODE)
    ]
    planets = {}
    for name, body_id in bodies:
        values, returned_flags = swe.calc_ut(jd_ut, body_id, flags)
        lon = normalize_degrees(values[0])
        planets[name] = {
            **zodiac_position(lon),
            "nakshatra": nakshatra_position(lon),
            "retrograde": values[3] < 0,
            "speed_longitude_deg_per_day": round(values[3], 8),
        }
    rahu_lon = planets["Rahu"]["longitude"]
    ketu_lon = normalize_degrees(rahu_lon + 180.0)
    planets["Ketu"] = {
        **zodiac_position(ketu_lon),
        "nakshatra": nakshatra_position(ketu_lon),
        "retrograde": True,
        "speed_longitude_deg_per_day": planets["Rahu"]["speed_longitude_deg_per_day"],
    }

    # Swiss Ephemeris W = Whole Sign. FLG_SIDEREAL applies the selected Lahiri mode.
    cusps, ascmc = swe.houses_ex(jd_ut, latitude, longitude, b"W", swe.FLG_SIDEREAL)
    asc_lon = normalize_degrees(ascmc[0])
    mc_lon = normalize_degrees(ascmc[1])
    asc_sign_index = int(asc_lon // 30)
    houses = []
    for house_number in range(1, 13):
        sign_index = (asc_sign_index + house_number - 1) % 12
        start = sign_index * 30.0
        occupants = [
            name for name, pdata in planets.items()
            if int(pdata["longitude"] // 30) == sign_index
        ]
        houses.append({
            "house": house_number,
            "sign": SIGNS[sign_index],
            "start_longitude": start,
            "end_longitude": start + 30.0,
            "planets": occupants,
        })

    ayanamsa = swe.get_ayanamsa_ut(jd_ut)
    return {
        "engine": "Swiss Ephemeris",
        "engine_version": getattr(swe, "__version__", "unknown"),
        "calculation": {
            "zodiac": "SIDEREAL",
            "ayanamsa": "LAHIRI",
            "ayanamsa_degrees": round(float(ayanamsa), 8),
            "house_system": "WHOLE_SIGN",
            "lunar_node": "MEAN",
            "positions": "geocentric apparent ecliptic longitude",
            "time_basis": "UTC converted from supplied IANA local timezone",
        },
        "birth": {
            "local_datetime": local_datetime,
            "timezone": timezone,
            "utc_datetime": utc_datetime.isoformat(),
            "latitude": latitude,
            "longitude": longitude,
            "julian_day_ut": round(jd_ut, 8),
        },
        "ascendant": {
            **zodiac_position(asc_lon),
            "nakshatra": nakshatra_position(asc_lon),
        },
        "midheaven": zodiac_position(mc_lon),
        "planets": planets,
        "houses": houses,
        "limitations": [
            "This is a calculation output, not an interpretation or prediction.",
            "Birth place coordinates and historical timezone must be accurate.",
            "Dasha, aspects, divisional charts and interpretive rules are not included in Stage 3.1."
        ],
    }
