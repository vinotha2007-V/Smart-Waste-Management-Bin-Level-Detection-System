import tempfile
from datetime import datetime, timezone
from pathlib import Path

from app.database import Database
from app.models import Telemetry


def test_database_round_trip_and_alert_acknowledgement():
    with tempfile.TemporaryDirectory() as directory:
        database = Database(Path(directory) / "test.db")
        now = datetime(2026, 1, 1, tzinfo=timezone.utc)
        database.upsert_bin("BIN-1", "Test Bin", "Lab", 100, True, now, 25, 50, now)
        database.insert_telemetry(Telemetry("BIN-1", now, 55, 45, "WARNING", 25, 50))
        alert_id = database.insert_alert("BIN-1", "WARNING", "Test alert", now)
        assert database.get_bins()[0]["latest_fill_percent"] == 55
        assert database.get_alerts()[0]["alert_id"] == alert_id
        assert database.acknowledge_alert(alert_id)
        assert database.get_alerts(include_acknowledged=False) == []
