from flask import Blueprint, request, jsonify
from models.db import db, User
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from utils.jwt_handler import generate_token
from utils.location_utils import geocode_area_to_coords
from utils.sms_handler import send_otp_sms
import re
import random
import os

user_bp = Blueprint("user_bp", __name__)


def _parse_optional_float(value, field_name):
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field_name} must be a valid number")


# ✅ REGISTER USER
@user_bp.route("/register", methods=["POST"])
def register():
    data = request.json
    role = data.get("role", "citizen").lower().strip()

    if role not in ["citizen", "worker", "admin"]:
        return jsonify({"error": "Invalid role"}), 400

    # Validate required fields
    if not data.get("name") or not data.get("phone") or not data.get("password"):
        return jsonify({"error": "Name, phone, and password are required"}), 400

    if role == "worker" and not data.get("assigned_area"):
        return jsonify({"error": "Assigned area is required for worker registration"}), 400

    if role != "worker" and not data.get("address"):
        return jsonify({"error": "Address is required"}), 400

    name = data.get("name").strip()
    phone = data.get("phone").strip()
    address = data.get("address", "").strip()
    assigned_area = data.get("assigned_area", "").strip()
    worker_latitude = data.get("worker_latitude")
    worker_longitude = data.get("worker_longitude")
    password = data.get("password").strip()

    if role == "worker":
        # Store assigned area in address field for worker profiles
        address = assigned_area

    # Validate password length
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters"}), 400

    # Validate phone format (10 digits)
    phone_digits = re.sub(r"\D", "", phone)
    if len(phone_digits) != 10:
        return jsonify({"error": "Phone number must be 10 digits"}), 400

    # Check if phone already exists
    existing_user = User.query.filter_by(phone=phone_digits).first()
    if existing_user:
        return jsonify({"error": "Phone number already registered"}), 409

    try:
        parsed_worker_latitude = None
        parsed_worker_longitude = None

        if role == "worker":
            parsed_worker_latitude = _parse_optional_float(worker_latitude, "worker_latitude")
            parsed_worker_longitude = _parse_optional_float(worker_longitude, "worker_longitude")

            if parsed_worker_latitude is None or parsed_worker_longitude is None:
                parsed_worker_latitude, parsed_worker_longitude = geocode_area_to_coords(assigned_area)

            if parsed_worker_latitude is None or parsed_worker_longitude is None:
                return jsonify({
                    "error": "Unable to derive worker GPS from the area name. Please enter a more specific area or provide latitude/longitude."
                }), 400

        # Hash the password
        hashed_password = generate_password_hash(password)

        # Create new user
        new_user = User(
            name=name,
            phone=phone_digits,
            password=hashed_password,
            address=address,
            worker_latitude=parsed_worker_latitude,
            worker_longitude=parsed_worker_longitude,
            role=role,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )

        db.session.add(new_user)
        db.session.commit()

        return jsonify({
            "message": "✅ Registration successful!",
            "user_id": new_user.id,
            "name": new_user.name,
            "phone": new_user.phone,
            "role": new_user.role,
            "assigned_area": assigned_area if role == "worker" else None,
            "worker_latitude": new_user.worker_latitude,
            "worker_longitude": new_user.worker_longitude
        }), 201

    except Exception as e:
        db.session.rollback()
        print(f"❌ Registration error: {e}")
        return jsonify({"error": f"Registration failed: {str(e)}"}), 500


# ✅ SEND OTP TO USER'S PHONE
@user_bp.route("/send-otp", methods=["POST"])
def send_otp():
    data = request.json
    phone = data.get("phone", "").strip()

    # Validate phone format
    phone_digits = re.sub(r"\D", "", phone)
    if len(phone_digits) != 10:
        return jsonify({"error": "Invalid phone number"}), 400

    # Check if user exists
    user = User.query.filter_by(phone=phone_digits).first()
    if not user:
        return jsonify({"error": "User not found. Please register first."}), 404

    try:
        # Generate 6-digit OTP
        otp = "".join([str(random.randint(0, 9)) for _ in range(6)])
        
        # Set OTP expiry to 10 minutes from now
        otp_expires_at = datetime.utcnow() + timedelta(minutes=10)

        # Save OTP to database
        user.otp = otp
        user.otp_expires_at = otp_expires_at
        db.session.commit()

        # Send OTP via SMS handler (Twilio if configured, console fallback in dev)
        sms_result = send_otp_sms(phone_digits, otp)

        if not sms_result.get("success"):
            return jsonify({"error": sms_result.get("message", "Failed to send OTP. Please try again.")}), 500

        response = {
            "message": "✅ OTP sent successfully!",
            "phone": phone_digits,
            "expires_in_minutes": 10
        }

        # Keep otp_dev only in development fallback mode
        if sms_result.get("sms_sid") is None:
            response["otp_dev"] = otp

        return jsonify(response), 200

    except Exception as e:
        db.session.rollback()
        print(f"❌ Send OTP error: {e}")
        return jsonify({"error": "Failed to send OTP"}), 500


