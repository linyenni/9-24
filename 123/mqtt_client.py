#"""MQTT 連線、發布與訂閱封裝（支援無網路/無 Broker 降級）。"""

import json

try:
    from umqtt.simple import MQTTClient  # type: ignore
    UMQTT_AVAILABLE = True
except ImportError:
    UMQTT_AVAILABLE = False


class TelemetryMqttBridge:
    """管理 Wi-Fi 與 MQTT 發布/訂閱；在桌機模擬環境不會崩潰。"""

    def __init__(
        self,
        client_id: bytes,
        broker: str,
        port: int,
        username: str,
        password: str,
        publish_topic: bytes,
        subscribe_topic: bytes,
    ) -> None:
        self.client_id = client_id
        self.broker = broker
        self.port = port
        self.username = username
        self.password = password
        self.publish_topic = publish_topic
        self.subscribe_topic = subscribe_topic
        self.client = None
        self.connected = False
        self.last_command: str | None = None

    def _on_message(self, topic: bytes, msg: bytes) -> None:
        """處理訂閱主題收到的控制訊息。"""
        decoded_topic = topic.decode("utf-8", errors="ignore")
        decoded_msg = msg.decode("utf-8", errors="ignore")
        self.last_command = decoded_msg
        print(f"[MQTT SUB] {decoded_topic} -> {decoded_msg}")

    def connect(self) -> bool:
        """建立 MQTT 連線並訂閱控制 Topic；失敗時回傳 False 不拋出中斷。"""
        if not UMQTT_AVAILABLE:
            print("[INFO] 偵測到非 MicroPython 環境，MQTT 改為離線模擬模式。")
            self.connected = False
            return False

        try:
            client = MQTTClient(
                self.client_id,
                self.broker,
                port=self.port,
                user=self.username,
                password=self.password,
                keepalive=60,
            )
            client.set_callback(self._on_message)
            client.connect()
            client.subscribe(self.subscribe_topic)
            self.client = client
            self.connected = True
            print(f"[MQTT] 已連線並訂閱：{self.subscribe_topic.decode()}")
            return True
        except Exception as exc:
            print(f"[WARN] MQTT 連線失敗（改為離線緩衝）：{exc}")
            self.connected = False
            return False

    def poll_messages(self) -> None:
        """非阻塞輪詢訂閱訊息。"""
        if not self.connected or self.client is None:
            return
        try:
            self.client.check_msg()
        except Exception as exc:
            print(f"[WARN] MQTT 輪詢例外：{exc}")
            self.connected = False

    def publish_telemetry(self, payload_dict: dict[str, object], qos: int = 0) -> bool:
        """發布 JSON 感測資料（umqtt.simple 預設 QoS 0，保留 qos 參數供規劃表對齊）。"""
        payload_json = json.dumps(payload_dict)
        if not self.connected or self.client is None:
            print(f"[MQTT SIM/OFFLINE qos={qos}] {self.publish_topic.decode()} -> {payload_json}")
            return False
        try:
            self.client.publish(self.publish_topic, payload_json.encode("utf-8"))
            print(f"[MQTT PUB qos={qos}] {self.publish_topic.decode()} -> {payload_json}")
            return True
        except Exception as exc:
            print(f"[WARN] MQTT 發布失敗：{exc}")
            self.connected = False
            return False