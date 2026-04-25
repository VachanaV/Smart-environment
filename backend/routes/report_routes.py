from flask import Blueprint, request, jsonify
from models.db import db, Report, User, WorkerNotification
from utils.file_handler import save_file
from config import Config
from utils.ai_model import analyze_image
import os
import math
from datetime import datetime

report_bp = Blueprint("report_bp", __name__)


def _haversine_km(lat1, lon1, lat2, lon2):
    earth_radius_km = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return earth_radius_km * c

# ✅ CREATE REPORT
@report_bp.route("/report", methods=["POST"])
def create_report():
    if "image" not in request.files:
        return jsonify({"error": "Image missing"}), 400

    file = request.files["image"]
    data = request.form

    try:
        # 📷 Save image
        image_filename = save_file(file, Config.UPLOAD_FOLDER)
        image_path = os.path.join(Config.UPLOAD_FOLDER, image_filename)

        # 🧠 AI Analysis
        ai_result, confidence, severity, priority = analyze_image(image_path)

        # ❌ BLOCK NON-GARBAGE
        if ai_result == "Not Garbage":
            os.remove(image_path)  # 🔥 delete useless file
            return jsonify({
                "error": "❌ Invalid image: Not garbage",
                "ai_result": ai_result,
                "confidence": confidence
            }), 400

        # 🧠 AI RECOMMENDATION
        if severity == "High":
            action = "Send immediate cleanup team"
            time = "2–4 hours"
            insight = "High-density waste detected in public area"
        elif severity == "Medium":
            action = "Schedule cleanup"
            time = "6–12 hours"
            insight = "Moderate waste accumulation"
        else:
            action = "Routine cleaning"
            time = "1–2 days"
            insight = "Minor waste detected"

        # 📊 IMPACT SCORE (0–10 scale)
        impact_score = round((priority or 0) / 10, 1)

        # 💾 SAVE TO DB
        report = Report(
            image_path=image_filename,
            latitude=data.get("latitude"),
            longitude=data.get("longitude"),
            issue_type=data.get("issue_type"),
            description=data.get("description"),
            status="Pending",

            # 🔥 AI DATA
            priority=priority,
            severity=severity,
            ai_result=ai_result,
            ai_confidence=confidence,
            timestamp=datetime.utcnow()
        )

        db.session.add(report)
        db.session.commit()

        # 📤 RESPONSE (VERY IMPORTANT FOR FRONTEND)
        return jsonify({
            "message": "✅ Report submitted successfully",
            "ai_result": ai_result,
            "confidence": confidence,
            "severity": severity,
            "priority": priority,
            "recommendation": action,
            "estimated_time": time,
            "insight": insight,
            "impact_score": impact_score
        }), 201

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ✅ GET ALL REPORTS
@report_bp.route("/reports", methods=["GET"])
def get_reports():
    reports = Report.query.all()

    response = []

    for r in reports:
        # 📊 Impact score
        impact_score = round((r.priority or 0) / 10, 1)

        # 🧠 Insight logic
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

            # 🔥 AI DATA
            "priority": r.priority or 0,
            "severity": r.severity,
            "ai_result": r.ai_result,
            "ai_confidence": r.ai_confidence,
            "timestamp": str(r.timestamp) if r.timestamp else None,

            # 🔥 EXTRA FEATURES
            "impact_score": impact_score,
            "insight": insight
        })

    return jsonify(response)


@report_bp.route("/report/<int:id>/assign-worker", methods=["POST"])
def assign_worker(id):
    report = Report.query.get_or_404(id)
    data = request.json or {}

    # Optional: admin can pass worker_phone directly. If missing, auto pick by area text match/fallback.
    requested_worker_phone = (data.get("worker_phone") or "").strip()
    admin_name = (data.get("admin_name") or "Admin").strip()

    workers = User.query.filter_by(role="worker").all()
    if not workers:
        return jsonify({"error": "No workers available"}), 400

    chosen_worker = None
    distance_km = None

    if requested_worker_phone:
        requested_phone_digits = "".join(ch for ch in requested_worker_phone if ch.isdigit())
        chosen_worker = next((w for w in workers if w.phone == requested_phone_digits), None)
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
        # True nearest-worker assignment if report and worker coordinates are available.
        geo_candidates = []
        if report.latitude is not None and report.longitude is not None:
            for worker in workers:
                if worker.worker_latitude is None or worker.worker_longitude is None:
                    continue
                geo_candidates.append(
                    (
                        worker,
                        _haversine_km(
                            float(report.latitude),
                            float(report.longitude),
                            float(worker.worker_latitude),
                            float(worker.worker_longitude)
                        )
                    )
                )

        if geo_candidates:
            chosen_worker, distance_km = sorted(geo_candidates, key=lambda item: item[1])[0]
        else:
            # Fallback to least-loaded worker when coordinates are missing.
            open_counts = {
                w.phone: Report.query.filter(
                    Report.assigned_worker_phone == w.phone,
                    Report.status.in_(["Assigned", "In Progress"])
                ).count()
                for w in workers
            }
            chosen_worker = sorted(workers, key=lambda w: open_counts[w.phone])[0]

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


# ✅ UPDATE REPORT
@report_bp.route("/report/<int:id>", methods=["PUT"])
def update_report(id):
    report = Report.query.get_or_404(id)
    data = request.json

    report.status = data.get("status", report.status)

    # ✅ SAVE RESOLVED TIME
    if report.status == "Resolved":
        report.resolved_time = datetime.utcnow()

    db.session.commit()

    return jsonify({"message": "Updated"})


# ✅ DELETE REPORT
@report_bp.route("/report/<int:id>", methods=["DELETE"])
def delete_report(id):
    report = Report.query.get_or_404(id)

    db.session.delete(report)
    db.session.commit()

    return jsonify({"message": "Deleted"})