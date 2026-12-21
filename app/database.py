import json
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from contextlib import contextmanager
from typing import Any

from .models import utc_now

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS bins (
    bin_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT NOT NULL,
    depth_cm REAL NOT NULL,
    connected INTEGER NOT NULL DEFAULT 1,
    temperature_c REAL,
    humidity_percent REAL,
    created_at TEXT NOT NULL,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bin_id TEXT NOT NULL REFERENCES bins(bin_id),
    timestamp TEXT NOT NULL,
    fill_percent REAL NOT NULL,
    distance_cm REAL NOT NULL,
    status TEXT NOT NULL,
    temperature_c REAL,
    humidity_percent REAL
);
CREATE INDEX IF NOT EXISTS idx_telemetry_bin_time ON telemetry(bin_id, timestamp DESC);
CREATE TABLE IF NOT EXISTS alerts (
    alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
    bin_id TEXT NOT NULL REFERENCES bins(bin_id),
    timestamp TEXT NOT NULL,
    level TEXT NOT NULL,
    message TEXT NOT NULL,
    acknowledged INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_alerts_bin_time ON alerts(bin_id, timestamp DESC);
"""


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat()


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        with self.session() as connection:
            connection.executescript(SCHEMA)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    @contextmanager
    def session(self):
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def close(self) -> None:
        pass

    def upsert_bin(self, bin_id: str, name: str, location: str, depth_cm: float,
                   connected: bool, created_at: datetime, temperature_c=None,
                   humidity_percent=None, updated_at=None) -> None:
        with self._lock, self.session() as connection:
            connection.execute(
                """INSERT INTO bins(bin_id,name,location,depth_cm,connected,temperature_c,humidity_percent,created_at,updated_at)
                   VALUES(?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(bin_id) DO UPDATE SET name=excluded.name, location=excluded.location,
                   depth_cm=excluded.depth_cm, connected=excluded.connected, temperature_c=excluded.temperature_c,
                   humidity_percent=excluded.humidity_percent, updated_at=excluded.updated_at""",
                (bin_id, name, location, depth_cm, int(connected), temperature_c, humidity_percent,
                 iso(created_at), iso(updated_at or utc_now())),
            )

    def set_bin_status(self, bin_id: str, connected: bool,
                       temperature_c=None, humidity_percent=None, updated_at=None) -> None:
        with self._lock, self.session() as connection:
            connection.execute(
                """UPDATE bins SET connected=?, temperature_c=COALESCE(?,temperature_c),
                   humidity_percent=COALESCE(?,humidity_percent), updated_at=? WHERE bin_id=?""",
                (int(connected), temperature_c, humidity_percent, iso(updated_at or utc_now()), bin_id),
            )

    def insert_telemetry(self, telemetry) -> None:
        with self._lock, self.session() as connection:
            connection.execute(
                """INSERT INTO telemetry(bin_id,timestamp,fill_percent,distance_cm,status,temperature_c,humidity_percent)
                   VALUES(?,?,?,?,?,?,?)""",
                (telemetry.bin_id, iso(telemetry.timestamp), telemetry.fill_percent,
                 telemetry.distance_cm, telemetry.status, telemetry.temperature_c,
                 telemetry.humidity_percent),
            )

    def insert_alert(self, bin_id: str, level: str, message: str, timestamp: datetime | None = None) -> int:
        with self._lock, self.session() as connection:
            cursor = connection.execute(
                "INSERT INTO alerts(bin_id,timestamp,level,message) VALUES(?,?,?,?)",
                (bin_id, iso(timestamp or utc_now()), level, message),
            )
            return int(cursor.lastrowid)

    def acknowledge_alert(self, alert_id: int) -> bool:
        with self._lock, self.session() as connection:
            cursor = connection.execute("UPDATE alerts SET acknowledged=1 WHERE alert_id=?", (alert_id,))
            return cursor.rowcount == 1

    def get_bins(self) -> list[dict[str, Any]]:
        with self.session() as connection:
            rows = connection.execute(
                """SELECT b.*, COALESCE(t.fill_percent,0) AS latest_fill_percent,
                   COALESCE(t.distance_cm,0) AS latest_distance_cm,
                   COALESCE(t.status,'OFFLINE') AS latest_status, t.timestamp AS latest_timestamp
                   FROM bins b LEFT JOIN telemetry t ON t.id=(
                       SELECT id FROM telemetry WHERE bin_id=b.bin_id ORDER BY timestamp DESC,id DESC LIMIT 1)
                   ORDER BY b.bin_id"""
            ).fetchall()
        return [dict(row) for row in rows]

    def get_latest_telemetry(self, bin_id: str) -> dict[str, Any] | None:
        with self.session() as connection:
            row = connection.execute(
                "SELECT * FROM telemetry WHERE bin_id=? ORDER BY timestamp DESC,id DESC LIMIT 1",
                (bin_id,),
            ).fetchone()
        return dict(row) if row else None

    def get_telemetry(self, bin_id: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 1000))
        with self.session() as connection:
            if bin_id:
                rows = connection.execute(
                    "SELECT * FROM telemetry WHERE bin_id=? ORDER BY timestamp DESC,id DESC LIMIT ?",
                    (bin_id, limit),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM telemetry ORDER BY timestamp DESC,id DESC LIMIT ?", (limit,)
                ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def get_alerts(self, limit: int = 100, include_acknowledged: bool = True) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 500))
        query = "SELECT * FROM alerts"
        params: list[Any] = []
        if not include_acknowledged:
            query += " WHERE acknowledged=0"
        query += " ORDER BY timestamp DESC, alert_id DESC LIMIT ?"
        params.append(limit)
        with self.session() as connection:
            rows = connection.execute(query, params).fetchall()
        return [dict(row) for row in rows]

    def active_alert_levels(self) -> dict[str, str]:
        result = {}
        with self.session() as connection:
            rows = connection.execute(
                """SELECT a.bin_id,a.level FROM alerts a
                   WHERE a.alert_id=(SELECT alert_id FROM alerts WHERE bin_id=a.bin_id ORDER BY timestamp DESC,alert_id DESC LIMIT 1)
                     AND a.acknowledged=0 ORDER BY a.level DESC"""
            ).fetchall()
        for row in rows:
            result.setdefault(row["bin_id"], row["level"])
        return result

    def get_telemetry_series(self, bin_id: str, hours: float = 24) -> list[dict[str, Any]]:
        cutoff = utc_now() - timedelta(hours=max(0.1, hours))
        with self.session() as connection:
            rows = connection.execute(
                """SELECT timestamp,fill_percent FROM telemetry
                   WHERE bin_id=? AND timestamp>=? ORDER BY timestamp,id""",
                (bin_id, iso(cutoff)),
            ).fetchall()
        return [dict(row) for row in rows]
