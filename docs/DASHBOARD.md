# Dashboard documentation

Open `http://127.0.0.1:5000` after starting the application.

## Displayed information

- Total, active, offline, nearly full, and full bin counts
- Average fill percentage
- Searchable and filterable bin cards
- Online/offline status
- Simulated temperature and last-update time
- Fill bars using green below 50%, yellow from 50–80%, and red above 80%
- Status distribution doughnut chart
- Historical fill chart for a selected bin
- Analytics for highest/lowest bins, status distribution, and alert totals
- Alert history with acknowledgment controls

## Data source

Dashboard values come from `/api/summary`, `/api/bins`, `/api/telemetry`, `/api/alerts`, and `/api/analytics/{bin_id}`. These endpoints read SQLite records created from validated MQTT telemetry. The dashboard explicitly labels analytics as simulated data.

## Update behavior

The dashboard refreshes REST data every five seconds and drains the server event queue every second. It is polling-based and suitable for a local demonstration; WebSocket or Server-Sent Events would be a future enhancement.
