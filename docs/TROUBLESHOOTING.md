# Troubleshooting

## Port 5000 already in use

Stop the existing Python process or change `FLASK_PORT` in `.env`.

## MQTT broker unavailable

Confirm Mosquitto is running and `MQTT_HOST`/`MQTT_PORT` are correct. The application logs a broker connection error and retries during publication cycles.

## Dashboard shows zero fill

Run the updated application so initial telemetry is seeded. In MQTT mode, wait for the first publish interval and refresh the page.

## No alerts appear

Alerts are generated on threshold transitions. Initial normal bins may not alert until they cross a threshold. BIN-002 and BIN-003 are seeded near warning/nearly-full boundaries to demonstrate alerts.

## Tests fail on Windows file locks

Ensure no Flask or Python process is holding `smart_waste.db`, then rerun tests. Tests use temporary SQLite files.

## Credentials

Never place real MQTT passwords in `.env.example`, source files, tests, or Git commits.
