from app import app
from models.db import db, Report
with app.app_context():
    remaining_count = db.session.query(Report).count()
    print(f"remaining_count={remaining_count}")
