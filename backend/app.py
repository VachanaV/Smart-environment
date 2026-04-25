from flask import Flask, send_from_directory
from flask_cors import CORS
from config import Config
from models.db import db
from routes.report_routes import report_bp
from routes.admin_routes import admin_bp
from routes.user_routes import user_bp
from routes.worker_routes import worker_bp
from flask_jwt_extended import JWTManager
from sqlalchemy import inspect, text
import os

app = Flask(__name__)
app.config.from_object(Config)

# Enable CORS with proper configuration
CORS(app, resources={
    r"/api/*": {
        "origins": [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000"
        ],
        "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"],
        "supports_credentials": True
    }
})

# Initialize extensions
db.init_app(app)
JWTManager(app)

# Register Blueprints
app.register_blueprint(report_bp, url_prefix="/api")
app.register_blueprint(admin_bp, url_prefix="/api")
app.register_blueprint(user_bp, url_prefix="/api")
app.register_blueprint(worker_bp, url_prefix="/api")

# Upload folder setup
UPLOAD_FOLDER = Config.UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


# Serve uploaded images
@app.route("/uploads/<path:filename>")
def serve_upload(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


# Create database tables and run lightweight SQLite-safe migrations
with app.app_context():
    db.create_all()

    inspector = inspect(db.engine)

    # -----------------------------
    # Report table migrations
    # -----------------------------
    report_columns = {col["name"] for col in inspector.get_columns("report")}
    alter_statements = []

    if "assigned_worker_phone" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN assigned_worker_phone VARCHAR(20)"
        )

    if "assigned_by_admin" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN assigned_by_admin VARCHAR(120)"
        )

    if "assigned_at" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN assigned_at DATETIME"
        )

    if "completion_note" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN completion_note TEXT"
        )

    if "completion_image_path" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN completion_image_path VARCHAR(255)"
        )

    if "completed_by_worker_at" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN completed_by_worker_at DATETIME"
        )

    if "image_hash" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN image_hash VARCHAR(128)"
        )

    if "perceptual_hash" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN perceptual_hash VARCHAR(64)"
        )

    if "authenticity_status" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN authenticity_status VARCHAR(30)"
        )

    if "authenticity_score" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN authenticity_score FLOAT"
        )

    if "duplicate_of_report_id" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN duplicate_of_report_id INTEGER"
        )

    # Worker proof / resolution verification fields
    if "worker_after_image" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN worker_after_image VARCHAR(255)"
        )

    if "worker_after_latitude" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN worker_after_latitude FLOAT"
        )

    if "worker_after_longitude" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN worker_after_longitude FLOAT"
        )

    if "resolution_status" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN resolution_status VARCHAR(50) DEFAULT 'Not Started'"
        )

    if "resolution_ai_result" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN resolution_ai_result VARCHAR(100)"
        )

    if "resolution_confidence" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN resolution_confidence FLOAT"
        )

    if "resolution_distance_meters" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN resolution_distance_meters FLOAT"
        )

    if "citizen_verified" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN citizen_verified BOOLEAN DEFAULT 0"
        )

    if "false_completion_flag" not in report_columns:
        alter_statements.append(
            "ALTER TABLE report ADD COLUMN false_completion_flag BOOLEAN DEFAULT 0"
        )

    # -----------------------------
    # User table migrations
    # -----------------------------
    user_columns = {col["name"] for col in inspector.get_columns("user")}
    user_alter_statements = []

    if "worker_latitude" not in user_columns:
        user_alter_statements.append(
            "ALTER TABLE user ADD COLUMN worker_latitude FLOAT"
        )

    if "worker_longitude" not in user_columns:
        user_alter_statements.append(
            "ALTER TABLE user ADD COLUMN worker_longitude FLOAT"
        )

    # Execute migrations
    for statement in alter_statements:
        db.session.execute(text(statement))

    for statement in user_alter_statements:
        db.session.execute(text(statement))

    if alter_statements or user_alter_statements:
        db.session.commit()


# Root route
@app.route("/")
def home():
    return {
        "message": "Smart Environmental Monitoring Backend Running 🚀"
    }


# Debug: Print all routes
print(app.url_map)


# Run server
if __name__ == "__main__":
    app.run(debug=True)