from flask import Blueprint, request, jsonify
from models.db import db, Report, User, WorkerNotification
from utils.file_handler import save_file
from config import Config
from utils.ai_pipeline import analyze_report_image
from utils.resolution_verifier import verify_worker_resolution
from werkzeug.utils import secure_filename
import os
import math
from datetime import datetime

report_bp = Blueprint("report_bp", __name__)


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


# CREATE REPORT
@report_bp.route("/report", methods=["POST"])
def create_report():
    if "image" not in request.files:
        return jsonify({"error": "Image missing"}), 400

    file = request.files["image"]
    data = request.form

    try:
        image_filename = save_file(file, Config.UPLOAD_FOLDER)
        image_path = os.path.join(Config.UPLOAD_FOLDER, image_filename)

        latitude = data.get("latitude")
        longitude = data.get("longitude")
        description = data.get("description") or ""
        issue_type = data.get("issue_type") or ""

        ai = analyze_report_image(
            image_path=image_path,
            description=description,
            issue_type=issue_type,
            latitude=latitude,
            longitude=longitude
        )

        final_image_filename = os.path.basename(ai.get("image_path") or image_path)

        if ai.get("ai_result") == "Rejected":
            return jsonify({
                "error": "Invalid report image",
                "ai_result": ai.get("ai_result"),
                "confidence": ai.get("confidence", 0),
                "authenticity_status": ai.get("authenticity_status"),
                "authenticity_score": ai.get("authenticity_score"),
                "insight": ai.get("insight"),
                "duplicate": ai.get("duplicate", False)
            }), 400

        report = Report(
            image_path=final_image_filename,
            latitude=latitude,
            longitude=longitude,
            issue_type=issue_type,
            description=description,
            status="Pending",

            # IMPORTANT:
            # priority column must store a number, not text like "Low"
            priority=ai.get("priority_score", 0),
            severity=ai.get("severity", "Low"),
            ai_result=ai.get("ai_result", "Unknown"),
            ai_confidence=ai.get("confidence", 0),

            image_hash=ai.get("image_hash"),
            perceptual_hash=ai.get("perceptual_hash"),
            authenticity_status=ai.get("authenticity_status"),
            authenticity_score=ai.get("authenticity_score"),
            duplicate_of_report_id=ai.get("duplicate_of_report_id"),
            timestamp=datetime.utcnow()
        )

        db.session.add(report)
        db.session.commit()

        return jsonify({
            "message": "Report submitted successfully",
            "report_id": report.id,

            "authenticity_status": ai.get("authenticity_status"),
            "authenticity_score": ai.get("authenticity_score"),

            "ai_result": ai.get("ai_result", "Unknown"),
            "confidence": ai.get("confidence", 0),

            "severity": ai.get("severity", "Low"),
            "priority": ai.get("priority", "Low"),
            "priority_score": ai.get("priority_score", 0),

            "recommendation": ai.get("recommendation"),
            "estimated_time": ai.get("estimated_time"),
            "insight": ai.get("insight"),
            "impact_score": ai.get("impact_score"),
            "map_marker_color": ai.get("map_marker_color"),

            "duplicate": ai.get("duplicate", False),
            "duplicate_of_report_id": ai.get("duplicate_of_report_id"),

            "model_used": ai.get("model_used"),
            "detections": ai.get("detections", []),

            # Dynamic AI values
            "detected_count": ai.get("detected_count", 0),
            "total_objects_seen": ai.get("total_objects_seen", 0),
            "clutter_score": ai.get("clutter_score", 0),
            "text_score": ai.get("text_score", 0),

            "garbage_explanation": ai.get("garbage_explanation"),
            "severity_explanation": ai.get("severity_explanation")
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# WORKER SUBMITS AFTER-CLEANING PROOF
@report_bp.route("/reports/<int:report_id>/submit-resolution", methods=["POST"])
def submit_resolution(report_id):
    report = Report.query.get_or_404(report_id)

    if "after_image" not in request.files:
        return jsonify({"error": "After-cleaning image is required"}), 400

    after_image = request.files["after_image"]
    worker_latitude = request.form.get("latitude")
    worker_longitude = request.form.get("longitude")

    if not worker_latitude or not worker_longitude:
        return jsonify({"error": "Worker location is required"}), 400

    filename = secure_filename(after_image.filename)
    after_filename = f"after_{report_id}_{filename}"

    after_path = os.path.join(Config.UPLOAD_FOLDER, after_filename)
    after_image.save(after_path)

    report.resolution_status = "Worker Proof Submitted"
    report.status = "Worker Proof Submitted"

    verification = verify_worker_resolution(
        report=report,
        after_image_path=after_path,
        worker_latitude=worker_latitude,
        worker_longitude=worker_longitude
    )

    report.worker_after_image = after_filename
    report.worker_after_latitude = float(worker_latitude)
    report.worker_after_longitude = float(worker_longitude)

    report.resolution_ai_result = verification.get("ai_result")
    report.resolution_confidence = verification.get("confidence", 0)
    report.resolution_distance_meters = verification.get("distance_meters")
    report.false_completion_flag = verification.get("false_completion_flag", False)

    if verification.get("verified"):
        report.resolution_status = "AI Verified"
        report.status = "Awaiting Citizen Confirmation"
    else:
        report.status = "Reopened"
        report.resolution_status = "Reopened"

    db.session.commit()

    return jsonify({
        "message": "Resolution proof submitted",
        "verified": verification.get("verified"),
        "status": report.status,
        "resolution_status": report.resolution_status,
        "reason": verification.get("reason"),
        "distance_meters": verification.get("distance_meters"),
        "ai_result": verification.get("ai_result"),
        "confidence": verification.get("confidence"),
        "false_completion_flag": verification.get("false_completion_flag"),
        "resolution_explanation": verification.get("explanation")
    }), 200


# GET ALL REPORTS
@report_bp.route("/reports", methods=["GET"])
def get_reports():
    reports = Report.query.all()
    response = []

    for r in reports:
        impact_score = round((r.priority or 0) / 10, 1)

        if r.severity == "High":
            insight = "High-density waste detected in public area"
        elif r.severity == "Medium":
            insight = "Moderate waste accumulation"
        else:
            insight = "Minor waste detected"

        response.append({
            "id": r.id,
            "image": f"http://localhost:5000/uploads/{r.image_path}" if r.image_path else None,
            "completion_image": f"http://localhost:5000/uploads/{r.completion_image_path}" if r.completion_image_path else None,
            "worker_after_image": f"http://localhost:5000/uploads/{r.worker_after_image}" if r.worker_after_image else None,

            "lat": float(r.latitude) if r.latitude else None,
            "lng": float(r.longitude) if r.longitude else None,

            "issue_type": r.issue_type,
            "description": r.description,
            "status": r.status,

            "assigned_worker_phone": r.assigned_worker_phone,
            "assigned_by_admin": r.assigned_by_admin,
            "assigned_at": str(r.assigned_at) if r.assigned_at else None,

            "completion_note": r.completion_note,
            "completed_by_worker_at": str(r.completed_by_worker_at) if r.completed_by_worker_at else None,

            # AI data
            "priority": r.priority or 0,
            "severity": r.severity,
            "ai_result": r.ai_result,
            "ai_confidence": r.ai_confidence,
            "timestamp": str(r.timestamp) if r.timestamp else None,

            # Trust/cache data
            "authenticity_status": r.authenticity_status,
            "authenticity_score": r.authenticity_score,
            "duplicate_of_report_id": r.duplicate_of_report_id,

            # Worker proof verification
            "worker_after_latitude": r.worker_after_latitude,
            "worker_after_longitude": r.worker_after_longitude,
            "resolution_status": r.resolution_status,
            "resolution_ai_result": r.resolution_ai_result,
            "resolution_confidence": r.resolution_confidence,
            "resolution_distance_meters": r.resolution_distance_meters,
            "citizen_verified": r.citizen_verified,
            "false_completion_flag": r.false_completion_flag,

            # Extra UI values
            "impact_score": impact_score,
            "insight": insight
        })

    return jsonify(response)


# ASSIGN WORKER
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

        if (
            report.latitude is not None
            and report.longitude is not None
            and chosen_worker.worker_latitude is not None
            and chosen_worker.worker_longitude is not None
        ):
            distance_km = _haversine_km(
                float(report.latitude),
                float(report.longitude),
                float(chosen_worker.worker_latitude),
                float(chosen_worker.worker_longitude)
            )

    else:
        geo_candidates = []

        if report.latitude is not None and report.longitude is not None:
            for worker in workers:
                if worker.worker_latitude is None or worker.worker_longitude is None:
                    continue

                geo_candidates.append((
                    worker,
                    _haversine_km(
                        float(report.latitude),
                        float(report.longitude),
                        float(worker.worker_latitude),
                        float(worker.worker_longitude)
                    )
                ))

        if geo_candidates:
            chosen_worker, distance_km = sorted(
                geo_candidates,
                key=lambda item: item[1]
            )[0]
        else:
            open_counts = {
                w.phone: Report.query.filter(
                    Report.assigned_worker_phone == w.phone,
                    Report.status.in_(["Assigned", "In Progress"])
                ).count()
                for w in workers
            }

            chosen_worker = sorted(
                workers,
                key=lambda w: open_counts[w.phone]
            )[0]

    report.assigned_worker_phone = chosen_worker.phone
    report.assigned_by_admin = admin_name
    report.assigned_at = datetime.utcnow()
    report.status = "Assigned"

    db.session.add(
        WorkerNotification(
            worker_phone=chosen_worker.phone,
            title="New task assigned",
            detail=f"{report.issue_type} has been assigned to you.",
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


# UPDATE REPORT
@report_bp.route("/report/<int:id>", methods=["PUT"])
def update_report(id):
    report = Report.query.get_or_404(id)
    data = request.json or {}

    report.status = data.get("status", report.status)

    if report.status == "Resolved":
        report.resolved_time = datetime.utcnow()

    db.session.commit()

    return jsonify({"message": "Updated"})


# CITIZEN CONFIRMS COMPLETION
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


# DELETE REPORT
@report_bp.route("/report/<int:id>", methods=["DELETE"])
def delete_report(id):
    report = Report.query.get_or_404(id)

    db.session.delete(report)
    db.session.commit()

    return jsonify({"message": "Deleted"})