import json
from datetime import datetime
from werkzeug.security import generate_password_hash

from app import app
from models.db import db, User, Report
from utils.jwt_handler import generate_token

result = {}
worker_phone = "9000000001"

with app.app_context():
    worker = User.query.filter_by(phone=worker_phone).first()
    if not worker:
        worker = User(
            name="Worker 9000000001",
            phone=worker_phone,
            password=generate_password_hash("workerpass123"),
            address="Ward 1",
            role="worker"
        )
        db.session.add(worker)
        db.session.commit()
        result["worker_created"] = True
    else:
        result["worker_created"] = False

    pending = Report.query.filter_by(status="Pending").order_by(Report.id.asc()).first()
    if not pending:
        pending = Report(
            image_path="test-placeholder.jpg",
            latitude=12.9716,
            longitude=77.5946,
            issue_type="Garbage",
            description="Auto-created pending report for assignment test",
            status="Pending",
            created_at=datetime.utcnow(),
            timestamp=datetime.utcnow()
        )
        db.session.add(pending)
        db.session.commit()
        result["pending_created"] = True
    else:
        result["pending_created"] = False

    report_id = pending.id

client = app.test_client()

assign_resp = client.post(
    f"/api/report/{report_id}/assign-worker",
    json={"admin_name": "Admin Test"}
)
assign_json = assign_resp.get_json(silent=True)

with app.app_context():
    refreshed = db.session.get(Report, report_id)
    db_status = refreshed.status if refreshed else None
    db_assigned = refreshed.assigned_worker_phone if refreshed else None
    token = generate_token(worker_phone)

dash_resp = client.get(
    "/api/worker/dashboard",
    headers={"Authorization": f"Bearer {token}"}
)
dash_json = dash_resp.get_json(silent=True)

result.update({
    "worker_phone": worker_phone,
    "report_id": report_id,
    "assign_status_code": assign_resp.status_code,
    "assign_response": {
        "message": assign_json.get("message") if isinstance(assign_json, dict) else None,
        "assigned_worker_phone": assign_json.get("assigned_worker_phone") if isinstance(assign_json, dict) else None,
        "status": assign_json.get("status") if isinstance(assign_json, dict) else None,
    },
    "db_report_status": db_status,
    "db_assigned_worker_phone": db_assigned,
    "dashboard_status_code": dash_resp.status_code,
    "dashboard_summary": {
        "workerName": dash_json.get("summary", {}).get("workerName") if isinstance(dash_json, dict) else None,
        "tasksToday": dash_json.get("summary", {}).get("tasksToday") if isinstance(dash_json, dict) else None,
        "completedTasks": dash_json.get("summary", {}).get("completedTasks") if isinstance(dash_json, dict) else None,
        "assignedTasks_count": len(dash_json.get("assignedTasks", [])) if isinstance(dash_json, dict) else None,
        "notifications_count": len(dash_json.get("notifications", [])) if isinstance(dash_json, dict) else None,
    }
})

print(json.dumps(result, indent=2))
