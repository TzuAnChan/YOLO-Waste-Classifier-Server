import io
import uuid
import logging
from typing import List, Dict, Any, Optional

from PIL import Image, ImageFile
from ultralytics import YOLO

from .settings import get_settings

ImageFile.LOAD_TRUNCATED_IMAGES = True

logger = logging.getLogger(__name__)
_settings = get_settings()
_model: Optional[YOLO] = None


def load_model() -> Optional[YOLO]:
    """載入 YOLO 模型，包含錯誤處理"""
    global _model
    if _model is None:
        try:
            if not _settings.model_exists:
                logger.error(f"Model file not found: {_settings.MODEL_PATH}")
                raise FileNotFoundError(f"Model file not found: {_settings.MODEL_PATH}")

            logger.info(f"Loading YOLO model from: {_settings.MODEL_PATH}")
            _model = YOLO(_settings.MODEL_PATH)
            
            # ========== 添加：显示模型类别信息 ==========
            if hasattr(_model, 'names'):
                logger.info(f"Model classes ({len(_model.names)}): {_model.names}")
            # ==========================================
            
            logger.info(f"Model loaded successfully on device: {_settings.MODEL_DEVICE}")

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise RuntimeError(f"Failed to load model: {e}")

    return _model


def _pil_from_bytes(data: bytes) -> Image.Image:
    """從 bytes 轉換為 PIL Image，包含大小限制"""
    try:
        img = Image.open(io.BytesIO(data))

        # 檢查圖片格式
        if img.format not in ['JPEG', 'PNG', 'WEBP']:
            raise ValueError(f"Unsupported image format: {img.format}")

        img = img.convert("RGB")

        # 檢查並調整圖片大小
        w, h = img.size
        total_pixels = w * h

        logger.debug(f"Original image size: {w}x{h} ({total_pixels:,} pixels)")

        if total_pixels > _settings.MAX_IMAGE_PIXELS:
            scale = (_settings.MAX_IMAGE_PIXELS / total_pixels) ** 0.5
            new_w, new_h = int(w * scale), int(h * scale)
            logger.info(f"Resizing image from {w}x{h} to {new_w}x{new_h}")
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        return img

    except Exception as e:
        logger.error(f"Failed to process image: {e}")
        raise ValueError(f"Invalid image data: {e}")


def predict(image_bytes: bytes) -> Dict[str, Any]:
    """執行 YOLO 推理預測"""
    try:
        # 載入模型
        model = load_model()
        if model is None:
            raise RuntimeError("Model is not available")

        # 處理圖片
        pil_image = _pil_from_bytes(image_bytes)

        # ========== 修改：降低推理时的阈值，获取更多原始结果 ==========
        # 使用更低的阈值进行推理，然后在后处理时再过滤
        inference_conf = max(0.01, _settings.MODEL_CONFIDENCE_THRESHOLD * 0.5)
        logger.debug(f"Starting YOLO inference with conf={inference_conf}")
        # ============================================================
        
        # 執行推理
        results = model.predict(
            pil_image,
            verbose=False,
            device=_settings.MODEL_DEVICE,
            conf=inference_conf  # 使用更低的阈值
        )

        # 檢查結果
        if not results or len(results) == 0:
            logger.warning("YOLO returned no results")
            return {
                "request_id": str(uuid.uuid4()),
                "model_version": _settings.MODEL_VERSION,
                "predictions": [],
                "top_class": "unknown",
                "top_score": 0.0,
            }

        r = results[0]
        preds: List[Dict[str, Any]] = []
        all_raw_preds: List[Dict[str, Any]] = []  # 保存所有原始预测

        # 獲取類別名稱映射
        names = getattr(r, "names", None) or getattr(model.model, "names", {}) or {}

        # ========== 添加：记录所有检测结果（调试用） ==========
        if hasattr(r, 'boxes') and r.boxes is not None:
            logger.info(f"Total boxes detected: {len(r.boxes)}")
        else:
            logger.warning("No boxes attribute in results")
        # ================================================

        # 處理檢測結果
        if hasattr(r, 'boxes') and r.boxes is not None and len(r.boxes) > 0:
            for idx, b in enumerate(r.boxes):
                try:
                    xyxy = b.xyxy[0].tolist()  # [x1,y1,x2,y2]
                    conf = float(b.conf[0].item())
                    cls_idx = int(b.cls[0].item())
                    class_name = names.get(cls_idx, str(cls_idx))

                    # ========== 添加：记录所有原始检测 ==========
                    raw_pred = {
                        "class": class_name,
                        "score": round(conf, 4),
                        "box": [int(xyxy[0]), int(xyxy[1]), int(xyxy[2]), int(xyxy[3])],
                    }
                    all_raw_preds.append(raw_pred)
                    
                    # 打印每个检测结果
                    logger.info(f"Detection {idx}: {class_name} - confidence: {conf:.4f}")
                    # ==========================================

                    # 只保留信心度高於閾值的結果
                    if conf >= _settings.MODEL_CONFIDENCE_THRESHOLD:
                        preds.append(raw_pred)
                    else:
                        logger.debug(f"Filtered out: {class_name} ({conf:.4f}) < threshold ({_settings.MODEL_CONFIDENCE_THRESHOLD})")
                        
                except Exception as e:
                    logger.warning(f"Failed to process detection box: {e}")
                    continue

        # ========== 添加：如果没有高置信度结果，显示最高的原始结果 ==========
        if not preds and all_raw_preds:
            logger.warning(f"No predictions above threshold {_settings.MODEL_CONFIDENCE_THRESHOLD}")
            logger.warning(f"Top raw prediction: {all_raw_preds[0]['class']} ({all_raw_preds[0]['score']:.4f})")
            logger.warning("Consider lowering MODEL_CONFIDENCE_THRESHOLD in settings")
        # ==================================================================

        # 按信心度排序
        preds.sort(key=lambda x: x["score"], reverse=True)
        all_raw_preds.sort(key=lambda x: x["score"], reverse=True)

        # 確定最高信心度的結果
        if preds:
            top = preds[0]
            top_class, top_score = top["class"], top["score"]
            logger.info(f"Top prediction (above threshold): {top_class} ({top_score:.4f})")
        else:
            # ========== 修改：如果没有高置信度结果，返回最高的原始结果 ==========
            if all_raw_preds:
                top = all_raw_preds[0]
                top_class, top_score = top["class"], top["score"]
                logger.info(f"Returning top raw prediction: {top_class} ({top_score:.4f}) [below threshold]")
            else:
                top_class, top_score = "unknown", 0.0
                logger.info("No predictions at all")
            # ================================================================

        return {
            "request_id": str(uuid.uuid4()),
            "model_version": _settings.MODEL_VERSION,
            "predictions": preds if preds else all_raw_preds[:3],  # 如果没有高置信度结果，返回前3个原始结果
            "top_class": top_class,
            "top_score": top_score,
            "confidence_threshold": _settings.MODEL_CONFIDENCE_THRESHOLD,
            "total_detections": len(preds),
            "total_raw_detections": len(all_raw_preds),  # 添加原始检测数量
            "below_threshold": len(all_raw_preds) - len(preds)  # 被过滤的数量
        }

    except Exception as e:
        logger.error(f"Prediction failed: {e}")
        raise RuntimeError(f"Prediction failed: {e}")