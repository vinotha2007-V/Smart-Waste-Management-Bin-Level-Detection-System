# Smart Waste Management & Bin Level Detection System

A professional, **software-only IoT simulation** for monitoring multiple smart waste bins. It simulates ultrasonic distance and fill-level sensors, communicates over MQTT using Mosquitto, stores telemetry and alerts in SQLite, and presents a responsive real-time dashboard.

> This project does **not** use physical ESP32, Arduino, ultrasonic sensors, GPS modules, relays, batteries, or other hardware. All readings are generated and labeled as simulated data.

## Features

- Four independently simulated bins with location labels and simulated temperature/humidity.
- Fill classification: LOW, HALF_FULL, WARNING, NEARLY_FULL, and FULL.
- MQTT topics for telemetry, status, and alerts with JSON payloads.
- SQLite persistence for bins, telemetry history, alerts, and acknowledgments.
- Automatic threshold alerts with duplicate prevention.
- Flask REST API and dashboard polling for near-real-time updates.
- Responsive dashboard with statistics, filters, gauges, charts, analytics, and alert history.
- Pytest coverage for sensor math, boundaries, alerts, database operations, and API behavior.

## Requirements

- Python 3.11 or newer
- Windows CMD (commands below also work in PowerShell)
- An MQTT broker such as Mosquitto for full MQTT operation

## Installation

```cmd
cd "C:\Users\acer\Desktop\Smart Waste Management & Bin Level Detection System"
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
```

Configure `MQTT_HOST`, `MQTT_PORT`, and optional credentials in `.env`. `.env` is ignored by Git and must not be committed.

## Run the complete MQTT simulation

Start Mosquitto first, then run:

```cmd
python run_all.py
```

Open:

```text
http://127.0.0.1:5000
```

The simulator publishes to `smartbin/{bin_id}/data`, while the dashboard consumes messages through the MQTT client and API event queue.

## Run dashboard-only mode

Use this mode when no MQTT broker is available. It seeds the database but does not claim live MQTT operation:

```cmd
python run_all.py --no-mqtt
```

## Tests

```cmd
python -m pytest
python -m compileall -q app run_all.py
```

## Project structure

```text
app/                 Flask application, simulator, MQTT, database, alerts, analytics
app/templates/       Dashboard HTML
app/static/          Dashboard CSS and JavaScript
tests/               Pytest test suite
docs/                Architecture and operational documentation
run_all.py           Main MQTT simulator and dashboard entry point
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Workflow](docs/WORKFLOW.md)
- [MQTT topics](docs/MQTT_TOPICS.md)
- [Simulator](docs/SIMULATOR.md)
- [Dashboard](docs/DASHBOARD.md)
- [Testing](docs/TESTING.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Limitations and future work](docs/LIMITATIONS.md)

## Limitations

This is a local software simulation. It does not track physical waste, real GPS coordinates, or production infrastructure. MQTT authentication is supported through environment configuration but disabled by default for local broker testing. Dashboard refresh is polling-based rather than WebSocket-based.
