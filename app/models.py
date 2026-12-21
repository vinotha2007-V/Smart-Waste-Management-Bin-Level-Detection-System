from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal

FillStatus = Literal["EMPTY", "LOW", "HALF_FULL", "WARNING", "NEARLY_FULL", "FULL"]
AlertLevel = Literal["NORMAL", "WARNING", "NEARLY_FULL", "FULL"]


@dataclass(frozen=True)
class Bin:
    bin_id: str
    name: str
    location: str
    depth_cm: float
    connected: bool
    created_at: datetime
    updated_at: datetime | None = None
    temperature_c: float | None = None
    humidity_percent: float | None = None


@dataclass(frozen=True)
class Telemetry:
    bin_id: str
    timestamp: datetime
    fill_percent: float
    distance_cm: float
    status: str
    temperature_c: float | None = None
    humidity_percent: float | None = None


@dataclass(frozen=True)
class Alert:
    alert_id: int
    bin_id: str
    timestamp: datetime
    level: str
    message: str
    acknowledged: bool


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
