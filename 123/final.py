
import time
from machine import Pin, time_pulse_us

TRIG_PIN = 5
ECHO_PIN = 18

# RGB 燈腳位
r = Pin(23, Pin.OUT)
g = Pin(22, Pin.OUT)
b = Pin(21, Pin.OUT)

# False = 共陰極，True = 共陽極
COMMON_ANODE = False

MIN_VALID_CM = 2.0
MAX_VALID_CM = 400.0

trig = Pin(TRIG_PIN, Pin.OUT)
echo = Pin(ECHO_PIN, Pin.IN)


def set_rgb(red, green, blue):
    if COMMON_ANODE:
        r.value(0 if red else 1)
        g.value(0 if green else 1)
        b.value(0 if blue else 1)
    else:
        r.value(1 if red else 0)
        g.value(1 if green else 0)
        b.value(1 if blue else 0)


def read_distance_cm(timeout_us=30000):
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    duration_us = time_pulse_us(echo, 1, timeout_us)

    if duration_us <= 0:
        return None

    distance_cm = (duration_us * 0.0343) / 2.0

    if distance_cm < MIN_VALID_CM or distance_cm > MAX_VALID_CM:
        return None

    return distance_cm


def apply_distance_color(distance_cm):
    if distance_cm is None:
        set_rgb(False, False, False)
        return "無效/逾時 -> 全滅"

    if distance_cm <= 50:
        set_rgb(True, False, False)
        return "紅燈亮（<=50 cm）"

    elif distance_cm <= 100:
        set_rgb(False, False, True)
        return "藍燈亮（50~100 cm）"

    elif distance_cm <= 200:
        set_rgb(False, True, False)
        return "綠燈亮（100~200 cm）"

    else:
        set_rgb(False, False, False)
        return "超出範圍 -> 全滅"


def main():

    try:
        while True:
            dist = read_distance_cm()
            status_text = apply_distance_color(dist)

            if dist is None:
                print("距離：無效 | " + status_text)
            else:
                print(f"距離：{dist:.1f} cm | {status_text}")

            time.sleep(1)

    except KeyboardInterrupt:
        set_rgb(False, False, False)
        print("已停止，RGB 已關閉")


if __name__ == "__main__":
    main()