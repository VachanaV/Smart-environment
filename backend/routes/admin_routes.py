from datetime import datetime, timedelta
import random
import re

from flask import Blueprint, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from models.db import AdminAccount, db
from utils.jwt_handler import generate_token
from utils.sms_handler import send_otp_sms

admin_bp = Blueprint("admin_bp", __name__)


def _normalize_phone(phone_value):
    return re.sub(r"\D", "", (phone_value or "").strip())


def _validate_bbmp_email(email_value):
    email = (email_value or "").strip().lower()
    return bool(email) and email.endswith("@bbmp.com") and "@" in email


@admin_bp.route("/admin/register", methods=["POST"])
def register_admin():
    data = request.json or {}

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = _normalize_phone(data.get("phone"))
    password = (data.get("password") or "").strip()

    if not name or not email or not phone or not password:
        return jsonify({"error": "Name, email, phone, and password are required"}), 400

    if not _validate_bbmp_email(email):
        return jsonify({"error": "Official email must end with @bbmp.com"}), 400

    if len(phone) != 10:
        return jsonify({"error": "Phone number must be 10 digits"}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    existing_phone = AdminAccount.query.filter_by(phone=phone).first()
    if existing_phone:
        return jsonify({"error": "Phone number already registered"}), 409

    existing_email = AdminAccount.query.filter_by(email=email).first()
    if existing_email:
        return jsonify({"error": "Email already registered"}), 409

    try:
        admin = AdminAccount(
            name=name,
            email=email,
            phone=phone,
            password=generate_password_hash(password),
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        db.session.add(admin)
        db.session.commit()

        return jsonify({
            "message": "✅ Admin registration successful!",
            "admin_id": admin.id,
            "name": admin.name,
            "email": admin.email,
            "phone": admin.phone
        }), 201
    except Exception as exc:
        db.session.rollback()
        return jsonify({"error": f"Admin registration failed: {str(exc)}"}), 500


@admin_bp.route("/admin/send-otp", methods=["POST"])
def send_admin_otp():
    data = request.json or {}
    phone = _normalize_phone(data.get("phone"))

    if len(phone) != 10:
        return jsonify({"error": "Invalid phone number"}), 400

    admin = AdminAccount.query.filter_by(phone=phone).first()
    if not admin:
        return jsonify({"error": "Admin not found. Please register first."}), 404

    try:
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        admin.otp = otp
        admin.otp_expires_at = datetime.utcnow() + timedelta(minutes=10)
        db.session.commit()

        sms_result = send_otp_sms(phone, otp)
        response = {
            "message": "✅ OTP sent successfully!",
            "phone": phone,
            "expires_in_minutes": 10
        }

        if sms_result.get("sms_sid") is None:
            response["otp_dev"] = otp

        return jsonify(response), 200
    except Exception as exc:
        db.session.rollback()
        return jsonify({"error": f"Failed to send OTP: {str(exc)}"}), 500


@admin_bp.route("/admin/verify-otp", methods=["POST"])
def verify_admin_otp():
    data = request.json or {}
    phone = _normalize_phone(data.get("phone"))
    otp = re.sub(r"\D", "", (data.get("otp") or "").strip())
    password = (data.get("password") or "").strip()

    if not phone or not otp or not password:
        return jsonify({"error": "Phone, OTP, and password are required"}), 400

    if len(otp) != 6:
        return jsonify({"error": "OTP must be 6 digits"}), 400

    admin = AdminAccount.query.filter_by(phone=phone).first()
    if not admin:
        return jsonify({"error": "Admin not found"}), 404

    if admin.otp != otp:
        return jsonify({"error": "Invalid OTP"}), 401

    if not admin.otp_expires_at or datetime.utcnow() > admin.otp_expires_at:
        return jsonify({"error": "OTP has expired. Request a new one."}), 401

    if not check_password_hash(admin.password, password):
        return jsonify({"error": "Invalid password"}), 401

    try:
        admin.otp = None
        admin.otp_expires_at = None
        db.session.commit()

        token = generate_token(admin.phone)
        return jsonify({
            "message": "✅ Admin login successful!",
            "admin_id": admin.id,
            "name": admin.name,
            "email": admin.email,
            "phone": admin.phone,
            "role": "admin",
            "token": token
        }), 200
    except Exception as exc:
        return jsonify({"error": f"Login failed: {str(exc)}"}), 500
