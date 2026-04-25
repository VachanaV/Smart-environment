from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)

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

    # 🤖 AI FIELDS (VERY IMPORTANT)
    priority = db.Column(db.Float, default=0)
    severity = db.Column(db.String(20))          # High / Medium / Low
    ai_result = db.Column(db.String(50))         # Garbage / Not Garbage
    ai_confidence = db.Column(db.Float)          # %

    # 🕒 Time tracking
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_time = db.Column(db.DateTime, nullable=True)


class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100))
    password = db.Column(db.String(200))