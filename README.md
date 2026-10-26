# YOLO Waste Classifier – Server & Training

畢業專題（垃圾分類）的推論伺服器與模型訓練紀錄。手機 App 見 [ReactNative-YOLO-Waste-Classifier](https://github.com/TzuAnChan/ReactNative-YOLO-Waste-Classifier)。

## 結構

- `server/` – FastAPI YOLO 推論伺服器（Docker），權重位於 `server/weights/best.pt`
- `training/runs/detect/` – Ultralytics 訓練紀錄（base model: `yolo11n.pt`, 100 epochs, imgsz 640）
- `training/圖片爬蟲.ipynb` – 以 Google Custom Search 收集訓練圖片，需設定環境變數 `GOOGLE_API_KEY`、`GOOGLE_CSE_ID`

訓練資料集另存於雲端，未納入此 repo。
