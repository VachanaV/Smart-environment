"""YOLO garbage detector with adaptive real-world scoring."""

from __future__ import annotations

import cv2
import numpy as np

try:
    from ultralytics import YOLO
except ImportError:
    YOLO = None

_MODEL = None

WASTE_KEYWORDS = [
    "garbage", "trash", "waste", "plastic", "bag", "bottle", "paper",
    "cardboard", "carton", "can", "metal", "glass", "litter",
    "dump", "sewage", "cup", "wrapper", "container"
]

TEXT_HINT_KEYWORDS = {
    "garbage", "trash", "waste", "plastic", "sewage", "pollution",
    "dump", "litter", "dirty", "unclean", "overflow", "drain", "lake"
}

HIGH_RISK_KEYWORDS = {
    "sewage", "drain", "lake", "pollution", "overflow", "smell",
    "hospital", "school", "water", "dead", "toxic"
}


def _load_model():
    global _MODEL
    if _MODEL is None and YOLO is not None:
        _MODEL = YOLO("yolov8n.pt")
    return _MODEL


def is_waste_detected(class_name: str) -> bool:
    class_name = class_name.lower()
    return any(word in class_name for word in WASTE_KEYWORDS)


def _image_clutter_score(image_path: str) -> dict:
    """
    Returns adaptive visual scores:
    - edge_ratio: how visually cluttered the scene is
    - texture_score: how irregular/messy the image is
    - color_noise_score: rough estimate of mixed waste/colors
    - final_clutter_score: 0 to 100
    """

    try:
        image = cv2.imread(image_path)
        if image is None:
            return {
                "edge_ratio": 0,
                "texture_score": 0,
                "color_noise_score": 0,
                "clutter_score": 0
            }

        h, w = image.shape[:2]

        if max(h, w) > 900:
            scale = 900.0 / max(h, w)
            image = cv2.resize(image, (int(w * scale), int(h * scale)))

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        edges = cv2.Canny(blurred, 50, 130)
        edge_ratio = float((edges > 0).sum()) / float(edges.size)

        texture_var = float(cv2.Laplacian(blurred, cv2.CV_64F).var())

        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        saturation = hsv[:, :, 1]
        saturation_std = float(np.std(saturation))

        # Convert raw values into 0-100 scores
        edge_score = min(edge_ratio / 0.16 * 100, 100)
        texture_score = min(texture_var / 300 * 100, 100)
        color_noise_score = min(saturation_std / 80 * 100, 100)

        clutter_score = (
            edge_score * 0.45
            + texture_score * 0.35
            + color_noise_score * 0.20
        )

        return {
            "edge_ratio": round(edge_ratio, 4),
            "texture_score": round(texture_score, 2),
            "color_noise_score": round(color_noise_score, 2),
            "clutter_score": round(clutter_score, 2)
        }

    except Exception:
        return {
            "edge_ratio": 0,
            "texture_score": 0,
            "color_noise_score": 0,
            "clutter_score": 0
        }


def _severity_hint_from_text(description: str, issue_type: str) -> int:
    text = f"{description or ''} {issue_type or ''}".lower()

    score = 0

    for word in TEXT_HINT_KEYWORDS:
        if word in text:
            score += 5

    for word in HIGH_RISK_KEYWORDS:
        if word in text:
            score += 10

    return min(score, 30)


def detect_waste(image_path: str, description: str = "", issue_type: str = "") -> dict:
    model = _load_model()

    text = f"{issue_type or ''} {description or ''}".lower()
    keyword_hit = any(word in text for word in TEXT_HINT_KEYWORDS)

    clutter_data = _image_clutter_score(image_path)
    clutter_score = clutter_data["clutter_score"]
    text_score = _severity_hint_from_text(description, issue_type)

    # ---------------------------
    # If YOLO is not available
    # ---------------------------
    if model is None:
        confidence = min(20 + clutter_score * 0.65 + text_score, 92)

        if confidence >= 45:
            return {
                "ai_result": "Garbage",
                "confidence": round(confidence, 2),
                "detections": [],
                "detected_count": 0,
                "clutter_score": clutter_score,
                "text_score": text_score,
                "model_used": "adaptive_fallback"
            }

        return {
            "ai_result": "Not Garbage",
            "confidence": round(confidence, 2),
            "detections": [],
            "detected_count": 0,
            "clutter_score": clutter_score,
            "text_score": text_score,
            "model_used": "adaptive_fallback"
        }

    try:
        results = model.predict(
            source=image_path,
            imgsz=640,
            conf=0.15,
            verbose=False
        )

        detections = []
        total_boxes = 0

        for result in results:
            names = result.names or {}

            for box in result.boxes:
                total_boxes += 1

                cls_id = int(box.cls[0])
                class_name = str(names.get(cls_id, "object")).lower()
                confidence = float(box.conf[0]) * 100
                xyxy = [round(float(v), 2) for v in box.xyxy[0].tolist()]

                if is_waste_detected(class_name):
                    detections.append({
                        "class": class_name,
                        "confidence": round(confidence, 2),
                        "bbox": xyxy
                    })

        detected_count = len(detections)
        best_yolo_conf = max([d["confidence"] for d in detections], default=0)

        # Adaptive confidence calculation
        confidence = (
            best_yolo_conf * 0.45
            + clutter_score * 0.35
            + min(total_boxes * 4, 25)
            + text_score
        )

        if detected_count >= 5:
            confidence += 10

        if detected_count >= 10:
            confidence += 15

        if keyword_hit:
            confidence += 5

        confidence = min(confidence, 96)

        # Decision rules
        if detections or confidence >= 45 or clutter_score >= 45:
            return {
                "ai_result": "Garbage",
                "confidence": round(confidence, 2),
                "detections": detections,
                "detected_count": detected_count,
                "total_objects_seen": total_boxes,
                "clutter_score": clutter_score,
                "text_score": text_score,
                "model_used": "yolo+adaptive_clutter"
            }

        return {
            "ai_result": "Not Garbage",
            "confidence": round(confidence, 2),
            "detections": detections,
            "detected_count": detected_count,
            "total_objects_seen": total_boxes,
            "clutter_score": clutter_score,
            "text_score": text_score,
            "model_used": "yolo+adaptive_clutter"
        }

    except Exception as e:
        confidence = min(35 + clutter_score * 0.6 + text_score, 85)

        return {
            "ai_result": "Garbage" if confidence >= 45 else "Not Garbage",
            "confidence": round(confidence, 2),
            "detections": [],
            "detected_count": 0,
            "clutter_score": clutter_score,
            "text_score": text_score,
            "model_used": "error_adaptive_fallback",
            "error": str(e)
        }