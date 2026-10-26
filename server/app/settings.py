from functools import lru_cache
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
import os

class Settings(BaseSettings):
    # 應用基本設定
    APP_NAME: str = "yolo-fastapi"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"  # development/staging/production

    # 服務器設定
    HOST: str = "0.0.0.0"
    PORT: int = 8337
    WORKERS: int = 1

    # YOLO 模型設定
    MODEL_PATH: str = "weights/best.pt"
    MODEL_VERSION: str = "v1.0.0"
    MODEL_DEVICE: str = "cuda"  # cpu/cuda/mps
    MODEL_CONFIDENCE_THRESHOLD: float = 0.25

    # 圖像處理設定
    MAX_IMAGE_PIXELS: int = 12000000
    MAX_FILE_SIZE_MB: int = 10
    ALLOWED_CONTENT_TYPES: str = "image/jpeg,image/png"

    # 安全設定
    API_KEY: Optional[str] = None
    ENABLE_API_AUTH: bool = False
    CORS_ORIGINS: str = "*"  # 逗號分隔的域名列表

    # 日誌設定
    LOG_LEVEL: str = "INFO"  # DEBUG/INFO/WARNING/ERROR
    LOG_FORMAT: str = "text"  # text/json

    # 性能設定
    REQUEST_TIMEOUT: int = 30
    MAX_CONCURRENT_REQUESTS: int = 10

    # pydantic v2 的設定方式
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> List[str]:
        """將 CORS_ORIGINS 字符串轉換為列表"""
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def allowed_content_types_list(self) -> tuple[str, ...]:
        """將 ALLOWED_CONTENT_TYPES 字符串轉換為 tuple"""
        return tuple(content_type.strip() for content_type in self.ALLOWED_CONTENT_TYPES.split(",") if content_type.strip())

    @property
    def model_exists(self) -> bool:
        """檢查模型文件是否存在"""
        return os.path.exists(self.MODEL_PATH)

    @property
    def max_file_size_bytes(self) -> int:
        """將 MB 轉換為 bytes"""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

@lru_cache()
def get_settings() -> Settings:
    return Settings()
