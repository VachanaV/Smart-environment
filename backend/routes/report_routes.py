from flask import Blueprint, request, jsonify
from models.db import db, Report, User, WorkerNotification
from utils.file_handler import save_file
from config import Config
from utils.ai_pipeline import analyze_report_image
from utils.resolution_verifier import verify_worker_resolution
from werkzeug.utils import secure_filename
import os
import math
import random
import string
from datetime import datetime

report_bp = Blueprint("report_bp", __name__)


def _generate_unique_report_code(max_attempts=100):
    charset = string.ascii_uppercase + string.digits

    for _ in range(max_attempts):
        code = "".join(random.choices(charset, k=4))
        exists = Report.query.filter_by(report_code=code).first()
        if not exists:
            return code

    raise RuntimeError("Unable to generate unique report code")


def _haversine_km(lat1, lon1, lat2, lon2):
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


def _parse_optional_float(value):
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _extract_report_coordinates(data):
    # Accept both latitude/longitude and lat/lng payload conventions.
    latitude = _parse_optional_float(data.get("latitude"))
    longitude = _parse_optional_float(data.get("longitude"))

    if latitude is None:
        latitude = _parse_optional_float(data.get("lat"))

    if longitude is None:
        longitude = _parse_optional_float(data.get("lng"))

    return latitude, longitude


def _resolve_uploaded_filename(filename):
    if not filename:
        return None

    candidate = filename.strip()
    if not candidate:
        return None

    if os.path.isabs(candidate):
        candidate = os.path.basename(candidate)

    direct_path = os.path.join(Config.UPLOAD_FOLDER, candidate)
    if os.path.exists(direct_path):
        return candidate

    stem, _ = os.path.splitext(candidate)
    for extension in (".jpg", ".jpeg", ".png", ".webp"):
        fallback_name = f"{stem}{extension}"
        fallback_path = os.path.join(Config.UPLOAD_FOLDER, fallback_name)
        if os.path.exists(fallback_path):
            return fallback_name

    return candidate


def _resolve_uploaded_image_url(filename):
    resolved = _resolve_uploaded_filename(filename)
    if not resolved:
        return None

    return f"http://localhost:5000/uploads/{resolved}"


# STRICT GPS-ONLY NEAREST WORKER ASSIGNMENT
def _pick_worker_for_report(report):
    workers = User.query.filter_by(role="worker").all()

    print("TOTAL WORKERS:", len(workers))

    if not workers:
        print("No workers found")
        return None, None

    if report.latitude is None or report.longitude is None:
        print("Report latitude/longitude missing. Assignment skipped.")
        return None, None

    nearest_worker = None
    nearest_distance = float("inf")

    for worker in workers:
        print("WORKER:", worker.name, worker.worker_latitude, worker.worker_longitude)

        if worker.worker_latitude is None or worker.worker_longitude is None:
            print(f"Skipping {worker.name}: worker location missing")
            continue

        distance = _haversine_km(
            float(report.latitude),
            float(report.longitude),
            float(worker.worker_latitude),
            float(worker.worker_longitude)
        )

        print(f"Distance to {worker.name}: {distance:.3f} km")

        if distance < nearest_distance:
            nearest_distance = distance
            nearest_worker = worker

    if nearest_worker:
        print(f"Nearest worker selected: {nearest_worker.name} ({nearest_distance:.3f} km)")
        return nearest_worker, nearest_distance

    print("No worker with valid latitude/longitude found")
    return None, None


