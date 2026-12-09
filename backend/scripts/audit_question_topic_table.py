import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import inspect, text
from app.database.connection import engine
inspector = inspect(engine)
print("\nQUESTION TOPIC MAPPING TABLE AUDIT")
print("=" * 65)
if not inspector.has_table("question_topic_mappings"):
    print("Table does not exist.")
else:
    print("\nCOLUMNS")
    for column in inspector.get_columns("question_topic_mappings"):
        print(column)
    print("\nPRIMARY KEY")
    print(inspector.get_pk_constraint("question_topic_mappings"))
    print("\nFOREIGN KEYS")
    for fk in inspector.get_foreign_keys("question_topic_mappings"):
        print(fk)
    print("\nUNIQUE CONSTRAINTS")
    for constraint in inspector.get_unique_constraints(
        "question_topic_mappings"
    ):
        print(constraint)
    print("\nINDEXES")
    for index in inspector.get_indexes("question_topic_mappings"):
        print(index)
    with engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM question_topic_mappings")
        ).scalar_one()
        version = connection.execute(
            text("SELECT version_num FROM alembic_version")
        ).scalar_one()
        print("\nEXISTING MAPPING RECORDS:", count)
        print("ALEMBIC REVISION:", version)
print("\nREAD-ONLY AUDIT COMPLETE")
