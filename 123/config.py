#"""硬體腳位、距離門檻與 MQTT Topic/QoS 規劃。"""

try:
    import wifi_config as cfg
except ImportError:
    import wifi_config.example as cfg  # type: ignore

STUDENT_ID = cfg.STUDENT_ID
WIFI_SSID = cfg.WIFI_SSID
WIFI_PASSWORD = cfg.WIFI_PASSWORD

MQTT_BROKER = cfg.MQTT_BROKER
MQTT_PORT = cfg.MQTT_PORT
MQTT_USER = cfg.MQTT_USER
MQTT_PASSWORD = cfg.MQTT_PASSWORD

CLIENT_ID = STUDENT_ID.encode()
TOPIC_PUBLISH = (f"{STUDENT_ID}/aita/esp32/ultrasonic").encode()
TOPIC_SUBSCRIBE = (f"{STUDENT_ID}/aita/esp32/ultrasonic/cmd").encode()

# 超音波與 RGB 腳位
TRIG_PIN = 5
ECHO_PIN = 18
RED_PIN = 23
GREEN_PIN = 22
BLUE_PIN = 21
COMMON_ANODE = False

MIN_VALID_CM = 2.0
MAX_VALID_CM = 400.0

# 儲存路徑
LOG_CSV_PATH = "ultrasonic_log.csv"
LOG_JSON_PATH = "ultrasonic_history.json"