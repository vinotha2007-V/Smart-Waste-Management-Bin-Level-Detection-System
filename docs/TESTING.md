# Testing

Run from the project root in Windows CMD:

```cmd
python -m pytest
python -m compileall -q app run_all.py
```

## Coverage areas

- Fill percentage validation and boundary rejection
- Distance/fill conversion
- Sensor noise bounds and classification
- Alert threshold transitions and duplicate prevention
- Alert resolution
- SQLite bin, telemetry, alert, and acknowledgment operations
- Flask dashboard and REST endpoints
- API telemetry and alert integration

## MQTT verification

With Mosquitto running:

```cmd
python run_all.py
```

Verify messages using Mosquitto clients or the dashboard telemetry API. Stop the broker and confirm the application logs the unavailable broker and continues retrying rather than terminating unexpectedly.
