from flask import Blueprint, request, jsonify
from models.db import db, Report
from utils.file_handler import save_file
from config import Config

report_bp = Blueprint("report_bp", __name__)

# ✅ CREATE REPORT
@report_bp.route("/report", methods=["POST"])
def create_report():
    try:
        if "image" not in request.files:
            return jsonify({"error": "Image missing"}), 400

        file = request.files["image"]

        if file.filename == "":
            return jsonify({"error": "No file selected"}), 400

        data = request.form

        # ✅ Save file (handles validation inside)
        image_path = save_file(file, Config.UPLOAD_FOLDER)

        # ✅ Validate coordinates
        lat = data.get("latitude")
        lng = data.get("longitude")

        report = Report(
            image_path=image_path,
            latitude=float(lat) if lat else None,
            longitude=float(lng) if lng else None,
            issue_type=data.get("issue_type"),
            description=data.get("description"),
            status="Pending"
        )

        db.session.add(report)
        db.session.commit()

        return jsonify({"message": "Report submitted"}), 201

    except ValueError as e:
        # 🔥 catches invalid file type
        return jsonify({"error": str(e)}), 400

    except Exception as e:
        print("ERROR:", e)
        return jsonify({"error": "Something went wrong"}), 500


# ✅ GET ALL REPORTS
@report_bp.route("/reports", methods=["GET"])
def get_reports():
    reports = Report.query.all()

    return jsonify([
        {
            "id": r.id,
            "image": f"http://localhost:5000/uploads/{r.image_path}",  # ✅ FIX
            "lat": float(r.latitude) if r.latitude else None,
            "lng": float(r.longitude) if r.longitude else None,
            "issue_type": r.issue_type,
            "description": r.description,
            "status": r.status
        }
        for r in reports
    ])


# ✅ UPDATE REPORT
@report_bp.route("/report/<int:id>", methods=["PUT"])
def update_report(id):
    report = Report.query.get_or_404(id)
    data = request.json

    report.status = data.get("status", report.status)
    db.session.commit()

    return jsonify({"message": "Updated"})


# ✅ DELETE REPORT
@report_bp.route("/report/<int:id>", methods=["DELETE"])
def delete_report(id):
    report = Report.query.get_or_404(id)

    db.session.delete(report)
    db.session.commit()

    return jsonify({"message": "Deleted"})
@report_bp.route("/reports", methods=["DELETE"])
def delete_all_reports():
    Report.query.delete()
    db.session.commit()
    return jsonify({"message": "All reports deleted"})