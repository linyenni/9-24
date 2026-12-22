import json
import time


def save_records(records, csv_path="log.csv", json_path="log.json"):
    """將感測歷史 list 寫入 csv 與 json。"""
    with open(csv_path, "w") as f:
        f.write("time,distance_cm,status\n")
        for item in records:
            f.write(f"{item['time']},{item['distance_cm']},{item['status']}\n")

    with open(json_path, "w") as f:
        f.write(json.dumps(records))
    return True