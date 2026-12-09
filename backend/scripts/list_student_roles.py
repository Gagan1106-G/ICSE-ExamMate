import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT id, full_name, role, is_active
        FROM students
        ORDER BY id
    """)).mappings().all()
print("\\nSTUDENT ACCOUNT ROLES")
print("=" * 65)
for row in rows:
    print(
        f"ID: {row['id']} | "
        f"Name: {row['full_name']} | "
        f"Role: {row['role']} | "
        f"Active: {row['is_active']}"
    )
