from app.alerts import AlertEngine


def test_threshold_transition_and_duplicate_prevention():
    engine = AlertEngine()
    assert engine.evaluate("BIN-1", 49) is None
    assert engine.evaluate("BIN-1", 55) == "WARNING"
    assert engine.evaluate("BIN-1", 60) is None
    assert engine.evaluate("BIN-1", 85) == "NEARLY_FULL"
    assert engine.evaluate("BIN-1", 100) == "FULL"
    assert engine.evaluate("BIN-1", 100) is None
    assert engine.evaluate("BIN-1", 90) == "NEARLY_FULL"


def test_resolution():
    engine = AlertEngine()
    assert engine.evaluate("BIN-1", 85) == "NEARLY_FULL"
    assert engine.evaluate("BIN-1", 40) == "RESOLVED"
    assert engine.evaluate("BIN-1", 40) is None
