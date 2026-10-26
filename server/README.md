# YOLO FastAPI Server

## Quickstart (no Docker)
1. Python 3.10+
2. `pip install -r requirements.txt`
3. 把你的 `best.pt` 放到 `weights/`
4. `cp .env.example .env`（必要時修改 MODEL_PATH）
5. `uvicorn app.main:app --reload`
6. 打開 `http://127.0.0.1:8000/docs`

### cURL 測試
```bash
curl -X POST "http://127.0.0.1:8000/classify" \
  -H "Content-Type: multipart/form-data" \
  -F "image=@/path/to/your.jpg" | jq
```

## Docker
```bash
# build
docker build -t yolo-fastapi:latest .
# run
docker run --rm -p 8000:8000 --env-file .env -v $(pwd)/weights:/app/weights yolo-fastapi:latest
```

## Notes
- 安全性：上線請設定 CORS allow_origins 白名單、加上認證（Bearer/Key），並放在 HTTPS 之後（Nginx/Caddy/Cloudflare）。
- 類別映射：`app/labels.json` 供前端顯示中文與桶別。
- 回傳格式：符合 App 的 `ClassifyResponse`，含 `model_version`。
- 效能：如需更快且更小的映像，建議轉 ONNX + onnxruntime，再把 Dockerfile 換成 cpu‑only runtime。

