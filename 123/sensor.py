#"""超音波感測、RGB 致動與遞迴輔助函式模組。"""

import random
import time

try:
    from machine import Pin, time_pulse_us  # type: ignore
    HARDWARE_AVAILABLE = True
except ImportError:
    HARDWARE_AVAILABLE = False


class UltrasonicRgbController:
    """封裝 HC-SR04 與 RGB LED；若無 MicroPython 硬體則自動降級為模擬模式。"""

    def __init__(
        self,
        trig_pin: int,
        echo_pin: int,
        red_pin: int,
        green_pin: int,
        blue_pin: int,
        common_anode: bool = False,
        min_valid_cm: float = 2.0,
        max_valid_cm: float = 400.0,
    ) -> None:
        self.common_anode = common_anode
        self.min_valid_cm = min_valid_cm
        self.max_valid_cm = max_valid_cm
        self.simulation_mode = not HARDWARE_AVAILABLE

        self.trig = None
        self.echo = None
        self.red_led = None
        self.green_led = None
        self.blue_led = None

        if HARDWARE_AVAILABLE:
            try:
                self.trig = Pin(trig_pin, Pin.OUT)
                self.echo = Pin(echo_pin, Pin.IN)
                self.red_led = Pin(red_pin, Pin.OUT)
                self.green_led = Pin(green_pin, Pin.OUT)
                self.blue_led = Pin(blue_pin, Pin.OUT)
            except Exception as exc:
                print(f"[WARN] 硬體初始化失敗，改用模擬模式：{exc}")
                self.simulation_mode = True

    def set_rgb(self, red_on: bool, green_on: bool, blue_on: bool) -> dict[str, bool]:
        """設定 RGB 燈號狀態並回傳狀態字典。"""
        state = {"red": red_on, "green": green_on, "blue": blue_on}
        if self.simulation_mode or self.red_led is None:
            return state

        try:
            active_val = 0 if self.common_anode else 1
            inactive_val = 1 if self.common_anode else 0
            self.red_led.value(active_val if red_on else inactive_val)
            self.green_led.value(active_val if green_on else inactive_val)
            self.blue_led.value(active_val if blue_on else inactive_val)
        except Exception as exc:
            print(f"[WARN] RGB 輸出例外：{exc}")
        return state

    def read_distance_cm(self, timeout_us: int = 30000) -> float | None:
        """讀取距離（公分）；無硬體時回傳模擬讀值，逾時或超界回傳 None。"""
        if self.simulation_mode or self.trig is None or self.echo is None:
            simulated = round(random.uniform(15.0, 240.0), 1)
            return simulated

        try:
            self.trig.value(0)
            time.sleep_us(2)
            self.trig.value(1)
            time.sleep_us(10)
            self.trig.value(0)

            duration_us = time_pulse_us(self.echo, 1, timeout_us)
            if duration_us <= 0:
                return None

            distance_cm = (duration_us * 0.0343) / 2.0
            if distance_cm < self.min_valid_cm or distance_cm > self.max_valid_cm:
                return None
            return distance_cm
        except Exception as exc:
            print(f"[WARN] 超音波讀取例外：{exc}")
            return None


def classify_distance_threshold(
    distance_cm: float | None,
    controller: UltrasonicRgbController,
    red_max_cm: float = 50.0,
    blue_max_cm: float = 100.0,
    green_max_cm: float = 200.0,
) -> tuple[str, dict[str, bool]]:
    """依距離門檻控制 RGB 燈號，回傳 (狀態描述, RGB狀態字典)。"""
    if distance_cm is None:
        rgb_state = controller.set_rgb(False, False, False)
        return "無效/逾時 -> 全滅", rgb_state

    if distance_cm <= red_max_cm:
        rgb_state = controller.set_rgb(True, False, False)
        return f"紅燈亮（<={red_max_cm:.0f} cm）", rgb_state
    if distance_cm <= blue_max_cm:
        rgb_state = controller.set_rgb(False, False, True)
        return f"藍燈亮（{red_max_cm:.0f}~{blue_max_cm:.0f} cm）", rgb_state
    if distance_cm <= green_max_cm:
        rgb_state = controller.set_rgb(False, True, False)
        return f"綠燈亮（{blue_max_cm:.0f}~{green_max_cm:.0f} cm）", rgb_state

    rgb_state = controller.set_rgb(False, False, False)
    return "超出範圍 -> 全滅", rgb_state


def retry_with_backoff(operation, retries: int = 3, delay_sec: float = 0.5):
    """以遞迴方式執行可重試操作（exponential backoff），達終止條件後拋出例外。"""
    try:
        return operation()
    except Exception as exc:
        if retries <= 0:
            raise exc
        time.sleep(delay_sec)
        return retry_with_backoff(operation, retries=retries - 1, delay_sec=delay_sec * 2)


def flatten_nested_payload(data: object, prefix: str = "") -> dict[str, object]:
    """遞迴走訪巢狀 dict/list，展平成扁平鍵值對方便記錄與比對。"""
    flattened: dict[str, object] = {}
    if isinstance(data, dict):
        for key, value in data.items():
            next_key = f"{prefix}.{key}" if prefix else str(key)
            flattened.update(flatten_nested_payload(value, next_key))
    elif isinstance(data, list):
        for index, value in enumerate(data):
            next_key = f"{prefix}[{index}]"
            flattened.update(flatten_nested_payload(value, next_key))
    else:
        flattened[prefix or "value"] = data
    return flattened