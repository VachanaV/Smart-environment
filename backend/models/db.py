from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    report_code = db.Column(db.String(4), unique=True, index=True, nullable=True)

    # 📷 Image
    image_path = db.Column(db.String(200), nullable=False)

    # 📍 Location
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)

    # 📄 Report details
    issue_type = db.Column(db.String(100))
    description = db.Column(db.Text)

    # 📊 Status
    status = db.Column(db.String(50), default="Pending")

    # 👷 Assignment workflow
    assigned_worker_phone = db.Column(db.String(20), nullable=True)
    assigned_by_admin = db.Column(db.String(120), nullable=True)
    assigned_at = db.Column(db.DateTime, nullable=True)

    # ✅ Worker completion
    completion_note = db.Column(db.Text, nullable=True)
    completion_image_path = db.Column(db.String(255), nullable=True)
    completed_by_worker_at = db.Column(db.DateTime, nullable=True)

    # 🤖 AI FIELDS (VERY IMPORTANT)
    priority = db.Column(db.Float, default=0)
    severity = db.Column(db.String(20))          # High / Medium / Low
    ai_result = db.Column(db.String(50))         # Garbage / Not Garbage
    ai_confidence = db.Column(db.Float)          # %

    # 🔐 AI trust + cache fields
    image_hash = db.Column(db.String(128), index=True, nullable=True)
    perceptual_hash = db.Column(db.String(64), index=True, nullable=True)
    authenticity_status = db.Column(db.String(30), nullable=True)  # Real / Fake / Suspicious
    authenticity_score = db.Column(db.Float, nullable=True)        # %
    duplicate_of_report_id = db.Column(db.Integer, nullable=True)

    # 🕒 Time tracking
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_time = db.Column(db.DateTime, nullable=True)

    # Worker proof / resolution verification
    worker_after_image = db.Column(db.String(255), nullable=True)
    worker_after_latitude = db.Column(db.Float, nullable=True)
    worker_after_longitude = db.Column(db.Float, nullable=True)

    resolution_status = db.Column(db.String(50), default="Not Started")
    # Not Started / Worker Proof Submitted / AI Verified / Awaiting Citizen Confirmation / Resolved / Reopened

    resolution_ai_result = db.Column(db.String(100), nullable=True)
    resolution_confidence = db.Column(db.Float, nullable=True)

    resolution_distance_meters = db.Column(db.Float, nullable=True)
    citizen_verified = db.Column(db.Boolean, default=False)
    false_completion_flag = db.Column(db.Boolean, default=False)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)  # Hashed password
    address = db.Column(db.Text, nullable=False)
    worker_latitude = db.Column(db.Float, nullable=True)
    worker_longitude = db.Column(db.Float, nullable=True)
    role = db.Column(db.String(50), default="citizen")  # citizen, worker, admin
    
    # OTP fields for SMS-based login
    otp = db.Column(db.String(6), nullable=True)  # 6-digit OTP
    otp_expires_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WorkerTask(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    worker_phone = db.Column(db.String(20), nullable=False, index=True)
    issue_type = db.Column(db.String(120), nullable=False)
    ward = db.Column(db.String(120), nullable=False)
    priority = db.Column(db.String(20), default="low")  # high / medium / low
    location_label = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    latitude = db.Column(db.Float, nullable=True)
    longitude = db.Column(db.Float, nullable=True)
    status = db.Column(db.String(50), default="Assigned")
    reported_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    worker_note = db.Column(db.Text, nullable=True)
    proof_image_path = db.Column(db.String(255), nullable=True)
    final_status = db.Column(db.String(50), default="Pending Verification")
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class WorkerNotification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    worker_phone = db.Column(db.String(20), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    detail = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50), default="info")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class AdminAccount(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False, unique=True)
    phone = db.Column(db.String(20), nullable=False, unique=True)
    password = db.Column(db.String(255), nullable=False)
    otp = db.Column(db.String(6), nullable=True)
    otp_expires_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    password = db.Column(db.String(200))
