import sys
import importlib
sys.path.insert(0, ".")
for module in [
    "app.models.student",
    "app.models.document",
    "app.models.exam_year",
    "app.models.subject",
    "app.models.syllabus_version",
    "app.models.chapter",
    "app.models.topic",
]:
    importlib.import_module(module)
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.exam_year import ExamYear
from app.models.subject import Subject
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
db = SessionLocal()
def show_row(obj):
    return {
        column.name: getattr(obj, column.name)
        for column in obj.__table__.columns
    }
try:
    print("\n===== DOCUMENT 7 =====")
    document = db.get(Document, 7)
    print(show_row(document) if document else "NOT FOUND")
    print("\n===== EXAM YEAR MODEL =====")
    print([c.name for c in ExamYear.__table__.columns])
    print("\n===== MATHEMATICS SYLLABUS VERSIONS =====")
    subject = db.query(Subject).filter(
        Subject.code == "MAT"
    ).first()
    if not subject:
        raise RuntimeError("MAT subject not found.")
    print("Subject:", show_row(subject))
    versions = db.query(SyllabusVersion).filter(
        SyllabusVersion.subject_id == subject.id
    ).order_by(SyllabusVersion.id).all()
    for version in versions:
        year = db.get(ExamYear, version.exam_year_id)
        print("\nVERSION:", show_row(version))
        print("EXAM YEAR:", show_row(year) if year else None)
        chapters = db.query(Chapter).filter(
            Chapter.syllabus_version_id == version.id
        ).order_by(Chapter.chapter_number).all()
        for chapter in chapters:
            print(
                f"\n  CHAPTER {chapter.chapter_number}: "
                f"{chapter.title} (ID {chapter.id})"
            )
            topics = db.query(Topic).filter(
                Topic.chapter_id == chapter.id
            ).order_by(Topic.topic_number).all()
            for topic in topics:
                print(
                    f"      {topic.topic_number}. {topic.title} "
                    f"[ID {topic.id}]"
                )
    print("\nSYLLABUS INSPECTION COMPLETE.")
finally:
    db.close()
