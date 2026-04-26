"""Complete AI pipeline: compress -> duplicate -> authenticity -> hybrid detection -> severity."""
from __future__ import annotations

import math

from models.db import Report
from utils.image_utils import compress_image
from utils.hash_utils import sha256_hash, perceptual_hash, phash_distance
from utils.authenticity_model import validate_image_authenticity
from utils.yolo_detector import detect_waste
from utils.severity_engine import calculate_severity


def _haversine_km(lat1, lon1, lat2, lon2):
    if None in (lat1, lon1, lat2, lon2):
        return None

    earth_radius_km = 6371.0

    phi1 = math.radians(float(lat1))
    phi2 = math.radians(float(lat2))

    d_phi = math.radians(float(lat2) - float(lat1))
    d_lambda = math.radians(float(lon2) - float(lon1))

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return earth_radius_km * c


def _nearby_report_count(latitude, longitude, radius_km=0.5) -> int:
    if latitude is None or longitude is None:
        return 0

    count = 0

    reports = Report.query.filter(
        Report.latitude.isnot(None),
        Report.longitude.isnot(None)
    ).all()

    for report in reports:
        distance = _haversine_km(
            latitude,
            longitude,
            report.latitude,
            report.longitude
        )

        if distance is not None and distance <= radius_km:
            count += 1

    return count


def _find_duplicate(image_hash: str, p_hash: str) -> Report | None:
    exact = Report.query.filter_by(image_hash=image_hash).first()

    if exact:
        return exact

    candidates = (
        Report.query
        .filter(Report.perceptual_hash.isnot(None))
        .order_by(Report.id.desc())
        .limit(200)
        .all()
    )

    for report in candidates:
        distance = phash_distance(p_hash, report.perceptual_hash)

        if distance is not None and distance <= 5:
            return report

    return None


def _duplicate_response(
    duplicate: Report,
    compressed_path: str,
    image_hash: str,
    p_hash: str
) -> dict:
    duplicate_priority = float(duplicate.priority or 30)
    duplicate_severity = duplicate.severity or "Low"

    return {
        "image_path": compressed_path,
        "image_hash": image_hash,
        "perceptual_hash": p_hash,

        "duplicate": True,
        "duplicate_of_report_id": duplicate.id,

        "authenticity_status": duplicate.authenticity_status or "Real",
        "authenticity_score": duplicate.authenticity_score or 80.0,

        "ai_result": duplicate.ai_result or "Garbage",
        "confidence": duplicate.ai_confidence or 50.0,

        "severity": duplicate_severity,
        "priority": (
            "Urgent" if duplicate_severity == "High"
            else "Normal" if duplicate_severity == "Medium"
            else "Low"
        ),
        "priority_score": int(round(duplicate_priority)),

        "recommendation": "Duplicate image detected; reused previous AI result",
        "estimated_time": "Based on original report",
        "insight": "Duplicate detected by SHA/perceptual hash; skipped AI processing",
        "impact_score": round(duplicate_priority, 2),

        "map_marker_color": (
            "red" if duplicate_severity == "High"
            else "yellow" if duplicate_severity == "Medium"
            else "green"
        ),

        "model_used": "duplicate-cache",
        "detections": [],

        "detected_count": 0,
        "total_objects_seen": 0,
        "clutter_score": 0,
        "text_score": 0,

        "garbage_explanation": "Result reused from previous matching report",
        "severity_explanation": "Severity reused from previous matching report"
    }


def _fake_response(
    compressed_path: str,
    image_hash: str,
    p_hash: str,
    authenticity_score: float,
    reason: str
) -> dict:
    return {
        "image_path": compressed_path,
        "image_hash": image_hash,
        "perceptual_hash": p_hash,

        "duplicate": False,
        "duplicate_of_report_id": None,

        "authenticity_status": "Fake",
        "authenticity_score": authenticity_score,

        "ai_result": "Rejected",
        "confidence": 0.0,

        "severity": "Low",
        "priority": "Low",
        "priority_score": 0,

        "recommendation": "Reject report because image failed authenticity check",
        "estimated_time": "Not applicable",
        "insight": reason,
        "impact_score": 0.0,
        "map_marker_color": "gray",

        "model_used": "authenticity-check",
        "detections": [],

        "detected_count": 0,
        "total_objects_seen": 0,
        "clutter_score": 0,
        "text_score": 0,

        "garbage_explanation": "Garbage detection skipped because authenticity failed",
        "severity_explanation": "Severity defaulted to low due to rejection"
    }


