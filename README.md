# D1546968 ESP32 超音波測距與 RGB 警示系統

以 ESP32 搭配 HC-SR04 超音波感測器與 RGB LED 進行距離監測、燈號警示、本機 CSV/JSON 紀錄與 MQTT 發布／訂閱。

## 1. 專題名稱與一句話說明距離感測提示器
- **專題名稱**：距離感測提示器
- **一句話說明**：透過 ESP32 量測前方距離並切換 RGB 燈號，同時將紀錄存成本機檔案並透過 MQTT 傳送。

## 2. 解決的情境（使用者故事）
-
身為一位在外地讀大學的學生，晚上經常需要獨自走路回宿舍或租屋處，經過人煙稀少的路段時，無法隨時確認身後是否有人跟隨，容易感到害怕與不安。


## 3. 硬體清單（Bill of Materials）與接線表
| 零件 | 數量 | 腳位 / 說明 |
| :--- | :---: | :--- |
| ESP32 開發板 | 1 | 執行 MicroPython 主程式 |
| HC-SR04 超音波感測器 | 1 | TRIG → GPIO5，ECHO → GPIO18 |
| RGB LED | 1 | R/G/B → GPIO23 / GPIO22 / GPIO21 |

## 4. 系統架構圖、裝置爆炸圖
- 系統架構圖：
- 裝置爆炸圖：

## 5. MQTT Topic 規劃表
| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `D1546968/esp32/data/ultrasonic` | ESP32 → Broker | `{"distance_cm":40.7,"status":"紅燈"}` | 0 | 否 | 定期上報距離與燈號 |
| `D1546968/esp32/data/ultrasonic/cmd` | 控制端 → ESP32 | `reset_rgb` | 0 | 是 | 遠端控制指令 |

## 6. 安裝與執行步驟
1. 本機環境：於專案目錄執行 `uv sync` 管理開發工具。
2. 設定帳密：複製 `wifi_config.example.py` 為本機 `wifi_config.py` 填入 Wi-Fi 與 MQTT 資訊。
3. 燒錄／上傳：使用 Thonny 連接 MicroPython (ESP32)，將 `storage.py` 與 `main.py` 上傳至裝置根目錄並執行。
4. 說明：本專題未導入 Node-RED 與 Dashboard，改以 Thonny 終端機輸出、MQTT 訊息與本機 `log.csv` / `log.json` 驗證。

## 7. 已知問題與未來工作
- `ImportError: no module named 'csv'`：改用純文字逗號分隔寫入 `log.csv`，搭配 `json.dumps()` 寫入 `log.json`。
- `ModuleNotFoundError: No module named 'network'`：需在 Thonny 選 MicroPython (ESP32) 執行，不可用電腦 `.venv`。
- `OSError: Wifi Internal State Error`：連線前先重置 `AP_IF` 與 `STA_IF` 再 `connect()`。
- `OSError: -1`（`check_msg()`）：間隔過短或連線中斷時易發生，後續規劃補強逾時與斷線重連保護。

## 8. 參考資料與 AI 使用聲明
- 參考資料：MicroPython 官方文件、`umqtt.simple` 說明、課程 MQTT Broker 設定。
- AI 使用聲明：本專案的架構整理、除錯方向建議、測試表與 README 草稿皆有使用 AI 輔助，並經本機實測與人工核對。