# Simulator documentation

The simulator creates four default bins:

| ID | Name | Location | Initial fill | Simulated drift |
|---|---|---:|---:|---:|
| BIN-001 | North Campus Bin | North Campus | 18% | 5%/hour |
| BIN-002 | Library Bin | Library | 54% | 8%/hour |
| BIN-003 | Canteen Bin | Canteen | 87% | 3%/hour |
| BIN-004 | Parking Bin | Parking Area | 32% | 2%/hour |

Each bin has independent random drift, simulated temperature/humidity changes, distance noise, and connectivity state. Values are intentionally realistic but are not physical measurements.

## Sensor model

For a configured depth of 100 cm:

```text
distance = depth * (1 - fill_percent / 100)
fill_percent = (1 - distance / depth) * 100
```

Readings outside 0–100%, invalid distance/depth values, non-finite values, and malformed MQTT JSON are rejected or handled without crashing.

## Classification

- Below 20%: LOW
- 20–49.9%: HALF_FULL
- 50–79.9%: WARNING
- 80–99.9%: NEARLY_FULL
- 100%: FULL

Alert thresholds remain 50%, 80%, and 100% as specified.
