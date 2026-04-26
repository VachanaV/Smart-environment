from datetime import datetime
import os

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from config import Config
from models.db import Report, User, WorkerNotification, db
from utils.file_handler import save_file
from utils.resolution_verifier import verify_worker_resolution

worker_bp = Blueprint("worker_bp", __name__)


def _get_worker_or_error():
    phone = get_jwt_identity()
    user = User.query.filter_by(phone=phone).first()

    if not user:
        return None, (jsonify({"error": "User not found"}), 404)

    if user.role != "worker":
        return None, (jsonify({"error": "Worker access only"}), 403)

    return user, None


def _image_url(value):
    if not value:
        return None

    if value.startswith("http://") or value.startswith("https://"):
        return value

    filename = os.path.basename(value.strip())
    if not filename:
        return None

    direct_path = os.path.join(Config.UPLOAD_FOLDER, filename)
    if os.path.exists(direct_path):
        return f"http://localhost:5000/uploads/{filename}"

    stem, _ = os.path.splitext(filename)
    for extension in (".jpg", ".jpeg", ".png", ".webp"):
        fallback_name = f"{stem}{extension}"
        fallback_path = os.path.join(Config.UPLOAD_FOLDER, fallback_name)
        if os.path.exists(fallback_path):
            return f"http://localhost:5000/uploads/{fallback_name}"

    # Last-resort placeholder to avoid broken image icons on worker cards.
    placeholder = os.path.join(Config.UPLOAD_FOLDER, "garbage.jpg")
    if os.path.exists(placeholder):
        return "http://localhost:5000/uploads/garbage.jpg"

    return None


def _serialize_report(report):
    location_label = (
        f"{float(report.latitude):.4f}, {float(report.longitude):.4f}"
        if report.latitude is not None and report.longitude is not None
        else "Location not provided"
    )

    return {
        "id": report.id,
        "reportCode": report.report_code,
        "issueType": report.issue_type,
        "ward": location_label,
        "priority": (report.severity or "Low").lower(),
        "reportedAt": report.timestamp.strftime("%Y-%m-%d %I:%M %p") if report.timestamp else None,
        "status": report.status,
        "description": report.description,
        "image": _image_url(report.image_path),
        "locationLabel": location_label,
        "lat": float(report.latitude) if report.latitude else None,
        "lng": float(report.longitude) if report.longitude else None,
        "workerNote": report.completion_note,
        "proofImage": _image_url(report.completion_image_path),
        "completedOn": report.completed_by_worker_at.strftime("%Y-%m-%d") if report.completed_by_worker_at else None,
        "workerCompleted": bool(report.completed_by_worker_at),
        "workerCompletedAt": report.completed_by_worker_at.isoformat() if report.completed_by_worker_at else None,
        "finalStatus": report.status
    }


def _serialize_notification(notification):
    return {
        "id": notification.id,
        "title": notification.title,
        "detail": notification.detail,
        "category": notification.category,
        "time": notification.created_at.strftime("%b %d, %I:%M %p") if notification.created_at else None
    }


@worker_bp.route("/worker/dashboard", methods=["GET"])
@jwt_required()
def get_worker_dashboard():
    worker, error_response = _get_worker_or_error()
    if error_response:
        return error_response

    tasks = Report.query.filter_by(assigned_worker_phone=worker.phone).order_by(Report.timestamp.desc()).all()
    notifications = WorkerNotification.query.filter_by(worker_phone=worker.phone).order_by(WorkerNotification.created_at.desc()).all()

    active_statuses = ["Assigned", "In Progress", "Reopened"]
    active_tasks_count = len([task for task in tasks if task.status in active_statuses])

    # Keep all worker jobs visible in Assigned Tasks, including completed ones.
    assigned_tasks = tasks
    history = [
        task
        for task in tasks
        if task.status in [
            "Worker Proof Submitted",
            "AI Verified",
            "Awaiting Citizen Confirmation",
            "Completed",
            "Resolved"
        ]
    ]

    completed_by_worker_count = len([task for task in tasks if task.completed_by_worker_at is not None])

    summary = {
        "workerName": worker.name,
        "assignedWard": worker.address,
        "tasksToday": active_tasks_count,
        "completedTasks": completed_by_worker_count
    }

    profile = {
        "name": worker.name,
        "email": f"{worker.name.lower().replace(' ', '.')}.{worker.phone}@smartenv.local",
        "phone": worker.phone,
        "department": "Waste Collection & Field Ops",
        "assignedWard": worker.address,
        "role": worker.role
    }

    return jsonify({
        "profile": profile,
        "summary": summary,
        "assignedTasks": [_serialize_report(task) for task in assigned_tasks],
        "history": [_serialize_report(task) for task in history],
        "notifications": [_serialize_notification(notification) for notification in notifications]
    }), 200


@worker_bp.route("/worker/proof", methods=["POST"])
@jwt_required()
def submit_proof():
    worker, error_response = _get_worker_or_error()
    if error_response:
        return error_response

    task_id = request.form.get("task_id")
    note = request.form.get("note", "").strip()
    file = request.files.get("image")
    latitude = request.form.get("latitude")
    longitude = request.form.get("longitude")

    if not task_id or not file:
        return jsonify({"error": "Task and proof image are required"}), 400

    task = Report.query.filter_by(id=task_id, assigned_worker_phone=worker.phone).first()
    if not task:
        return jsonify({"error": "Task not found for this worker"}), 404

    try:
        proof_filename = save_file(file, Config.UPLOAD_FOLDER)

        task.status = "Worker Proof Submitted"
        task.resolution_status = "Worker Proof Submitted"

        task.worker_after_image = proof_filename

        parsed_latitude = None
        parsed_longitude = None
        if latitude not in (None, "") and longitude not in (None, ""):
            parsed_latitude = float(latitude)
            parsed_longitude = float(longitude)

        task.worker_after_latitude = parsed_latitude
        task.worker_after_longitude = parsed_longitude

        task.completion_image_path = proof_filename
        task.completion_note = note or "Work completed by worker"
        task.completed_by_worker_at = datetime.utcnow()

        verification = None
        if parsed_latitude is not None and parsed_longitude is not None:
            verification = verify_worker_resolution(
                report=task,
                after_image_path=os.path.join(Config.UPLOAD_FOLDER, proof_filename),
                worker_latitude=parsed_latitude,
                worker_longitude=parsed_longitude
            )

            task.resolution_ai_result = verification.get("ai_result")
            task.resolution_confidence = verification.get("confidence")
            task.resolution_distance_meters = verification.get("distance_meters")
            task.false_completion_flag = verification.get("false_completion_flag", False)

            if verification.get("verified"):
                task.status = "Resolved"
                task.resolution_status = "Resolved"
                task.resolved_time = datetime.utcnow()
                notification_detail = f"Proof submitted for report #{task.id}. Automatically marked resolved."
                notification_category = "success"
            else:
                task.status = "Reopened"
                task.resolution_status = "Reopened"
                notification_detail = f"Proof for report #{task.id} failed verification: {verification.get('reason')}"
                notification_category = "warning"
        else:
            notification_detail = f"Proof submitted for report #{task.id}. Awaiting review."
            notification_category = "info"

        db.session.add(
            WorkerNotification(
                worker_phone=worker.phone,
                title="Proof verification completed",
                detail=notification_detail,
                category=notification_category
            )
        )

        db.session.commit()

        return jsonify({
            "message": "Proof submitted successfully",
            "task": _serialize_report(task),
            "verification": verification
        }), 200
    except Exception as exc:
        db.session.rollback()
        return jsonify({"error": str(exc)}), 500
