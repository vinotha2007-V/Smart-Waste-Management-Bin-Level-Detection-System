# System workflow

1. Operator starts Mosquitto and runs `python run_all.py`.
2. Application validates configuration and initializes SQLite.
3. Initial simulated bin records and telemetry are stored.
4. Simulator independently updates fill, distance, temperature, and humidity.
5. Telemetry is encoded as UTF-8 JSON and published with QoS 1.
6. MQTT subscriber validates topic structure and JSON object shape.
7. Valid telemetry is persisted with UTC timestamps.
8. Alert engine evaluates fill thresholds and records only state transitions.
9. Offline detection compares last successful telemetry with the configured timeout.
10. REST endpoints expose bins, telemetry, alerts, summary, and analytics.
11. Dashboard polls endpoints and updates cards, charts, filters, and alert actions.
12. User can acknowledge alerts through the dashboard or POST endpoint.
13. Ctrl+C stops publisher/subscriber threads and Flask gracefully.
