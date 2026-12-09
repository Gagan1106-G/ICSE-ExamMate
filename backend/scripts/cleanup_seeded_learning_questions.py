import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
TARGETS = ["learning_examples", "practice_questions"]
BACKUPS = {
    "learning_examples": "backup_learning_examples_20261205",
    "practice_questions": "backup_practice_questions_20261205",
}
inspector = inspect(engine)
tables = set(inspector.get_table_names())
print("\nLEARNING CONTENT CLEANUP")
print("=" * 55)
for table in TARGETS:
    if table not in tables:
        raise RuntimeError(f"Required table missing: {table}")
    backup = BACKUPS[table]
    if backup in tables:
        raise RuntimeError(
            f"Backup table already exists: {backup}. "
            "Rename the backup before running again."
        )
# Check whether another table has a foreign key to either target.
references = []
for table in tables:
    for fk in inspector.get_foreign_keys(table):
        if fk.get("referred_table") in TARGETS:
            references.append(
                (table, fk.get("constrained_columns"),
                 fk.get("referred_table"))
            )
if references:
    print("\nABORTED: Other tables reference the cleanup targets:")
    for item in references:
        print(" ", item)
    raise RuntimeError("Review these dependencies before deleting.")
with engine.begin() as conn:
    counts = {}
    for table in TARGETS:
        counts[table] = conn.execute(
            text(f'SELECT COUNT(*) FROM "{table}"')
        ).scalar_one()
    print("\nROWS TO BACK UP AND DELETE:")
    for table, count in counts.items():
        print(f"  {table}: {count}")
    expected = {
        "learning_examples": 146,
        "practice_questions": 335,
    }
    if counts != expected:
        raise RuntimeError(
            f"Counts differ from the audited values: {counts}. "
            "No changes made."
        )
    # Back up complete rows before deleting anything.
    for table in TARGETS:
        backup = BACKUPS[table]
        conn.execute(text(
            f'CREATE TABLE "{backup}" AS TABLE "{table}"'
        ))
    # Verify backup counts before deletion.
    for table in TARGETS:
        backup = BACKUPS[table]
        copied = conn.execute(
            text(f'SELECT COUNT(*) FROM "{backup}"')
        ).scalar_one()
        if copied != counts[table]:
            raise RuntimeError(
                f"Backup verification failed for {table}: "
                f"{copied} instead of {counts[table]}"
            )
    # Delete only the two targeted content tables.
    for table in TARGETS:
        conn.execute(text(f'DELETE FROM "{table}"'))
    # Verify both tables are empty.
    for table in TARGETS:
        remaining = conn.execute(
            text(f'SELECT COUNT(*) FROM "{table}"')
        ).scalar_one()
        if remaining != 0:
            raise RuntimeError(
                f"Deletion verification failed for {table}: "
                f"{remaining} rows remain"
            )
print("\nCLEANUP SUCCESSFUL")
print("=" * 55)
for table in TARGETS:
    print(f"  {table}: {counts[table]} deleted")
    print(f"  Backup: {BACKUPS[table]}")
print("\nOther learning and syllabus tables were not modified.")
