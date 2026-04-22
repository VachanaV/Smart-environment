from flask import Blueprint, request, jsonify
from models.db import Admin
from werkzeug.security import check_password_hash
from utils.jwt_handler import generate_token

admin_bp = Blueprint("admin_bp", __name__)

@admin_bp.route("/api/admin/login", methods=["POST"])
def login():
    data = request.json
    admin = Admin.query.filter_by(username=data["username"]).first()

    if admin and check_password_hash(admin.password, data["password"]):
        token = generate_token(admin.username)
        return jsonify({"token": token})

    return jsonify({"error": "Invalid credentials"}), 401