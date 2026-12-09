import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subtopic import Subtopic
db = SessionLocal()
try:
    rows = db.execute(
        select(
            Topic.id,
            Topic.title,
            Subtopic.id,
            Subtopic.subtopic_number,
            Subtopic.title
        )
        .join(Subtopic, Subtopic.topic_id == Topic.id)
        .join(Chapter, Topic.chapter_id == Chapter.id)
        .join(SyllabusVersion, Chapter.syllabus_version_id == SyllabusVersion.id)
        .join(Subject, SyllabusVersion.subject_id == Subject.id)
        .where(
            Subject.name == "Mathematics",
            SyllabusVersion.id == 1
        )
        .order_by(Topic.id, Subtopic.subtopic_number)
    ).all()
    current_topic = None
    print("\nMATHEMATICS 2027 — SUBTOPIC MANIFEST")
    print("=" * 65)
    for topic_id, topic_title, subtopic_id, number, title in rows:
        if current_topic != topic_id:
            current_topic = topic_id
            print(f"\nTOPIC ID {topic_id}: {topic_title}")
        print(f"  Subtopic ID {subtopic_id} | {number}. {title}")
    print("\n" + "=" * 65)
    print("Total subtopics:", len(rows))
finally:
    db.close()
