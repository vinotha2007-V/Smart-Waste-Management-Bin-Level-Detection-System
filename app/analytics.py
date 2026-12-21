from datetime import datetime, timezone
from typing import Any

from .sensor import validate_fill_percent


def estimate_time_to_full(series: list[dict[str, Any]], current_fill: float) -> float | None:
    points = []
    for point in series[-20:]:
        try:
            timestamp = datetime.fromisoformat(point["timestamp"])
            fill = validate_fill_percent(point["fill_percent"])
            points.append((timestamp.timestamp(), fill))
        except (KeyError, TypeError, ValueError):
            continue
    if len(points) < 2:
        return None
    first_time, first_fill = points[0]
    last_time, last_fill = points[-1]
    elapsed_hours = (last_time - first_time) / 3600
    change = last_fill - first_fill
    if elapsed_hours <= 0 or change <= 0:
        return None
    remaining = 100 - validate_fill_percent(current_fill)
    if remaining <= 0:
        return 0.0
    return round(remaining / (change / elapsed_hours), 2)


def build_analytics(bins: list[dict[str, Any]], telemetry: list[dict[str, Any]], alerts: list[dict[str, Any]]) -> dict[str, Any]:
    fills = [float(bin_data["latest_fill_percent"]) for bin_data in bins]
    connected = [bin_data for bin_data in bins if bin_data.get("connected")]
    status_counts: dict[str, int] = {}
    for item in telemetry[-500:]:
        status_counts[item.get("status", "UNKNOWN")] = status_counts.get(item.get("status", "UNKNOWN"), 0) + 1
    highest = sorted(bins, key=lambda item: item.get("latest_fill_percent", 0), reverse=True)[:3]
    lowest = sorted(bins, key=lambda item: item.get("latest_fill_percent", 100))[:3]
    return {
        "total_bins": len(bins),
        "active_bins": len(connected),
        "offline_bins": len(bins) - len(connected),
        "average_fill_percent": round(sum(fills) / len(fills), 2) if fills else 0,
        "highest_fill_bins": [{"bin_id": item["bin_id"], "fill_percent": item.get("latest_fill_percent", 0)} for item in highest],
        "lowest_fill_bins": [{"bin_id": item["bin_id"], "fill_percent": item.get("latest_fill_percent", 0)} for item in lowest],
        "status_distribution": status_counts,
        "recent_alert_count": len(alerts),
        "acknowledged_alert_count": sum(1 for alert in alerts if alert.get("acknowledged")),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
