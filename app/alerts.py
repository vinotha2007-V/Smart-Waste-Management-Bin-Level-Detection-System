from .models import AlertLevel
from .sensor import validate_fill_percent

LEVEL_NAMES = {"NORMAL": "Normal", "WARNING": "Warning", "NEARLY_FULL": "Nearly Full", "FULL": "Full"}


def alert_level_for_fill(fill_percent: float) -> AlertLevel:
    fill = validate_fill_percent(fill_percent)
    if fill >= 100:
        return "FULL"
    if fill >= 80:
        return "NEARLY_FULL"
    if fill >= 50:
        return "WARNING"
    return "NORMAL"


class AlertEngine:
    def __init__(self):
        self.active_levels: dict[str, str] = {}

    def evaluate(self, bin_id: str, fill_percent: float) -> str | None:
        level = alert_level_for_fill(fill_percent)
        previous = self.active_levels.get(bin_id)
        if level == "NORMAL":
            if previous and previous != "NORMAL":
                self.active_levels.pop(bin_id, None)
                return "RESOLVED"
            return None
        if level != previous:
            self.active_levels[bin_id] = level
            return level
        return None

    def sensor_error(self, bin_id: str) -> str:
        return "SENSOR_ERROR"

    def offline(self, bin_id: str) -> str:
        return "OFFLINE"

    def message_for(self, level: str, bin_name: str, fill_percent: float) -> str:
        if level == "RESOLVED":
            return f"{bin_name} returned below the warning threshold at {fill_percent:.1f}% fill."
        if level == "SENSOR_ERROR":
            return f"Invalid sensor reading received for {bin_name}."
        if level == "OFFLINE":
            return f"{bin_name} stopped sending telemetry."
        return f"{bin_name} reached {LEVEL_NAMES[level]} status at {fill_percent:.1f}% fill."

    def restore_levels(self, levels: dict[str, str]) -> None:
        self.active_levels = {key: value for key, value in levels.items() if value != "NORMAL"}