@report_bp.route("/report", methods=["POST"])
def create_report():
    if "image" not in request.files:
        return jsonify({"error": "Image missing"}), 400

    file = request.files["image"]
    data = request.form

    try:
        image_filename = save_file(file, Config.UPLOAD_FOLDER)
        image_path = os.path.join(Config.UPLOAD_FOLDER, image_filename)

        latitude, longitude = _extract_report_coordinates(data)

        print("REPORT LOCATION:", latitude, longitude)

        description = data.get("description") or ""
        issue_type = data.get("issue_type") or ""

        ai = analyze_report_image(
            image_path=image_path,
            description=description,
            issue_type=issue_type,
            latitude=latitude,
            longitude=longitude
        )

        if ai.get("ai_result") == "Rejected":
            return jsonify({
                "error": "Invalid report image",
                "reason": ai.get("insight"),
                "authenticity_score": ai.get("authenticity_score")
            }), 400

        report = Report(
            report_code=_generate_unique_report_code(),
            image_path=image_filename,
            latitude=latitude,
            longitude=longitude,
            issue_type=issue_type,
            description=description,
            status="Pending",

            priority=float(ai.get("priority_score", 0)),
            severity=ai.get("severity", "Low"),
            ai_result=ai.get("ai_result"),
            ai_confidence=float(ai.get("confidence", 0)),

            image_hash=ai.get("image_hash"),
            perceptual_hash=ai.get("perceptual_hash"),
            authenticity_status=ai.get("authenticity_status"),
            authenticity_score=ai.get("authenticity_score"),
            duplicate_of_report_id=ai.get("duplicate_of_report_id"),

            timestamp=datetime.utcnow()
        )

        db.session.add(report)
        db.session.flush()

        selected_worker, distance_km = _pick_worker_for_report(report)

        assignment_note = None

        if selected_worker:
            report.assigned_worker_phone = selected_worker.phone
            report.assigned_by_admin = "AI Auto Assignment"
            report.assigned_at = datetime.utcnow()
            report.status = "Assigned"

            db.session.add(
                WorkerNotification(
                    worker_phone=selected_worker.phone,
                    title="New task assigned",
                    detail=f"{issue_type or 'Environmental'} issue near your location.",
                    category="info"
                )
            )
        else:
            if latitude is None or longitude is None:
                assignment_note = "Report location missing. Add map location to enable nearest-worker assignment."
            else:
                assignment_note = "No worker with GPS location available. Update worker latitude/longitude to enable nearest assignment."
            print("No nearest worker assigned. Report remains Pending.")

        db.session.commit()

        return jsonify({
            "message": "Report submitted successfully",
            "report_id": report.id,
            "report_code": report.report_code,
            "status": report.status,

            "assigned_worker": selected_worker.name if selected_worker else None,
            "assigned_worker_phone": selected_worker.phone if selected_worker else None,
            "distance_km": round(distance_km, 2) if distance_km is not None else None,
            "assignment_note": assignment_note,

            "severity": ai.get("severity"),
            "priority": ai.get("priority"),
            "priority_score": ai.get("priority_score"),
            "ai_result": ai.get("ai_result"),
            "confidence": ai.get("confidence"),

            "authenticity_status": ai.get("authenticity_status"),
            "authenticity_score": ai.get("authenticity_score"),

            "clutter_score": ai.get("clutter_score"),
            "detected_count": ai.get("detected_count"),
            "total_objects_seen": ai.get("total_objects_seen"),

            "recommendation": ai.get("recommendation"),
            "estimated_time": ai.get("estimated_time"),
            "insight": ai.get("insight"),
            "map_marker_color": ai.get("map_marker_color"),

            "duplicate": ai.get("duplicate", False),
            "duplicate_of_report_id": ai.get("duplicate_of_report_id"),

            "model_used": ai.get("model_used"),
            "detections": ai.get("detections", []),
            "garbage_explanation": ai.get("garbage_explanation"),
            "severity_explanation": ai.get("severity_explanation")
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


@report_bp.route("/reports/<int:report_id>/submit-resolution", methods=["POST"])
def submit_resolution(report_id):
    report = Report.query.get_or_404(report_id)

    if "after_image" not in request.files:
        return jsonify({"error": "After image required"}), 400

    after_image = request.files["after_image"]

    try:
        worker_lat = float(request.form.get("latitude"))
        worker_lon = float(request.form.get("longitude"))
    except Exception:
        return jsonify({"error": "Worker latitude and longitude are required"}), 400

    completion_note = (request.form.get("completion_note") or "").strip()

    filename = secure_filename(after_image.filename)
    after_filename = f"after_{report_id}_{filename}"

    after_path = os.path.join(Config.UPLOAD_FOLDER, after_filename)
    after_image.save(after_path)

    verification = verify_worker_resolution(
        report,
        after_path,
        worker_lat,
        worker_lon
    )

    report.worker_after_image = after_filename
    report.worker_after_latitude = worker_lat
    report.worker_after_longitude = worker_lon
    report.completion_image_path = after_filename
    report.completion_note = completion_note
    report.completed_by_worker_at = datetime.utcnow()

    report.resolution_ai_result = verification.get("ai_result")
    report.resolution_confidence = verification.get("confidence")
    report.resolution_distance_meters = verification.get("distance_meters")
    report.false_completion_flag = verification.get("false_completion_flag", False)

    if verification.get("verified"):
        report.status = "Awaiting Citizen Confirmation"
        report.resolution_status = "AI Verified"
    else:
        report.status = "Reopened"
        report.resolution_status = "Reopened"
        report.false_completion_flag = True

    db.session.commit()

    return jsonify({
        "message": "Resolution proof submitted",
        "status": report.status,
        "resolution_status": report.resolution_status,
        "verified": verification.get("verified"),
        "reason": verification.get("reason"),
        "distance_meters": verification.get("distance_meters"),
        "ai_result": verification.get("ai_result"),
        "confidence": verification.get("confidence"),
        "false_completion_flag": verification.get("false_completion_flag"),
        "resolution_explanation": verification.get("explanation")
    }), 200


@report_bp.route("/reports", methods=["GET"])
def get_reports():
    reports = Report.query.order_by(Report.id.desc()).all()

    response = []

    for r in reports:
        response.append({
            "id": r.id,
            "report_code": r.report_code,
            "image": _resolve_uploaded_image_url(r.image_path),
            "completion_image": _resolve_uploaded_image_url(r.completion_image_path),
            "worker_after_image": _resolve_uploaded_image_url(r.worker_after_image),

            "lat": float(r.latitude) if r.latitude is not None else None,
            "lng": float(r.longitude) if r.longitude is not None else None,

            "issue_type": r.issue_type,
            "description": r.description,
            "status": r.status,

            "severity": r.severity,
            "priority": r.priority or 0,
            "ai_result": r.ai_result,
            "ai_confidence": r.ai_confidence,

            "assigned_worker": r.assigned_worker_phone,
            "assigned_worker_phone": r.assigned_worker_phone,
            "assigned_by_admin": r.assigned_by_admin,
            "assigned_at": str(r.assigned_at) if r.assigned_at else None,

            "authenticity_status": r.authenticity_status,
            "authenticity_score": r.authenticity_score,
            "duplicate_of_report_id": r.duplicate_of_report_id,

            "completion_note": r.completion_note,
            "completed_by_worker_at": str(r.completed_by_worker_at) if r.completed_by_worker_at else None,
            "worker_completed": bool(r.completed_by_worker_at),
            "worker_completion_status": r.resolution_status,

            "worker_after_latitude": r.worker_after_latitude,
            "worker_after_longitude": r.worker_after_longitude,
            "resolution_status": r.resolution_status,
            "resolution_ai_result": r.resolution_ai_result,
            "resolution_confidence": r.resolution_confidence,
            "resolution_distance_meters": r.resolution_distance_meters,
            "citizen_verified": r.citizen_verified,
            "false_completion_flag": r.false_completion_flag,

            "timestamp": str(r.timestamp) if r.timestamp else None,
            "resolved_time": str(r.resolved_time) if r.resolved_time else None,
        })

    return jsonify(response), 200


@report_bp.route("/report/<int:id>/assign-worker", methods=["POST"])
def assign_worker(id):
    report = Report.query.get_or_404(id)
    data = request.json or {}

    requested_worker_phone = (data.get("worker_phone") or "").strip()
    admin_name = (data.get("admin_name") or "Admin").strip()

    workers = User.query.filter_by(role="worker").all()

    if not workers:
        return jsonify({"error": "No workers available"}), 400

    chosen_worker = None
    distance_km = None

    if requested_worker_phone:
        requested_phone_digits = "".join(
            ch for ch in requested_worker_phone if ch.isdigit()
        )

        chosen_worker = next(
            (w for w in workers if w.phone == requested_phone_digits),
            None
        )

        if not chosen_worker:
            return jsonify({"error": "Selected worker not found"}), 404

        if report.latitude is None or report.longitude is None:
            return jsonify({"error": "Report location missing. Unable to compute nearest assignment."}), 400

        if chosen_worker.worker_latitude is None or chosen_worker.worker_longitude is None:
            return jsonify({"error": "Selected worker GPS location missing. Update worker latitude/longitude first."}), 400

        distance_km = _haversine_km(
            float(report.latitude),
            float(report.longitude),
            float(chosen_worker.worker_latitude),
            float(chosen_worker.worker_longitude)
        )

    else:
        chosen_worker, distance_km = _pick_worker_for_report(report)

    if not chosen_worker:
        return jsonify({"error": "No valid GPS worker found"}), 400

    report.assigned_worker_phone = chosen_worker.phone
    report.assigned_by_admin = admin_name
    report.assigned_at = datetime.utcnow()
    report.status = "Assigned"

    db.session.add(
        WorkerNotification(
            worker_phone=chosen_worker.phone,
            title="New task assigned",
            detail=f"{report.issue_type or 'Environmental'} issue has been assigned to you.",
            category="info"
        )
    )

    db.session.commit()

    return jsonify({
        "message": "Task assigned successfully",
        "report_id": report.id,
        "assigned_worker_phone": chosen_worker.phone,
        "assigned_worker_name": chosen_worker.name,
        "assignment_distance_km": round(distance_km, 2) if distance_km is not None else None,
        "status": report.status
    }), 200


@report_bp.route("/report/<int:id>", methods=["PUT"])
def update_report(id):
    report = Report.query.get_or_404(id)
    data = request.json or {}

    report.status = data.get("status", report.status)

    if report.status == "Resolved":
        report.resolved_time = datetime.utcnow()

    db.session.commit()

    return jsonify({"message": "Updated", "status": report.status}), 200


@report_bp.route("/reports/<int:report_id>/citizen-confirm", methods=["POST"])
def citizen_confirm_resolution(report_id):
    report = Report.query.get_or_404(report_id)
    data = request.get_json() or {}

    confirmed = data.get("confirmed")

    if confirmed is True:
        report.citizen_verified = True
        report.status = "Resolved"
        report.resolution_status = "Resolved"
        report.false_completion_flag = False
        report.resolved_time = datetime.utcnow()
        message = "Report resolved successfully"
    else:
        report.citizen_verified = False
        report.status = "Reopened"
        report.resolution_status = "Reopened"
        report.false_completion_flag = True
        message = "Report reopened because citizen rejected completion"

    db.session.commit()

    return jsonify({
        "message": message,
        "status": report.status,
        "resolution_status": report.resolution_status,
        "citizen_verified": report.citizen_verified,
        "false_completion_flag": report.false_completion_flag
    }), 200


@report_bp.route("/report/<int:id>", methods=["DELETE"])
def delete_report(id):
    report = Report.query.get_or_404(id)

    db.session.delete(report)
    db.session.commit()

    return jsonify({"message": "Deleted"}), 200