from utils.location_utils import is_inside_geofence
from utils.yolo_detector import detect_waste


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
        max_distance=25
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
            "explanation": "GPS geofence failed (must be within 25m)"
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
        "explanation": "GPS matched and AI did not find blocking garbage evidence"
    }