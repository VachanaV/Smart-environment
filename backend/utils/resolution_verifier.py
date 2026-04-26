from utils.location_utils import is_inside_geofence
from utils.hash_utils import perceptual_hash, phash_distance
from utils.yolo_detector import detect_waste
import os


def _resolve_existing_image_path(image_path):
    if not image_path:
        return None

    if os.path.isabs(image_path) and os.path.exists(image_path):
        return image_path

    from config import Config

    filename = os.path.basename(image_path.strip())
    if not filename:
        return None

    direct_path = os.path.join(Config.UPLOAD_FOLDER, filename)
    if os.path.exists(direct_path):
        return direct_path

    stem, _ = os.path.splitext(filename)
    for extension in (".jpg", ".jpeg", ".png", ".webp"):
        fallback_path = os.path.join(Config.UPLOAD_FOLDER, f"{stem}{extension}")
        if os.path.exists(fallback_path):
            return fallback_path

    return None


def verify_worker_resolution(report, after_image_path, worker_latitude, worker_longitude):
    """
    Verifies whether worker really cleaned the reported place.

    Checks:
    1. Worker is near original report location
    2. After-cleaning image is analyzed again using YOLO
    3. Garbage should be reduced or absent
    """

    inside_geofence, distance = is_inside_geofence(
        report.latitude,
        report.longitude,
        worker_latitude,
        worker_longitude,
        max_distance=100
    )

    if not inside_geofence:
        return {
            "verified": False,
            "status": "Reopened",
            "reason": "Worker is not near the original complaint location",
            "distance_meters": distance,
            "false_completion_flag": True,
            "ai_result": None,
            "confidence": 0,
            "explanation": "GPS geofence failed (must be within 100m)"
        }

    original_image_path = _resolve_existing_image_path(report.image_path)
    proof_image_path = _resolve_existing_image_path(after_image_path)

    if report.image_path and not original_image_path:
        return {
            "verified": False,
            "status": "Reopened",
            "reason": "Original report image is unavailable for proof verification",
            "distance_meters": distance,
            "false_completion_flag": True,
            "ai_result": None,
            "confidence": 0,
            "explanation": "Could not locate the stored original report image on disk"
        }

    if original_image_path and proof_image_path:
        original_hash = perceptual_hash(original_image_path)
        proof_hash = perceptual_hash(proof_image_path)
        image_distance = phash_distance(original_hash, proof_hash)

        # A large perceptual distance means the proof is likely unrelated to the original report image.
        if image_distance is not None and image_distance > 18:
            return {
                "verified": False,
                "status": "Reopened",
                "reason": "Proof image does not match the original report image",
                "distance_meters": distance,
                "false_completion_flag": True,
                "ai_result": None,
                "confidence": 0,
                "image_distance": int(image_distance),
                "explanation": "Proof image similarity check failed against the original report image"
            }

    after_ai = detect_waste(
        after_image_path,
        description=report.description or "",
        issue_type=report.issue_type or ""
    )

    ai_result = after_ai.get("ai_result", "Unknown")
    confidence = float(after_ai.get("confidence", 0))

    # If YOLO still detects garbage with high confidence, do not resolve
    if ai_result == "Garbage" and confidence >= 45:
        return {
            "verified": False,
            "status": "Reopened",
            "reason": "Garbage still detected in after-cleaning image",
            "distance_meters": distance,
            "false_completion_flag": True,
            "ai_result": ai_result,
            "confidence": confidence,
            "image_distance": None,
            "explanation": after_ai.get("detection_reason", "AI detected garbage in worker proof")
        }

    return {
        "verified": True,
        "status": "AI Verified",
        "reason": "Worker proof accepted by AI and GPS verification",
        "distance_meters": distance,
        "false_completion_flag": False,
        "ai_result": ai_result,
        "confidence": confidence,
        "image_distance": None,
        "explanation": "GPS matched and AI did not find blocking garbage evidence"
    }