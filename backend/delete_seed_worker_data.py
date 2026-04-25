import sqlite3
from pathlib import Path

db_path = Path('instance') / 'database.db'
if not db_path.exists():
    raise SystemExit(f"Database not found: {db_path}")

conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("DELETE FROM worker_task WHERE image_path LIKE ?", ('https://images.unsplash.com/%',))
worker_task_deleted = cur.rowcount

seed_messages = (
    'Overflowing Garbage Bin at Ward 12 has been assigned to you.',
    'Please address urgent waste spill near CMH Road.',
    'Your cleanup proof for a completed task was received.',
    'A previously submitted cleanup task has been verified.'
)
placeholders = ','.join(['?'] * len(seed_messages))
cur.execute(f"DELETE FROM worker_notification WHERE detail IN ({placeholders})", seed_messages)
worker_notification_deleted = cur.rowcount

conn.commit()
conn.close()

print(f"worker_task_deleted={worker_task_deleted}")
print(f"worker_notification_deleted={worker_notification_deleted}")
