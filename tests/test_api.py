import pytest

from app import create_app
from app.config import AppConfig
from app.database import Database
from app.models import Telemetry, utc_now


@pytest.fixture
def client(tmp_path):
    config = AppConfig(database_path=tmp_path / "test.db")
    config.validate()
    app = create_app(config)
    app.config.update(TESTING=True)
    return app.test_client()


def test_dashboard_and_empty_api(client):
    assert client.get("/").status_code == 200
    assert client.get("/api/bins").get_json()["bins"] == []
    assert client.get("/api/summary").get_json()["total_bins"] == 0


def test_telemetry_and_alert_api(client):
    client.application.config["database"].upsert_bin("BIN-1", "Test", "Lab", 100, True, utc_now())
    client.application.config["database"].insert_telemetry(Telemetry("BIN-1", utc_now(), 55, 45, "WARNING"))
    client.application.config["database"].insert_alert("BIN-1", "WARNING", "High fill")
    assert len(client.get("/api/telemetry?limit=10").get_json()["telemetry"]) == 1
    assert client.get("/api/summary").get_json()["average_fill_percent"] == 55
    alert_id = client.get("/api/alerts").get_json()["alerts"][0]["alert_id"]
    assert client.post(f"/api/alerts/{alert_id}/acknowledge").status_code == 200
