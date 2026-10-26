from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.status import HTTP_500_INTERNAL_SERVER_ERROR, HTTP_503_SERVICE_UNAVAILABLE
import json
import logging
import traceback
import uuid

from .settings import get_settings
from .schemas import ClassifyResponse, HealthResponse, LabelsResponse
from .inference import predict


settings = get_settings()

# 設定日誌
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    description="YOLO垃圾分類API - 支援鋁罐、紙餐盒、一般垃圾識別"
)

@app.on_event("startup")
async def startup_event():
    """服務啟動事件"""
    logger.info("="*50)
    logger.info("🚀 YOLO FastAPI Server Starting...")
    logger.info(f"📦 App Name: {settings.APP_NAME}")
    logger.info(f"🏷️  Version: {settings.APP_VERSION}")
    logger.info(f"🌍 Environment: {settings.ENVIRONMENT}")
    logger.info(f"🔧 Host: {settings.HOST}:{settings.PORT}")
    logger.info(f"🤖 Model Path: {settings.MODEL_PATH}")
    logger.info(f"💾 Model Device: {settings.MODEL_DEVICE}")
    logger.info(f"📊 Confidence Threshold: {settings.MODEL_CONFIDENCE_THRESHOLD}")
    logger.info(f"📏 Max File Size: {settings.MAX_FILE_SIZE_MB}MB")
    logger.info(f"🔒 CORS Origins: {settings.CORS_ORIGINS}")

    # 檢查模型狀態
    if settings.model_exists:
        logger.info("✅ Model file found")
        try:
            from .inference import load_model
            load_model()
            logger.info("✅ Model loaded successfully")
        except Exception as e:
            logger.error(f"❌ Model load failed: {e}")
    else:
        logger.warning(f"⚠️  Model file not found: {settings.MODEL_PATH}")

    logger.info("🎯 Ready for external connections via DDNS!")
    logger.info("="*50)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局異常處理器
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    error_id = str(uuid.uuid4())
    logger.error(f"Global exception handler caught: {exc} (Error ID: {error_id})",
                exc_info=True)

    if settings.DEBUG:
        # 開發模式下返回詳細錯誤信息
        return JSONResponse(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "detail": str(exc),
                "error_id": error_id,
                "traceback": traceback.format_exc() if settings.DEBUG else None
            }
        )
    else:
        # 生產模式下返回通用錯誤信息
        return JSONResponse(
            status_code=HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "Internal server error",
                "detail": "An unexpected error occurred",
                "error_id": error_id
            }
        )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTP exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "status_code": exc.status_code}
    )


@app.get("/health", response_model=HealthResponse)
async def health():
    try:
        # 檢查模型文件是否存在
        if not settings.model_exists:
            logger.warning(f"Model file not found: {settings.MODEL_PATH}")
            return JSONResponse(
                status_code=HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "status": "unhealthy",
                    "model_version": settings.MODEL_VERSION,
                    "error": f"Model file not found: {settings.MODEL_PATH}"
                }
            )

        # 嘗試載入模型（這會觸發實際的模型檢查）
        from .inference import load_model
        model = load_model()

        if model is None:
            return JSONResponse(
                status_code=HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "status": "unhealthy",
                    "model_version": settings.MODEL_VERSION,
                    "error": "Model failed to load"
                }
            )

        return {
            "status": "healthy",
            "model_version": settings.MODEL_VERSION,
            "environment": settings.ENVIRONMENT,
            "service": "YOLO垃圾分類API"
        }

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return JSONResponse(
            status_code=HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "unhealthy",
                "model_version": settings.MODEL_VERSION,
                "error": str(e)
            }
        )


@app.get("/labels", response_model=LabelsResponse)
async def labels():
    with open("app/labels.json", "r", encoding="utf-8") as f:
        data = json.load(f)
    return {"labels": data, "version": "v1"}


@app.post("/classify", response_model=ClassifyResponse)
async def classify(request: Request, image: UploadFile = File(...)):
    request_id = str(uuid.uuid4())
    client_ip = request.client.host if request.client else "unknown"

    logger.info(f"Classification request - ID: {request_id}, IP: {client_ip}, "
                f"filename: {image.filename}, size: {image.size or 'unknown'} bytes")

    try:
        # 檢查文件類型
        if image.content_type not in settings.allowed_content_types_list:
            logger.warning(f"Unsupported content type: {image.content_type} - Request ID: {request_id}")
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported content type: {image.content_type}. "
                      f"Allowed types: {', '.join(settings.allowed_content_types_list)}"
            )

        # 讀取並檢查文件大小
        image_bytes = await image.read()
        file_size_mb = len(image_bytes) / (1024 * 1024)

        if len(image_bytes) > settings.max_file_size_bytes:
            logger.warning(f"File too large: {file_size_mb:.2f}MB - Request ID: {request_id}")
            raise HTTPException(
                status_code=413,
                detail=f"File too large: {file_size_mb:.2f}MB. Maximum allowed: {settings.MAX_FILE_SIZE_MB}MB"
            )

        logger.info(f"Processing image: {file_size_mb:.2f}MB - Request ID: {request_id}")

        # 執行推理
        result = predict(image_bytes)

        # 添加請求 ID 到結果中
        if isinstance(result, dict):
            result["request_id"] = request_id

        logger.info(f"Classification completed - Request ID: {request_id}, "
                   f"top_class: {result.get('top_class', 'unknown')}, "
                   f"top_score: {result.get('top_score', 0)}")

        return JSONResponse(result)

    except HTTPException:
        # 重新拋出 HTTP 異常
        raise
    except Exception as e:
        logger.error(f"Classification failed - Request ID: {request_id}, error: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Classification failed: {str(e)}"
        )

