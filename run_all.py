import argparse
import json
import os
import queue
import threading
import time
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv

from app import create_app, load_config
from app.alerts import AlertEngine
from app.analytics import estimate_time_to_full
from app.database import Database
from app.mqtt_client import SmartWasteMQTT
from app.models import Telemetry, utc_now
from app.sensor import classify_fill_level
from app.simulator import BinSimulator


def seed_database(database: Database, simulator: BinSimulator, config) -> None:
    now = utc_now()
    for bin_config in config.bins:
        state = simulator.states[bin_config.bin_id]
        database.upsert_bin(bin_config.bin_id, bin_config.name, bin_config.location,
                            bin_config.bin_depth_cm, state.connected, now,
                            state.temperature_c, state.humidity_percent, now)
        distance = bin_config.bin_depth_cm * (1 - state.fill_percent / 100)
        status = classify_fill_level(state.fill_percent)
        database.insert_telemetry(Telemetry(bin_config.bin_id, now, state.fill_percent,
                                             distance, status, state.temperature_c,
                                             state.humidity_percent))


def mqtt_worker(app, config, simulator, alert_engine, stop_event):
    database: Database = app.config["DATABASE"]
    mqtt = app.mqtt
    mqtt.message_handler = lambda topic, payload: app.events.put((topic, payload))
    try:
        mqtt.connect()
        app.config["MQTT_CONNECTED"] = True
    except OSError as error:
        print(f"MQTT broker unavailable at {config.mqtt_host}:{config.mqtt_port}: {error}")
        app.config["MQTT_CONNECTED"] = False
    last_data = {item.bin_id: utc_now() for item in config.bins}
    last_alert_check = utc_now()
    while not stop_event.is_set():
        try:
            topic, payload = app.events.get(timeout=0.2)
        except queue.Empty:
            topic, payload = None, None
        if topic and payload:
            parts = topic.strip("/").split("/")
            if len(parts) == 3 and parts[2] == "data":
                bin_id = parts[1]
                try:
                    timestamp = datetime.fromisoformat(payload["timestamp"])
                    fill = float(payload["fill_percent"])
                    database.insert_telemetry(type("Telemetry", (), {
                        "bin_id": bin_id, "timestamp": timestamp, "fill_percent": fill,
                        "distance_cm": float(payload["distance_cm"]),
                        "status": payload.get("status", classify_fill_level(fill)),
                        "temperature_c": payload.get("temperature_c"),
                        "humidity_percent": payload.get("humidity_percent"),
                    })())
                    database.set_bin_status(bin_id, True, payload.get("temperature_c"), payload.get("humidity_percent"), timestamp)
                    last_data[bin_id] = utc_now()
                    event = alert_engine.evaluate(bin_id, fill)
                    if event:
                        level = "NORMAL" if event == "RESOLVED" else event
                        database.insert_alert(bin_id, level, alert_engine.message_for(level, payload.get("name", bin_id), fill), utc_now())
                except (KeyError, TypeError, ValueError):
                    database.insert_alert(parts[1], "SENSOR_ERROR", alert_engine.message_for("SENSOR_ERROR", parts[1], 0), utc_now())
        now = utc_now()
        if (now - last_alert_check).total_seconds() >= 5:
            for item in config.bins:
                if (now - last_data[item.bin_id]).total_seconds() > item.offline_after_seconds:
                    database.set_bin_status(item.bin_id, False, updated_at=last_data[item.bin_id])
                    database.insert_alert(item.bin_id, "OFFLINE", alert_engine.message_for("OFFLINE", item.name, 0), now)
                    last_data[item.bin_id] = now + timedelta(days=1)
            last_alert_check = now
        time.sleep(0.05)
    mqtt.disconnect()


def publisher_worker(app, config, simulator, alert_engine, stop_event):
    mqtt = app.mqtt
    while not stop_event.is_set():
        if not app.config.get("MQTT_CONNECTED"):
            try:
                mqtt.connect()
                app.config["MQTT_CONNECTED"] = True
            except OSError:
                time.sleep(config.publish_interval_seconds)
                continue
        try:
            for telemetry in simulator.update_all():
                payload = simulator.payload_for(telemetry)
                topic = f"{config.mqtt_topic_prefix}/{telemetry.bin_id}/data"
                mqtt.publish_json(topic, payload)
                mqtt.publish_json(f"{config.mqtt_topic_prefix}/{telemetry.bin_id}/status", {
                    "bin_id": telemetry.bin_id,
                    "connected": True,
                    "status": telemetry.status,
                    "timestamp": payload["timestamp"],
                    "source": "software_simulation",
                })
                level = alert_engine.active_levels.get(telemetry.bin_id, "NORMAL")
                mqtt.publish_json(f"{config.mqtt_topic_prefix}/{telemetry.bin_id}/alert", {
                    "bin_id": telemetry.bin_id,
                    "level": level,
                    "fill_percent": telemetry.fill_percent,
                    "timestamp": payload["timestamp"],
                    "source": "software_simulation",
                })
        except Exception as error:
            print(f"Simulation publish error: {error}")
            app.config["MQTT_CONNECTED"] = False
        time.sleep(config.publish_interval_seconds)


def main():
    parser = argparse.ArgumentParser(description="Smart Waste Management software-only simulator")
    parser.add_argument("--no-mqtt", action="store_true", help="Run dashboard without MQTT publishing")
    args = parser.parse_args()
    load_dotenv()
    config = load_config()
    if args.no_mqtt:
        os.environ["MQTT_ENABLED"] = "false"
    app = create_app(config)
    database = app.config["DATABASE"]
    simulator = BinSimulator(config.bins)
    alert_engine = AlertEngine()
    alert_engine.restore_levels(database.active_alert_levels())
    seed_database(database, simulator, config)
    stop_event = threading.Event()
    if app.config["MQTT_ENABLED"]:
        threading.Thread(target=mqtt_worker, args=(app, config, simulator, alert_engine, stop_event), daemon=True).start()
        threading.Thread(target=publisher_worker, args=(app, config, simulator, alert_engine, stop_event), daemon=True).start()
    try:
        app.run(host=config.host, port=config.port, debug=False, use_reloader=False)
    finally:
        stop_event.set()


if __name__ == "__main__":
    main()
