from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .vedic_chart import calculate_birth_chart, SwissEphemerisUnavailable
from .drishti import calculate_graha_drishti
from .vimshottari import calculate_vimshottari

app = FastAPI(
    title="Dharma AI Astrology API",
    version="0.2.0",
    description="Stage 3: sidereal planetary positions, whole-sign houses, Parashari graha drishti and Vimshottari dasha."
)

# Temporary open CORS for frontend integration/testing. Restrict origins before production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

class BirthChartRequest(BaseModel):
    birth_datetime: datetime = Field(
        description="Local birth date/time, e.g. 2000-12-16T13:00:00. Do not include a UTC offset when timezone is supplied separately."
    )
    timezone: str = Field(default="Asia/Kolkata", description="IANA timezone, e.g. Asia/Kolkata")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    ayanamsa: str = Field(default="LAHIRI")
    house_system: str = Field(default="WHOLE_SIGN")
    node_type: str = Field(default="MEAN")

@app.get("/")
def root():
    return {"app": "Dharma AI Astrology API", "stage": "3.2", "status": "running"}

@app.get("/health")
def health():
    return {"status": "ok", "module": "vedic-planetary-engine", "version": "0.2.0"}

@app.post("/api/v1/astrology/birth-chart")
def birth_chart(payload: BirthChartRequest):
    if payload.ayanamsa.upper() != "LAHIRI":
        raise HTTPException(status_code=422, detail="Stage 3.1 currently supports Lahiri ayanamsa only.")
    if payload.house_system.upper() != "WHOLE_SIGN":
        raise HTTPException(status_code=422, detail="Stage 3.1 currently supports Whole Sign houses only.")
    if payload.node_type.upper() != "MEAN":
        raise HTTPException(status_code=422, detail="Stage 3.1 currently supports Mean Rahu/Ketu only.")
    try:
        tz = ZoneInfo(payload.timezone)
    except ZoneInfoNotFoundError:
        raise HTTPException(status_code=422, detail="Unknown IANA timezone. Example: Asia/Kolkata.")
    local_dt = payload.birth_datetime
    if local_dt.tzinfo is not None:
        raise HTTPException(status_code=422, detail="Send local birth_datetime without UTC offset; provide timezone separately.")
    local_dt = local_dt.replace(tzinfo=tz)
    utc_dt = local_dt.astimezone(ZoneInfo("UTC"))
    try:
        return calculate_birth_chart(
            utc_datetime=utc_dt,
            latitude=payload.latitude,
            longitude=payload.longitude,
            local_datetime=local_dt.isoformat(),
            timezone=payload.timezone,
        )
    except SwissEphemerisUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Chart calculation failed: {exc}")


@app.post("/api/v1/astrology/graha-drishti")
def graha_drishti(payload: BirthChartRequest):
    chart = birth_chart(payload)
    return {"birth": chart["birth"], "drishti": calculate_graha_drishti(chart["planets"], chart["houses"])}

@app.post("/api/v1/astrology/vimshottari-dasha")
def vimshottari_dasha(payload: BirthChartRequest):
    chart = birth_chart(payload)
    birth_utc = datetime.fromisoformat(chart["birth"]["utc_datetime"])
    dasha = calculate_vimshottari(chart["planets"]["Moon"]["longitude"], birth_utc)
    return {"birth": chart["birth"], "moon": chart["planets"]["Moon"], "vimshottari": dasha}

@app.post("/api/v1/astrology/complete-analysis")
def complete_analysis(payload: BirthChartRequest):
    chart = birth_chart(payload)
    birth_utc = datetime.fromisoformat(chart["birth"]["utc_datetime"])
    chart["graha_drishti"] = calculate_graha_drishti(chart["planets"], chart["houses"])
    chart["vimshottari"] = calculate_vimshottari(chart["planets"]["Moon"]["longitude"], birth_utc)
    return chart
