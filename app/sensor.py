import math
import random


def validate_fill_percent(value) -> float:
    try:
        fill = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError("fill percentage must be a number") from error
    if not math.isfinite(fill) or fill < 0 or fill > 100:
        raise ValueError("fill percentage must be between 0 and 100")
    return fill


def fill_percent_to_distance(fill_percent, bin_depth_cm) -> float:
    fill = validate_fill_percent(fill_percent)
    depth = float(bin_depth_cm)
    if not math.isfinite(depth) or depth <= 0:
        raise ValueError("bin depth must be a positive finite number")
    return round(depth * (1 - fill / 100), 2)


def distance_to_fill_percent(distance_cm, bin_depth_cm) -> float:
    distance = float(distance_cm)
    depth = float(bin_depth_cm)
    if not math.isfinite(distance) or not math.isfinite(depth) or depth <= 0:
        raise ValueError("distance and depth must be finite numbers; depth must be positive")
    if distance < 0 or distance > depth:
        raise ValueError("sensor distance is outside the configured bin depth")
    return round((1 - distance / depth) * 100, 2)


def classify_fill_level(fill_percent) -> str:
    fill = validate_fill_percent(fill_percent)
    if fill >= 100:
        return "FULL"
    if fill >= 80:
        return "NEARLY_FULL"
    if fill >= 50:
        return "WARNING"
    if fill >= 20:
        return "HALF_FULL"
    return "LOW"


def simulate_sensor_reading(fill_percent, bin_depth_cm, noise_cm=2.0, rng=None) -> tuple[float, float, str]:
    fill = validate_fill_percent(fill_percent)
    generator = rng or random.Random()
    distance = fill_percent_to_distance(fill, bin_depth_cm) + generator.uniform(-noise_cm, noise_cm)
    distance = max(0.0, min(float(bin_depth_cm), distance))
    measured_fill = distance_to_fill_percent(distance, bin_depth_cm)
    return round(distance, 2), measured_fill, classify_fill_level(measured_fill)
