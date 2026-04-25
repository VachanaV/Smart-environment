"""Low-cost image authenticity checks.

This module is intentionally MVP-safe:
- It runs without paid APIs.
- It uses simple local heuristics by default.
- Later, you can plug in a Hugging Face local model inside `run_huggingface_model`.
"""
from PIL import Image


MIN_WIDTH = 120
MIN_HEIGHT = 120


def run_huggingface_model(image_path: str) -> dict | None:
    """
    Optional extension point for a local Hugging Face model.

    Return format when implemented:
    {
        "authenticity_status": "Real" | "Fake" | "Suspicious",
        "authenticity_score": 0.0-100.0,
        "reason": "short reason"
    }

    Kept as None for MVP so your app does not break if model files are absent.
    """
    return None


def validate_image_authenticity(image_path: str) -> dict:
    """
    Decide whether image is acceptable before YOLO.

    MVP logic:
    - Reject unreadable/corrupt images.
    - Mark very small images suspicious.
    - Use optional local Hugging Face result if available.
    """
    hf_result = run_huggingface_model(image_path)
    if hf_result:
        return hf_result

    try:
        with Image.open(image_path) as img:
            width, height = img.size
            if width < MIN_WIDTH or height < MIN_HEIGHT:
                return {
                    "authenticity_status": "Suspicious",
                    "authenticity_score": 55.0,
                    "reason": "Image resolution is too low for confident verification"
                }

            return {
                "authenticity_status": "Real",
                "authenticity_score": 80.0,
                "reason": "Image is readable and passes basic local checks"
            }
    except Exception as exc:
        return {
            "authenticity_status": "Fake",
            "authenticity_score": 0.0,
            "reason": f"Invalid or corrupted image: {exc}"
        }
