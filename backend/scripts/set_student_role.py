import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
parser = argparse.ArgumentParser(
    description="Manually change a local ExamMate account role."
)
parser.add_argument("--student-id", type=int, required=True)
parser.add_argument(
    "--role",
    choices=["student", "reviewer", "admin"],
    required=True,
)
args = parser.parse_args()
with engine.connect() as conn:
    account = conn.execute(
        text("""
            SELECT id, full_name, role, is_active
            FROM students
            WHERE id = :student_id
        """),
        {"student_id": args.student_id},
    ).mappings().one_or_none()
if account is None:
    raise SystemExit("Student account not found.")
if not account["is_active"]:
    raise SystemExit("Inactive accounts cannot be promoted.")
print("\\nACCOUNT ROLE CHANGE")
print(f"Student ID: {account['id']}")
print(f"Name: {account['full_name']}")
print(f"Current role: {account['role']}")
print(f"New role: {args.role}")
confirmation = input(
    f"Type exactly SET ROLE {args.role} FOR STUDENT {args.student_id}: "
)
expected = f"SET ROLE {args.role} FOR STUDENT {args.student_id}"
if confirmation != expected:
    raise SystemExit("Confirmation did not match. No changes made.")
with engine.begin() as conn:
    conn.execute(
        text("""
            UPDATE students
            SET role = :role
            WHERE id = :student_id
        """),
        {
            "role": args.role,
            "student_id": args.student_id,
        },
    )
print("Account role updated successfully.")
