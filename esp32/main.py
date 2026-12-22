import json
import time
import network
from machine import Pin, time_pulse_us
from umqtt.simple import MQTTClient
import wifi_config as cfg
from storage import save_records

TRIG_PIN = 5
ECHO_PIN = 18
RED_PIN = 23
GREEN_PIN = 22
BLUE_PIN = 21

TOPIC_PUB = (cfg.STUDENT_ID + "/aita/esp32/ultrasonic").encode()
TOPIC_SUB = (cfg.STUDENT_ID + "/aita/esp32/ultrasonic/cmd").encode()


def read_distance(trig, echo):
    """讀取超音波距離（公分），逾時或超出範圍回傳 None。"""
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    duration = time_pulse_us(echo, 1, 30000)
    if duration <= 0:
        return None

    distance = (duration * 0.0343) / 2.0
    if distance < 2.0 or distance > 400.0:
        return None
    return distance


def set_rgb_by_distance(distance, rgb_pins):
    """依距離門檻設定 RGB 燈號並回傳狀態文字。"""
    red, green, blue = rgb_pins
    if distance is None:
        values = (0, 0, 0)
        status = "無效/逾時"
    elif distance <= 100:
        values = (1, 0, 0)
        status = "紅燈"
    elif distance <= 300:
        values = (0, 0, 1)
        status = "藍燈"
    elif distance <= 500:
        values = (0, 1, 0)
        status = "綠燈"
    else:
        values = (0, 0, 0)
        status = "超出範圍"

    red.value(values[0])
    green.value(values[1])
    blue.value(values[2])
    return status


def retry_connect(connect_fn, retries=3):
    """遞迴重試連線，retries 為 0 時停止。"""
    client = connect_fn()
    if client is not None:
        return client
    if retries <= 0:
        print("重試結束")
        return None
    time.sleep(1)
    return retry_connect(connect_fn, retries - 1)


def connect_mqtt(on_msg):
    """連線 Wi-Fi 與 MQTT 並訂閱指令主題。"""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASSWORD)
        for _ in range(20):
            if wlan.isconnected():
                break
            time.sleep(1)

    if not wlan.isconnected():
        print("Wi-Fi 連線失敗")
        return None

    client = MQTTClient(
        cfg.STUDENT_ID.encode(),
        cfg.MQTT_BROKER,
        port=cfg.MQTT_PORT,
        user=cfg.MQTT_USER,
        password=cfg.MQTT_PASSWORD,
        keepalive=60,
    )
    client.set_callback(on_msg)
    client.connect()
    client.subscribe(TOPIC_SUB)
    return client


def main():
    """主程式：CLI 互動、感測迴圈、MQTT 發布/訂閱與存檔。"""
    count_text = input("取樣次數（0=無限）: ")
    interval_text = input("間隔秒數: ")

    if count_text.isdigit():
        count_limit = int(count_text)
    else:
        count_limit = 3

    if interval_text.isdigit():
        interval = int(interval_text)
    else:
        interval = 5

    trig = Pin(TRIG_PIN, Pin.OUT)
    echo = Pin(ECHO_PIN, Pin.IN)
    rgb_pins = (Pin(RED_PIN, Pin.OUT), Pin(GREEN_PIN, Pin.OUT), Pin(BLUE_PIN, Pin.OUT))

    def on_message(topic, msg):
        print(f"收到訂閱: {topic} -> {msg}")

    client = retry_connect(lambda: connect_mqtt(on_message), retries=2)
    history = []
    step = 0

    while count_limit == 0 or step < count_limit:
        step += 1
        if client is not None:
            client.check_msg()

        distance = read_distance(trig, echo)
        status = set_rgb_by_distance(distance, rgb_pins)

        if distance is None:
            rounded_distance = None
        else:
            rounded_distance = round(distance, 1)

        record = {
            "time": int(time.time()),
            "distance_cm": rounded_distance,
            "status": status,
        }
        history.append(record)
        save_records(history)

        payload = json.dumps(record)
        print(f"[{step}] 距離={record['distance_cm']} cm | 狀態={status}")

        if client is not None:
            client.publish(TOPIC_PUB, payload)

        time.sleep(interval)


if __name__ == "__main__":
    main()