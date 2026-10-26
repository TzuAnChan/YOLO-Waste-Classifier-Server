#!/usr/bin/env python3
"""
YOLO FastAPI Server 啟動腳本
支援 DDNS 外網訪問的垃圾分類服務
"""

import uvicorn
import os
import sys
from app.settings import get_settings

def main():
    """啟動服務器"""
    try:
        settings = get_settings()

        print("Starting YOLO FastAPI Server...")
        print(f"Server will run on: {settings.HOST}:{settings.PORT}")
        print(f"External access via DDNS: http://your-domain.ddns.net:{settings.PORT}")
        print(f"API Documentation: http://{settings.HOST}:{settings.PORT}/docs")
        print(f"Health Check: http://{settings.HOST}:{settings.PORT}/health")
        print("="*60)

        # 檢查模型文件
        if not settings.model_exists:
            print(f"WARNING: Model file not found at {settings.MODEL_PATH}")
            print("Please ensure your YOLO model file exists before starting.")
            response = input("Continue anyway? (y/N): ")
            if response.lower() != 'y':
                print("Server startup cancelled.")
                sys.exit(1)

        # 啟動服務器
        uvicorn.run(
            "app.main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.DEBUG,
            log_level=settings.LOG_LEVEL.lower(),
            access_log=True
        )

    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as e:
        print(f"Failed to start server: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()