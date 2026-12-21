import random
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable

from .config import BinConfig
from .models import Telemetry, utc_now
from .sensor import simulate_sensor_reading, validate_fill_percent


@dataclass
class BinState:
    config: BinConfig
    fill_percent: float
    temperature_c: float
    humidity_percent: float
    last_seen: datetime
    connected: bool
    last_data_at: datetime | None = None


class BinSimulator:
    def __init__(self, bins: tuple[BinConfig, ...], rng: random.Random | None = None):
        self.rng = rng or random.Random()
        self.states = {
            item.bin_id: BinState(item, item.initial_fill_percent, item.temperature,
                                  item.humidity, utc_now(), item.connected)
            for item in bins
        }

    def update(self, bin_id: str, now: datetime | None = None) -> Telemetry:
        state = self.states[bin_id]
        current = now or utc_now()
        if self.rng.random() < 0.015:
            state.connected = False
        elif self.rng.random() < 0.12:
            state.connected = True
        if not state.connected:
            state.last_seen = current
            raise ConnectionError(f"{bin_id} is offline")
        previous_seen = state.last_data_at or state.last_seen
        elapsed_hours = max(0, (current - previous_seen).total_seconds() / 3600)
        state.fill_percent = validate_fill_percent(
            state.fill_percent + self.rng.uniform(-0.1, 0.1) + state.config.fill_rate_percent_per_hour * elapsed_hours / 24
        )
        state.temperature_c += self.rng.uniform(-0.2, 0.2)
        state.humidity_percent = min(100, max(0, state.humidity_percent + self.rng.uniform(-0.5, 0.5)))
        distance, fill, status = simulate_sensor_reading(state.fill_percent, state.config.bin_depth_cm, rng=self.rng)
        state.last_seen = current
        state.last_data_at = current
        return Telemetry(bin_id, current, fill, distance, status, round(state.temperature_c, 2), round(state.humidity_percent, 2))

    def update_all(self) -> list[Telemetry]:
        return [self.update(bin_id) for bin_id in self.states]

    def payload_for(self, telemetry: Telemetry, bin_name: str | None = None) -> dict[str, Any]:
        state = self.states[telemetry.bin_id]
        return {
            "bin_id": telemetry.bin_id,
            "name": bin_name or state.config.name,
            "location": state.config.location,
            "timestamp": telemetry.timestamp.astimezone(timezone.utc).isoformat(),
            "fill_percent": telemetry.fill_percent,
            "distance_cm": telemetry.distance_cm,
            "status": telemetry.status,
            "temperature_c": telemetry.temperature_c,
            "humidity_percent": telemetry.humidity_percent,
            "source": "software_simulation",
        }
