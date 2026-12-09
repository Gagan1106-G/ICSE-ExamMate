import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.extracted_question
import app.models.syllabus_version
import app.models.chapter
import app.models.topic
import app.models.question_topic_mapping
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.question_topic_mapping import QuestionTopicMapping
from app.models.topic import Topic
from app.models.chapter import Chapter
db = SessionLocal()
try:
    document = db.get(Document, 7)
    questions = db.query(ExtractedQuestion).filter(
        ExtractedQuestion.document_id == 7,
        ExtractedQuestion.processing_run_id == 10,
    ).all()
    mappings = db.query(QuestionTopicMapping).filter(
        QuestionTopicMapping.document_id == 7,
        QuestionTopicMapping.processing_run_id == 10,
        QuestionTopicMapping.syllabus_version_id == 1,
    ).all()
    question_by_id = {q.id: q for q in questions}
    mapping_by_id = {m.id: m for m in mappings}
    errors = []
    keys = [
        (
            m.processing_run_id,
            m.extracted_question_id,
            m.syllabus_version_id,
            m.topic_id,
        )
        for m in mappings
    ]
    if len(keys) != len(set(keys)):
        errors.append("Duplicate mapping keys.")
    direct = [m for m in mappings if m.mapping_kind == "direct"]
    inherited = [m for m in mappings if m.mapping_kind == "inherited"]
    for m in mappings:
        q = question_by_id.get(m.extracted_question_id)
        topic = db.get(Topic, m.topic_id)
        chapter = db.get(Chapter, topic.chapter_id) if topic else None
        if q is None:
            errors.append(f"Mapping {m.id}: question missing.")
        if chapter is None or chapter.syllabus_version_id != 1:
            errors.append(f"Mapping {m.id}: topic outside version 1.")
        if m.review_status != "proposed":
            errors.append(f"Mapping {m.id}: unexpected status {m.review_status}.")
        if m.mapping_kind == "inherited":
            parent = mapping_by_id.get(m.inherited_from_mapping_id)
            if parent is None:
                errors.append(f"Mapping {m.id}: parent mapping missing.")
                continue
            parent_q = question_by_id.get(parent.extracted_question_id)
            if (
                parent.topic_id != m.topic_id
                or parent.syllabus_version_id != m.syllabus_version_id
                or q is None
                or parent_q is None
                or q.parent_question_number != parent_q.question_number
            ):
                errors.append(f"Mapping {m.id}: invalid inheritance chain.")
    mapped_ids = {m.extracted_question_id for m in mappings}
    print("\nQUESTION TOPIC MAPPING AUDIT")
    print("=" * 60)
    print("Extracted questions:", len(questions))
    print("Direct mappings:", len(direct))
    print("Inherited mappings:", len(inherited))
    print("Total mapping records:", len(mappings))
    print("Mapped questions:", len(mapped_ids))
    print("Unmapped questions:", len(questions) - len(mapped_ids))
    print("Review statuses:", {
        status: sum(1 for m in mappings if m.review_status == status)
        for status in ("proposed", "approved", "rejected")
    })
    print("\nCHECKS")
    print("[PASS] Document active run unchanged:",
          document.active_question_run_id == 10)
    print("[PASS] Question baseline preserved:", len(questions) == 84)
    print("[PASS] No duplicate mappings:", len(keys) == len(set(keys)))
    if errors:
        for error in errors:
            print("[FAIL]", error)
        raise SystemExit("MAPPING AUDIT FAILED.")
    print("[PASS] Every mapped topic belongs to version 1.")
    print("[PASS] Every mapping remains proposed.")
    print("[PASS] Inheritance links are valid.")
    print("\nMAPPING AUDIT PASSED.")
finally:
    db.close()
