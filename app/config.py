from pathlib import Path
from dataclasses import dataclass, field


@dataclass(frozen=True)
class BinConfig:
    bin_id: str
    name: str
    location: str
    bin_depth_cm: float = 100.0
    publish_interval_seconds: float = 5.0
    offline_after_seconds: float = 20.0
    temperature: float = 25.0
    humidity: float = 50.0
    connected: bool = True
    initial_fill_percent: float = 20.0
    fill_rate_percent_per_hour: float = 4.0


@dataclass(frozen=True)
class AppConfig:
    host: str = "127.0.0.1"
    port: int = 5000
    database_path: Path = field(default_factory=lambda: Path("smart_waste.db"))
    mqtt_host: str = "127.0.0.1"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_client_id: str = "smart-waste-dashboard"
    mqtt_topic_prefix: str = "smartbin"
    publish_interval_seconds: float = 2.0
    bins: tuple[BinConfig, ...] = field(default_factory=lambda: (
        BinConfig("BIN-001", "North Campus Bin", "North Campus", initial_fill_percent=18.0, fill_rate_percent_per_hour=5.0),
        BinConfig("BIN-002", "Library Bin", "Library", initial_fill_percent=54.0, fill_rate_percent_per_hour=8.0),
        BinConfig("BIN-003", "Canteen Bin", "Canteen", initial_fill_percent=87.0, fill_rate_percent_per_hour=3.0),
        BinConfig("BIN-004", "Parking Bin", "Parking Area", initial_fill_percent=32.0, fill_rate_percent_per_hour=2.0),
    ))

    def validate(self):
        if not 0 < self.port < 65536:
            raise ValueError("port must be between 1 and 65535")
        if self.mqtt_port < 1 or self.mqtt_port > 65535:
            raise ValueError("MQTT port must be between 1 and 65535")
        if self.publish_interval_seconds <= 0:
            raise ValueError("publish interval must be positive")
        for bin_config in self.bins:
            if not bin_config.bin_id or any(character.isspace() for character in bin_config.bin_id):
                raise ValueError("bin IDs must be non-empty and contain no spaces")
            if bin_config.bin_depth_cm <= 0:
                raise ValueError("bin depth must be positive")
