import pytest

from app.sensor import classify_fill_level, distance_to_fill_percent, fill_percent_to_distance, simulate_sensor_reading, validate_fill_percent


@pytest.mark.parametrize("fill,expected", [(0, "LOW"), (19.9, "LOW"), (20, "HALF_FULL"), (49.9, "HALF_FULL"), (50, "WARNING"), (79.9, "WARNING"), (80, "NEARLY_FULL"), (99.9, "NEARLY_FULL"), (100, "FULL")])
def test_classification_boundaries(fill, expected):
    assert classify_fill_level(fill) == expected


def test_distance_conversion_round_trip():
    assert fill_percent_to_distance(50, 120) == 60
    assert distance_to_fill_percent(60, 120) == 50


def test_invalid_values():
    for value in (-1, 101, float("nan"), float("inf"), "bad"):
        with pytest.raises(ValueError):
            validate_fill_percent(value)


def test_sensor_reading_is_bounded():
    distance, fill, status = simulate_sensor_reading(75, 100, noise_cm=10, rng=__import__("random").Random(1))
    assert 0 <= distance <= 100
    assert 0 <= fill <= 100
    assert status in {"LOW", "HALF_FULL", "WARNING", "NEARLY_FULL", "FULL"}
