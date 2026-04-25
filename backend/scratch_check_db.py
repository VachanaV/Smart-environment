from app import app
from models.db import db, Report, User

with app.app_context():
    print("--- USERS ---")
    users = User.query.all()
    for u in users:
        print(f"ID: {u.id}, Name: {u.name}, Phone: '{u.phone}', Role: {u.role}, Lat: {u.worker_latitude}, Lng: {u.worker_longitude}")
    
    print("\n--- REPORTS ---")
    reports = Report.query.all()
    for r in reports:
        print(f"ID: {r.id}, Status: {r.status}, Assigned Phone: '{r.assigned_worker_phone}', Lat: {r.latitude}, Lng: {r.longitude}")
