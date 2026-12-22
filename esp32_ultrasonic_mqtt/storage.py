"""感測歷史序列管理與 CSV / JSON 檔案寫入模組。"""

import csv
import json
import time


class TelemetryHistoryStore:
    """以 list 保存歷史 dict 紀錄，並提供 CSV/JSON 持久化。"""

    def __init__(self, csv_path: str, json_path: str) -> None:
        self.csv_path = csv_path
        self.json_path = json_path
        self.records: list[dict[str, object]] = []

    def build_record(
        self,
        student_id: str,
        distance_cm: float | None,
        status_text: str,
        rgb_state: dict[str, bool],
        mode: str,
    ) -> dict[str, object]:
        """建立單筆感測紀錄字典。"""
        return {
            "timestamp": int(time.time()),
            "student_id": student_id,
            "distance_cm": None if distance_cm is None else round(distance_cm, 2),
            "status": status_text,
            "rgb": dict(rgb_state),
            "mode": mode,
        }

    def append_and_save(self, record: dict[str, object]) -> bool:
        """將紀錄加入 list，並安全寫入 CSV 與 JSON。"""
        self.records.append(record)
        csv_ok = self._append_csv(record)
        json_ok = self._save_json()
        return csv_ok and json_ok

    def _append_csv(self, record: dict[str, object]) -> bool:
        """以 with open 安全附加寫入 CSV。"""
        fieldnames = ["timestamp", "student_id", "distance_cm", "status", "red", "green", "blue", "mode"]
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
                with open(self.csv_path, "r", encoding="utf-8") as check_file:
                    if check_file.read(1) == "":
                        needs_header = True
            except OSError:
                needs_header = True

            with open(self.csv_path, "a", newline="", encoding="utf-8") as csv_file:
                writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
                if needs_header:
                    writer.writeheader()
                writer.writerow(row)
            return True
        except OSError as exc:
            print(f"[WARN] CSV 寫入失敗：{exc}")
            return False

    def _save_json(self) -> bool:
        """以 with open 安全寫入歷史 JSON。"""
        try:
            with open(self.json_path, "w", encoding="utf-8") as json_file:
                json.dump(self.records, json_file, ensure_ascii=False, indent=2)
            return True
        except OSError as exc:
            print(f"[WARN] JSON 寫入失敗：{exc}")
            return False
