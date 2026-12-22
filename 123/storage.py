"""感測歷史序列管理與 CSV / JSON 檔案寫入模組（相容 MicroPython）。"""

import json
import time

try:
    import csv as _csv
except ImportError:
    _csv = None


def _escape_csv_field(value):
    """將欄位轉為安全 CSV 字串（MicroPython 降級用）。"""
    if value is None:
        text = ""
    elif isinstance(value, bool):
        text = "True" if value else "False"
    else:
        text = str(value)

    if "," in text or '"' in text or "\n" in text or "\r" in text:
        return '"' + text.replace('"', '""') + '"'
    return text


class TelemetryHistoryStore:
    """以 list 保存歷史 dict 紀錄，並提供 CSV/JSON 持久化。"""

    def __init__(self, csv_path, json_path):
        self.csv_path = csv_path
        self.json_path = json_path
        self.records = []

    def build_record(self, student_id, distance_cm, status_text, rgb_state, mode):
        """建立單筆感測紀錄字典。"""
        rounded_dist = None if distance_cm is None else round(distance_cm, 2)
        return {
            "timestamp": int(time.time()),
            "student_id": student_id,
            "distance_cm": rounded_dist,
            "status": status_text,
            "rgb": dict(rgb_state),
            "mode": mode,
        }

    def append_and_save(self, record):
        """將紀錄加入 list，並安全寫入 CSV 與 JSON。"""
        self.records.append(record)
        csv_ok = self._append_csv(record)
        json_ok = self._save_json()
        return csv_ok and json_ok

    def _append_csv(self, record):
        """以 with open 安全附加寫入 CSV。"""
        fieldnames = [
            "timestamp",
            "student_id",
            "distance_cm",
            "status",
            "red",
            "green",
            "blue",
            "mode",
        ]
        rgb = record.get("rgb", {})
        row = {
            "timestamp": record.get("timestamp"),
            "student_id": record.get("student_id"),
            "distance_cm": record.get("distance_cm"),
            "status": record.get("status"),
            "red": rgb.get("red", False) if isinstance(rgb, dict) else False,
            "green": rgb.get("green", False) if isinstance(rgb, dict) else False,
            "blue": rgb.get("blue", False) if isinstance(rgb, dict) else False,
            "mode": record.get("mode"),
        }
        try:
            needs_header = False
            try:
                with open(self.csv_path, "r") as check_file:
                    if check_file.read(1) == "":
                        needs_header = True
            except OSError:
                needs_header = True

            if _csv is not None:
                with open(self.csv_path, "a", newline="", encoding="utf-8") as csv_file:
                    writer = _csv.DictWriter(csv_file, fieldnames=fieldnames)
                    if needs_header:
                        writer.writeheader()
                    writer.writerow(row)
            else:
                with open(self.csv_path, "a") as csv_file:
                    if needs_header:
                        csv_file.write(",".join(fieldnames) + "\n")
                    values = [_escape_csv_field(row.get(col)) for col in fieldnames]
                    csv_file.write(",".join(values) + "\n")
            return True
        except OSError as exc:
            print(f"[WARN] CSV 寫入失敗：{exc}")
            return False

    def _save_json(self):
        """以 with open 安全寫入歷史 JSON（相容 MicroPython json.dumps）。"""
        try:
            payload = json.dumps(self.records)
            with open(self.json_path, "w") as json_file:
                json_file.write(payload)
            return True
        except OSError as exc:
            print(f"[WARN] JSON 寫入失敗：{exc}")
            return False