# ✅ VERIFY OTP AND LOGIN
@user_bp.route("/verify-otp", methods=["POST"])
def verify_otp():
    data = request.json
    phone = data.get("phone", "").strip()
    otp = re.sub(r"\D", "", data.get("otp", "").strip())
    password = data.get("password", "").strip()
    expected_role = data.get("role", "").strip().lower()

    # Validate inputs
    if not phone or not otp or not password:
        return jsonify({"error": "Phone, OTP, and password are required"}), 400

    if len(otp) != 6:
        return jsonify({"error": "OTP must be 6 digits"}), 400

    # Validate phone format
    phone_digits = re.sub(r"\D", "", phone)
    if len(phone_digits) != 10:
        return jsonify({"error": "Invalid phone number"}), 400

    # Find user
    user = User.query.filter_by(phone=phone_digits).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    if expected_role and user.role != expected_role:
        return jsonify({"error": f"This number is not registered as {expected_role}"}), 403

    # Check if OTP is correct and not expired
    if user.otp != otp:
        return jsonify({"error": "Invalid OTP"}), 401

    if not user.otp_expires_at or datetime.utcnow() > user.otp_expires_at:
        return jsonify({"error": "OTP has expired. Request a new one."}), 401

    # Verify password
    if not check_password_hash(user.password, password):
        return jsonify({"error": "Invalid password"}), 401

    try:
        # Clear OTP after successful verification
        user.otp = None
        user.otp_expires_at = None
        db.session.commit()

        # Generate JWT token
        token = generate_token(user.phone)

        return jsonify({
            "message": "✅ Login successful!",
            "user_id": user.id,
            "name": user.name,
            "phone": user.phone,
            "role": user.role,
            "token": token
        }), 200

    except Exception as e:
        print(f"❌ OTP verification error: {e}")
        return jsonify({"error": "Login failed"}), 500


# ✅ GET USER BY PHONE
@user_bp.route("/user/<phone>", methods=["GET"])
def get_user(phone):
    phone_digits = re.sub(r"\D", "", phone)
    user = User.query.filter_by(phone=phone_digits).first()

    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify({
        "id": user.id,
        "name": user.name,
        "phone": user.phone,
        "address": user.address,
        "worker_latitude": user.worker_latitude,
        "worker_longitude": user.worker_longitude,
        "role": user.role,
        "assigned_area": user.address if user.role == "worker" else None,
        "created_at": str(user.created_at)
    }), 200


# ✅ UPDATE USER
@user_bp.route("/user/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    user = User.query.get_or_404(user_id)
    data = request.json

    if "name" in data:
        user.name = data["name"].strip()
    if "address" in data:
        user.address = data["address"].strip()
    if "phone" in data:
        new_phone = re.sub(r"\D", "", data["phone"])
        if len(new_phone) != 10:
            return jsonify({"error": "Phone number must be 10 digits"}), 400
        existing = User.query.filter_by(phone=new_phone).first()
        if existing and existing.id != user_id:
            return jsonify({"error": "Phone number already in use"}), 409
        user.phone = new_phone
    if "worker_latitude" in data:
        user.worker_latitude = _parse_optional_float(data["worker_latitude"], "worker_latitude")
    if "worker_longitude" in data:
        user.worker_longitude = _parse_optional_float(data["worker_longitude"], "worker_longitude")
    if "password" in data:
        if len(data["password"]) < 6:
            return jsonify({"error": "Password must be at least 6 characters"}), 400
        user.password = generate_password_hash(data["password"])

    user.updated_at = datetime.utcnow()
    db.session.commit()

    return jsonify({
        "message": "User updated successfully",
        "id": user.id,
        "name": user.name,
        "phone": user.phone,
        "address": user.address
    }), 200


# ✅ DELETE USER
@user_bp.route("/user/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()

    return jsonify({"message": "User deleted successfully"}), 200
