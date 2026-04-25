from app import app
from models.db import db, Report
with app.app_context():
    deleted_count = db.session.query(Report).delete()
    db.session.commit()
    print(f"deleted_count={deleted_count}")