def analyze_report_image(
    image_path: str,
    description: str = "",
    issue_type: str = "",
    latitude=None,
    longitude=None
) -> dict:
    # 1. Compress image
    compressed_path = compress_image(image_path)

    # 2. Generate duplicate-detection hashes
    image_hash = sha256_hash(compressed_path)
    p_hash = perceptual_hash(compressed_path)

    # 3. Check duplicate/cache
    duplicate = _find_duplicate(image_hash, p_hash)

    if duplicate:
        return _duplicate_response(
            duplicate=duplicate,
            compressed_path=compressed_path,
            image_hash=image_hash,
            p_hash=p_hash
        )

    # 4. Authenticity check
    authenticity = validate_image_authenticity(compressed_path)

    authenticity_status = authenticity.get("authenticity_status", "Suspicious")
    authenticity_score = float(authenticity.get("authenticity_score", 50.0))
    authenticity_reason = authenticity.get("reason", "Image authenticity checked")

    if authenticity_status == "Fake" or authenticity_score < 30:
        return _fake_response(
            compressed_path=compressed_path,
            image_hash=image_hash,
            p_hash=p_hash,
            authenticity_score=authenticity_score,
            reason=authenticity_reason
        )

    # 5. Hybrid garbage detection
    yolo_data = detect_waste(
        compressed_path,
        description=description,
        issue_type=issue_type
    )

    # 6. Nearby report count
    nearby_count = _nearby_report_count(latitude, longitude)

    # 7. Dynamic severity calculation
    severity_data = calculate_severity(
        ai_result=yolo_data.get("ai_result", "Not Garbage"),
        confidence=float(yolo_data.get("confidence", 0.0)),
        detected_count=int(yolo_data.get("detected_count", 0)),
        nearby_count=nearby_count,
        description=description,
        issue_type=issue_type,
        clutter_score=float(yolo_data.get("clutter_score", 0.0)),
        text_score=float(yolo_data.get("text_score", 0.0))
    )

    # Debug output in backend terminal
    print("AI DEBUG →", {
        "ai_result": yolo_data.get("ai_result"),
        "confidence": yolo_data.get("confidence"),
        "clutter_score": yolo_data.get("clutter_score"),
        "detected_count": yolo_data.get("detected_count"),
        "total_objects_seen": yolo_data.get("total_objects_seen"),
        "severity": severity_data.get("severity"),
        "priority_score": severity_data.get("priority_score")
    })

    # 8. Final response
    return {
        "image_path": compressed_path,
        "image_hash": image_hash,
        "perceptual_hash": p_hash,

        "duplicate": False,
        "duplicate_of_report_id": None,

        "authenticity_status": authenticity_status,
        "authenticity_score": authenticity_score,

        "ai_result": yolo_data.get("ai_result", "Not Garbage"),
        "confidence": yolo_data.get("confidence", 0.0),

        "model_used": yolo_data.get("model_used", "hybrid"),
        "detections": yolo_data.get("detections", []),

        "detected_count": yolo_data.get("detected_count", 0),
        "total_objects_seen": yolo_data.get("total_objects_seen", 0),

        "clutter_score": yolo_data.get("clutter_score", 0),
        "text_score": yolo_data.get("text_score", 0),

        "garbage_explanation": yolo_data.get(
            "detection_reason",
            f"Hybrid detection completed using {yolo_data.get('model_used', 'hybrid')}"
        ),

        "severity_explanation": severity_data.get(
            "severity_reason",
            "Severity calculated using confidence, clutter, object count, nearby reports, and text risk."
        ),

        **severity_data
    }