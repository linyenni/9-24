"""CLI 互動驗證、感測迴圈與 MQTT 整合進入點。"""

import time

import config
from mqtt_client import TelemetryMqttBridge
from sensor import (
    UltrasonicRgbController,
    classify_distance_threshold,
    flatten_nested_payload,
    retry_with_backoff,
)
from storage import TelemetryHistoryStore


def prompt_int_in_range(prompt: str, min_val: int, max_val: int, default: int) -> int:
    """驗證 CLI 整數輸入，空白或非法輸入安全回退預設值。"""
    try:
        raw = input(f"{prompt} [{default}]: ").strip()
    except EOFError:
        return default
    if not raw:
        return default
    try:
        value = int(raw)
        if min_val <= value <= max_val:
            return value
        print(f"[WARN] 超出範圍 ({min_val}~{max_val})，改用預設值 {default}。")
        return default
    except ValueError:
        print(f"[WARN] 輸入非整數，改用預設值 {default}。")
        return default


def main() -> None:
    """執行 CLI 互動設定、感測批次迴圈、儲存與 MQTT 發布/訂閱。"""
    samples = prompt_int_in_range("請輸入取樣次數（0 代表無限迴圈）", 0, 1000, 3)
    interval_sec = prompt_int_in_range("請輸入取樣間隔秒數", 1, 60, 10)

    controller = UltrasonicRgbController(
        trig_pin=config.TRIG_PIN,
        echo_pin=config.ECHO_PIN,
        red_pin=config.RED_PIN,
        green_pin=config.GREEN_PIN,
        blue_pin=config.BLUE_PIN,
        common_anode=config.COMMON_ANODE,
        min_valid_cm=config.MIN_VALID_CM,
        max_valid_cm=config.MAX_VALID_CM,
    )
    store = TelemetryHistoryStore(config.LOG_CSV_PATH, config.LOG_JSON_PATH)
    bridge = TelemetryMqttBridge(
        client_id=config.CLIENT_ID,
        broker=config.MQTT_BROKER,
        port=config.MQTT_PORT,
        username=config.MQTT_USER,
        password=config.MQTT_PASSWORD,
        publish_topic=config.TOPIC_PUBLISH,
        subscribe_topic=config.TOPIC_SUBSCRIBE,
    )

    try:
        retry_with_backoff(bridge.connect, retries=2, delay_sec=1.0)
    except Exception:
        print("[INFO] 初始 MQTT 重試已達上限，維持離線模式繼續感測。")

    count = 0
    mode_label = "SIM" if controller.simulation_mode else "HW"

    try:
        while samples == 0 or count < samples:
            count += 1
            bridge.poll_messages()

            distance_cm = controller.read_distance_cm()
            status_text, rgb_state = classify_distance_threshold(distance_cm, controller)

            record = store.build_record(
                student_id=config.STUDENT_ID,
                distance_cm=distance_cm,
                status_text=status_text,
                rgb_state=rgb_state,
                mode=mode_label,
            )
            store.append_and_save(record)

            flat_preview = flatten_nested_payload(record)
            if distance_cm is None:
                print(f"[{count}] 距離：無效 | {status_text}")
            else:
                print(f"[{count}] 距離：{distance_cm:.1f} cm | {status_text} | flat_keys={len(flat_preview)}")

            payload = {
                "student_id": config.STUDENT_ID,
                "distance_cm": record["distance_cm"],
                "status": status_text,
                "rgb": rgb_state,
                "mode": mode_label,
            }
            if not bridge.publish_telemetry(payload, qos=0):
                try:
                    retry_with_backoff(bridge.connect, retries=1, delay_sec=1.0)
                except Exception:
                    pass

            if samples != 0 and count >= samples:
                break
            time.sleep(interval_sec)
    except KeyboardInterrupt:
        print("\n[INFO] 已停止，RGB 已關閉。")
    finally:
        controller.set_rgb(False, False, False)


if __name__ == "__main__":
    main()
