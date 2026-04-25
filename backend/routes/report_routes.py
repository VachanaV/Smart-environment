from flask import Blueprint, request, jsonify
from models.db import db, Report
from utils.file_handler import save_file
from config import Config
from utils.ai_model import analyze_image
import os
from datetime import datetime

report_bp = Blueprint("report_bp", __name__)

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
            "lat": float(r.latitude) if r.latitude else None,
            "lng": float(r.longitude) if r.longitude else None,
            "issue_type": r.issue_type,
            "description": r.description,
            "status": r.status,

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