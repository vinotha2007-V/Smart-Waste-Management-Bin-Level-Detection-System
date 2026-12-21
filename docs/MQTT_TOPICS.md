# MQTT topics

All topics use the configurable prefix `smartbin` by default.

## Telemetry

```text
smartbin/{bin_id}/data
```

Example payload:

```json
{
  "bin_id": "BIN-001",
  "name": "North Campus Bin",
  "location": "North Campus",
  "timestamp": "2026-12-21T08:43:19.764112+00:00",
  "fill_percent": 33.11,
  "distance_cm": 66.89,
  "status": "HALF_FULL",
  "temperature_c": 24.96,
  "humidity_percent": 50.62,
  "source": "software_simulation"
}
```

## Status and alert topics

```text
smartbin/{bin_id}/status
smartbin/{bin_id}/alert
```

The current implementation subscribes to these topics and accepts valid JSON objects. Operational alert records are primarily persisted from validated telemetry evaluation to ensure consistency with database state.

## Configuration

- `MQTT_HOST`
- `MQTT_PORT`
- `MQTT_CLIENT_ID`
- `MQTT_TOPIC_PREFIX`
- `MQTT_USERNAME`
- `MQTT_PASSWORD`
- `MQTT_ENABLED`

Never commit credentials. Use `.env` locally or a secret manager in deployment.
