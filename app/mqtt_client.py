import json
from typing import Any, Callable

from paho.mqtt.client import Client, CallbackAPIVersion


class SmartWasteMQTT:
    def __init__(self, host: str, port: int, client_id: str, username: str | None = None,
                 password: str | None = None, topic_prefix: str = "smartbin"):
        self.host = host
        self.port = port
        self.topic_prefix = topic_prefix.strip("/")
        self.connected = False
        self.message_handler: Callable[[str, dict[str, Any]], None] | None = None
        client = Client(CallbackAPIVersion.VERSION2, client_id=client_id, clean_session=True)
        if username:
            client.username_pw_set(username, password)
        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message
        self.client = client

    def _topic(self, bin_id: str, suffix: str) -> str:
        return f"{self.topic_prefix}/{bin_id}/{suffix}"

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        self.connected = reason_code.is_failure is False
        if self.connected:
            client.subscribe(f"{self.topic_prefix}/+/data")
            client.subscribe(f"{self.topic_prefix}/+/status")
            client.subscribe(f"{self.topic_prefix}/+/alert")

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None):
        self.connected = False

    def _on_message(self, client, userdata, message):
        if self.message_handler is None:
            return
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("payload must be an object")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            return
        parts = message.topic.strip("/").split("/")
        if len(parts) != 3 or parts[0] != self.topic_prefix:
            return
        self.message_handler(message.topic, payload)

    def connect(self) -> None:
        self.client.connect(self.host, self.port, keepalive=30)
        self.client.loop_start()

    def publish_json(self, topic: str, payload: dict[str, Any], retain: bool = False) -> bool:
        if not self.connected:
            return False
        result = self.client.publish(topic, json.dumps(payload, separators=(",", ":")), qos=1, retain=retain)
        return result.rc == 0

    def disconnect(self) -> None:
        self.client.loop_stop()
        self.client.disconnect()
        self.connected = False
