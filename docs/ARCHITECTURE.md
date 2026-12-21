# Architecture

## Components

```text
BinSimulator
    │ generated simulated telemetry
    ▼
SmartWasteMQTT publisher
    │ smartbin/{bin_id}/data (JSON)
    ▼
Mosquitto MQTT broker
    │ subscription
    ▼
SmartWasteMQTT subscriber → Flask event queue
    │ validation and persistence
    ▼
SQLite database → REST API → Responsive dashboard
```

## Module responsibilities

- `app/config.py`: immutable runtime configuration and validation.
- `app/sensor.py`: fill/distance conversion, classification, validation, and sensor noise.
- `app/simulator.py`: independent bin state and realistic simulated drift.
- `app/mqtt_client.py`: Mosquitto connection, publish, subscribe, reconnect-capable client lifecycle, and malformed-message filtering.
- `app/database.py`: SQLite schema and persistence operations.
- `app/alerts.py`: threshold transitions and duplicate prevention.
- `app/analytics.py`: aggregation, rankings, status distribution, and time-to-full estimation.
- `app/__init__.py`: Flask REST API and event processing.
- `run_all.py`: starts database seeding, MQTT workers, simulator publisher, and Flask.

## Data flow

1. `run_all.py` creates the Flask app and SQLite database.
2. Four configured bins are seeded with an initial simulated reading.
3. The publisher generates independent readings every configured interval.
4. Payloads are published as JSON to structured MQTT topics.
5. The subscriber receives messages and places valid payloads in a bounded queue.
6. API event polling validates data, stores telemetry, updates bin status, and creates alerts.
7. Dashboard JavaScript polls REST endpoints and renders statistics, cards, charts, and alerts.

## Security boundary

The application binds to localhost by default. MQTT credentials are loaded from environment variables and are never written to source code. SQLite is local and not exposed over the network.
