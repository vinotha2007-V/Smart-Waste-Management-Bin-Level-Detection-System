import json
import os
import queue
import threading
from datetime import datetime, timezone

from flask import Flask, jsonify, render_template, request

from .analytics import build_analytics
from .config import AppConfig
from .database import Database, parse_time
from .models import Telemetry, utc_now
from .mqtt_client import SmartWasteMQTT
from .sensor import classify_fill_level, distance_to_fill_percent


def create_app(config: AppConfig | None = None) -> Flask:
    config = config or load_config()
    config.validate()
    app = Flask(__name__)
    database = Database(config.database_path)
    app.config.update(APP_CONFIG=config, DATABASE=database, database=database,
                      MQTT_ENABLED=os.getenv("MQTT_ENABLED", "true").lower() != "false")
    app.events = queue.Queue(maxsize=500)
    mqtt = SmartWasteMQTT(config.mqtt_host, config.mqtt_port, config.mqtt_client_id,
                          config.mqtt_username, config.mqtt_password, config.mqtt_topic_prefix)
    mqtt.message_handler = lambda topic, payload: app.events.put((topic, payload))
    app.mqtt = mqtt

    @app.get("/")
    def dashboard():
        return render_template("dashboard.html")

    @app.get("/api/bins")
    def get_bins():
        bins = database.get_bins()
        cutoff = utc_now().timestamp() - config.bins[0].offline_after_seconds if config.bins else 0
        for item in bins:
            timestamp = item.get("latest_timestamp")
            item["online"] = bool(item.get("connected")) and bool(timestamp and parse_time(timestamp).timestamp() >= cutoff)
            item["fill_status"] = item.get("latest_status", "OFFLINE")
        return jsonify({"bins": bins})

    @app.get("/api/summary")
    def get_summary():
        bins = database.get_bins()
        telemetry = database.get_telemetry(limit=500)
        alerts = database.get_alerts(limit=100)
        online = [item for item in bins if item.get("connected")]
        fills = [float(item.get("latest_fill_percent", 0)) for item in online]
        return jsonify({
            "total_bins": len(bins),
            "active_bins": len(online),
            "offline_bins": len(bins) - len(online),
            "average_fill_percent": round(sum(fills) / len(fills), 2) if fills else 0,
            "nearly_full_bins": sum(1 for fill in fills if fill >= 80),
            "full_bins": sum(1 for fill in fills if fill >= 100),
            "analytics": build_analytics(bins, telemetry, alerts),
            "updated_at": utc_now().isoformat(),
        })

    @app.get("/api/telemetry")
    def get_telemetry():
        bin_id = request.args.get("bin_id")
        try:
            limit = int(request.args.get("limit", 200))
        except ValueError:
            limit = 200
        return jsonify({"telemetry": database.get_telemetry(bin_id, limit)})

    @app.get("/api/alerts")
    def get_alerts():
        try:
            limit = int(request.args.get("limit", 100))
        except ValueError:
            limit = 100
        return jsonify({"alerts": database.get_alerts(limit, include_acknowledged=True)})

    @app.post("/api/alerts/<int:alert_id>/acknowledge")
    def acknowledge_alert(alert_id):
        if not database.acknowledge_alert(alert_id):
            return jsonify({"error": "alert not found"}), 404
        return jsonify({"acknowledged": True})

    @app.get("/api/analytics/<bin_id>")
    def bin_analytics(bin_id):
        try:
            hours = float(request.args.get("hours", 24))
        except ValueError:
            hours = 24
        series = database.get_telemetry_series(bin_id, hours)
        return jsonify({"bin_id": bin_id, "series": series})

    @app.get("/api/events")
    def events():
        events = []
        while not app.events.empty():
            try:
                events.append(app.events.get_nowait())
            except queue.Empty:
                break
        payloads = []
        for topic, payload in events:
            parts = topic.strip("/").split("/")
            if len(parts) == 3:
                bin_id, kind = parts[1], parts[2]
                if kind == "data":
                    try:
                        fill = float(payload.get("fill_percent"))
                        distance = float(payload.get("distance_cm"))
                        telemetry = Telemetry(bin_id, datetime.fromisoformat(payload["timestamp"]), fill, distance,
                                              payload.get("status", classify_fill_level(fill)),
                                              payload.get("temperature_c"), payload.get("humidity_percent"))
                        database.insert_telemetry(telemetry)
                        database.set_bin_status(bin_id, True, telemetry.temperature_c, telemetry.humidity_percent, telemetry.timestamp)
                        payload["fill_status"] = classify_fill_level(fill)
                    except (KeyError, TypeError, ValueError):
                        continue
                payloads.append(payload)
        return jsonify({"events": payloads})

    @app.teardown_appcontext
    def shutdown_mqtt(exception=None):
        mqtt.disconnect()

    return app


def load_config() -> AppConfig:
    from dotenv import load_dotenv
    load_dotenv()
    return AppConfig(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        database_path=os.getenv("DATABASE_PATH", "smart_waste.db"),
        mqtt_host=os.getenv("MQTT_HOST", "127.0.0.1"),
        mqtt_port=int(os.getenv("MQTT_PORT", "1883")),
        mqtt_username=os.getenv("MQTT_USERNAME") or None,
        mqtt_password=os.getenv("MQTT_PASSWORD") or None,
        mqtt_client_id=os.getenv("MQTT_CLIENT_ID", "smart-waste-simulator"),
        mqtt_topic_prefix=os.getenv("MQTT_TOPIC_PREFIX", "smartbin"),
        publish_interval_seconds=float(os.getenv("PUBLISH_INTERVAL_SECONDS", "2")),
    )
