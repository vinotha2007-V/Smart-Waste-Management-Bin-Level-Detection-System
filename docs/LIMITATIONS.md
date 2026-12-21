# Limitations and future enhancements

## Current limitations

- Software-only simulation; no physical sensor or waste-level verification.
- Locations are labels, not GPS coordinates or map tiles.
- Dashboard updates use polling rather than WebSockets.
- MQTT broker must be installed and running separately for full MQTT mode.
- Flask development server is intended for local demonstration, not production deployment.
- Time-to-full estimation requires sufficient historical trend data and is exposed through analytics utilities.

## Future enhancements

- Replace polling with WebSocket or Server-Sent Events.
- Add user authentication and role-based alert acknowledgment.
- Add map visualization using explicitly simulated coordinates.
- Add broker Last Will and Testament status messages.
- Add configurable bin definitions through a JSON/YAML file.
- Add production WSGI deployment and MQTT TLS/authentication profiles.
- Add long-term retention policies and data export.
