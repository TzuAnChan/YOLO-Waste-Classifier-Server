# YOLO FastAPI Server — Minimal, Deployable Skeleton

Below is a production-leaning MVP you can run locally or in Docker. It assumes you’ll start with **ultralytics YOLO (.pt)** for fastest integration. You can later swap to **ONNXRuntime** if you want a CPU‑only lightweight image.

---

## Project Tree
```
yolo-fastapi/
├─ app/
│  ├─ main.py
│  ├─ inference.py
│  ├─ schemas.py
│  ├─ settings.py
│  ├─ __init__.py
│  └─ labels.json            # class mapping (editable)
├─ weights/
│  └─ best.pt                # your YOLO weights (put file here)
├─ .env.example
├─ requirements.txt
├─ Dockerfile
├─ docker-compose.yml        # optional
└─ README.md
```

---

## app/settings.py
```python
from pydantic import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    APP_NAME: str = "yolo-fastapi"
    MODEL_PATH: str = "weights/best.pt"  # change if needed
    MODEL_VERSION: str = "v1.0.0"
    MAX_IMAGE_PIXELS: int = 12_000_000  # guardrail for huge images (~12MP)
    ALLOWED_CONTENT_TYPES: tuple[str, ...] = ("image/jpeg", "image/png")

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
```

---

## app/schemas.py
```python
from pydantic import BaseModel, Field
from typing import List, Optional

class Prediction(BaseModel):
    class_: str = Field(alias="class")
    score: float
    box: Optional[list[int]] = None  # [x1,y1,x2,y2]

    class Config:
        allow_population_by_field_name = True

class ClassifyResponse(BaseModel):
    request_id: str
    model_version: str
    predictions: List[Prediction]
    top_class: str
    top_score: float

class HealthResponse(BaseModel):
    status: str
    model_version: str

class LabelItem(BaseModel):
    id: str
    display_name_zh: str
    bin_category: str

class LabelsResponse(BaseModel):
    labels: List[LabelItem]
    version: str = "v1"
```

---

## app/inference.py
```python
import io
import uuid
from typing import List, Dict, Any
from PIL import Image, ImageFile
from ultralytics import YOLO
from .settings import get_settings

ImageFile.LOAD_TRUNCATED_IMAGES = True

_settings = get_settings()
_model = None

def load_model():
    global _model
    if _model is None:
        _model = YOLO(_settings.MODEL_PATH)
    return _model


def _pil_from_bytes(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    # simple guardrail
    w, h = img.size
    if w * h > _settings.MAX_IMAGE_PIXELS:
        scale = (_settings.MAX_IMAGE_PIXELS / (w * h)) ** 0.5
        img = img.resize((int(w * scale), int(h * scale)))
    return img


def predict(image_bytes: bytes) -> Dict[str, Any]:
    model = load_model()
    pil = _pil_from_bytes(image_bytes)

    results = model.predict(pil, verbose=False)
    # Expecting first result only
    r = results[0]

    preds: List[Dict[str, Any]] = []
    names = r.names  # class index -> name

    # r.boxes: xyxy (tensor) + conf + cls
    for b in r.boxes:
        xyxy = b.xyxy[0].tolist()  # [x1,y1,x2,y2]
        conf = float(b.conf[0].item())
        cls_idx = int(b.cls[0].item())
        preds.append({
            "class": names.get(cls_idx, str(cls_idx)),
            "score": conf,
            "box": [int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3])]
        })

    preds.sort(key=lambda x: x["score"], reverse=True)
    if preds:
        top = preds[0]
        top_class, top_score = top["class"], top["score"]
    else:
        top_class, top_score = "unknown", 0.0

    return {
        "request_id": str(uuid.uuid4()),
        "model_version": _settings.MODEL_VERSION,
        "predictions": preds,
        "top_class": top_class,
        "top_score": top_score,
    }
```

---

## app/main.py
```python
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
import json
from .settings import get_settings
from .schemas import ClassifyResponse, HealthResponse, LabelsResponse
from .inference import predict

settings = get_settings()

app = FastAPI(title=settings.APP_NAME)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health", response_model=HealthResponse)
async def health():
    return {"status": "ok", "model_version": settings.MODEL_VERSION}

@app.get("/labels", response_model=LabelsResponse)
async def labels():
    with open("app/labels.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    return {"labels": data, "version": "v1"}

@app.post("/classify", response_model=ClassifyResponse)
async def classify(image: UploadFile = File(...)):
    if image.content_type not in settings.ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported content type")
    image_bytes = await image.read()
    result = predict(image_bytes)
    return JSONResponse(result)
```

---

## app/labels.json (example — edit to your classes)
```json
[
  { "id": "aluminum_can", "display_name_zh": "鋁罐", "bin_category": "資源回收-金屬" },
  { "id": "paper_box", "display_name_zh": "紙餐盒", "bin_category": "資源回收-紙類" },
  { "id": "general_waste", "display_name_zh": "一般垃圾", "bin_category": "一般垃圾" }
]
```

---

## .env.example
```
APP_NAME=yolo-fastapi
MODEL_PATH=weights/best.pt
MODEL_VERSION=v1.0.0
MAX_IMAGE_PIXELS=12000000
```

> 複製成 `.env` 並依需要修改。

---

## requirements.txt
```
fastapi==0.112.2
uvicorn[standard]==0.30.6
python-multipart==0.0.9
pillow==10.4.0
ultralytics==8.3.14
```

> `ultralytics` 會拉入 PyTorch，映像體積較大但開發超快。未來要縮小可改用 onnxruntime。

---

## Dockerfile
```dockerfile
FROM python:3.10-slim

# System deps for PIL/OpenCV backend used by ultralytics
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python deps first for caching
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy app
COPY app ./app
COPY weights ./weights
COPY .env ./.env

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## docker-compose.yml (optional)
```yaml
version: "3.8"
services:
  api:
    build: .
    image: yolo-fastapi:latest
    ports:
      - "8000:8000"
    env_file:
      - .env
    deploy:
      resources:
        limits:
          cpus: "2.0"
          memory: 4g
```

---

## README.md
```md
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
- **安全性**：上線請設定 CORS allow_origins 白名單、加上認證（Bearer/Key），並放在 HTTPS 之後（Nginx/Caddy/Cloudflare）。
- **類別映射**：`app/labels.json` 供前端顯示中文與桶別。
- **回傳格式**：符合 App 的 `ClassifyResponse`，含 `model_version`。
- **效能**：如需更快且更小的映像，建議轉 ONNX + onnxruntime，再把 Dockerfile 換成 cpu‑only runtime。
```

---

## （進階）改用 ONNXRuntime（可選，之後再做）
**步驟**：匯出 YOLO 到 ONNX → `pip install onnxruntime` → 重寫 `inference.py` 的 `predict()`。

ONNX 需求（requirements 片段）
```
fastapi
uvicorn[standard]
python-multipart
pillow
onnxruntime==1.19.2
numpy
opencv-python-headless
```

Dockerfile 會更小，通常不需要 `libgl1`。

---

## 前端對接（React Native）
- `POST /classify`：`multipart/form-data` 欄位名 `image`
- `GET /labels`：啟動時拉取，顯示中文名稱與「垃圾桶類別」
- 低信心時在 App 側提示使用者更正，後端可再加 `/feedback`

---

## 下一步建議
- 加上 `/feedback` 與資料庫（Postgres）存請求/結果/回饋。
- 物件儲存（S3/MinIO）存原圖與結果疊圖，前端顯示簽名 URL。
- 監控（/metrics, Prometheus）與 Sentry/Logging。
```

