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
DOC_ID = 7
RUN_ID = 10
VERSION_ID = 1
# Additional direct proposals discovered from the extracted text.
DIRECT = {
    "9(ii)": (
        235,
        "Its subparts require reading point coordinates and "
        "finding the equation of a line parallel to another line.",
    ),
    "10(i)": (
        6,
        "The parent relation and part (b) concern properties of proportion. "
        "The parent OCR text is degraded; retain as a proposal.",
    ),
    "3(iii)(c)": (
        11,
        "Explicitly asks for the locus of points equidistant from AB and BC. "
        "This is an additional topic alongside inherited Constructions.",
    ),
}
# Only the listed children inherit from the newly classified parents.
CHILDREN = {
    "9(ii)": ["9(ii)(a)", "9(ii)(b)"],
    "10(i)": ["10(i)(a)", "10(i)(b)"],
}
def main():
    db = SessionLocal()
    try:
        document = db.get(Document, DOC_ID)
        if document is None or document.active_question_run_id != RUN_ID:
            raise RuntimeError(
                "Document 7 no longer has active question run 10."
            )
        questions = db.query(ExtractedQuestion).filter(
            ExtractedQuestion.document_id == DOC_ID,
            ExtractedQuestion.processing_run_id == RUN_ID,
        ).all()
        if len(questions) != 84:
            raise RuntimeError(
                f"Expected 84 questions, found {len(questions)}."
            )
        by_number = {q.question_number: q for q in questions}
        required_numbers = set(DIRECT)
        for children in CHILDREN.values():
            required_numbers.update(children)
        missing = required_numbers - set(by_number)
        if missing:
            raise RuntimeError(
                f"Missing expected question records: {sorted(missing)}"
            )
        # Validate all topics belong to the requested syllabus version.
        topic_ids = {value[0] for value in DIRECT.values()}
        for topic_id in topic_ids:
            topic = db.get(Topic, topic_id)
            chapter = db.get(Chapter, topic.chapter_id) if topic else None
            if chapter is None or chapter.syllabus_version_id != VERSION_ID:
                raise RuntimeError(
                    f"Topic {topic_id} is outside syllabus version 1."
                )
        existing = db.query(QuestionTopicMapping).filter(
            QuestionTopicMapping.document_id == DOC_ID,
            QuestionTopicMapping.processing_run_id == RUN_ID,
            QuestionTopicMapping.syllabus_version_id == VERSION_ID,
        ).all()
        def find_mapping(question_id, topic_id):
            return next(
                (
                    m for m in existing
                    if m.extracted_question_id == question_id
                    and m.topic_id == topic_id
                ),
                None,
            )
        created_direct = 0
        created_inherited = 0
        parent_mappings = {}
        # Create or reuse the parent/direct proposals.
        for number, (topic_id, evidence) in DIRECT.items():
            q = by_number[number]
            mapping = find_mapping(q.id, topic_id)
            if mapping is None:
                mapping = QuestionTopicMapping(
                    document_id=DOC_ID,
                    processing_run_id=RUN_ID,
                    extracted_question_id=q.id,
                    syllabus_version_id=VERSION_ID,
                    topic_id=topic_id,
                    mapping_kind="direct",
                    classification_method="curated_proposal",
                    confidence=None,
                    evidence_text=evidence,
                    review_status="proposed",
                )
                db.add(mapping)
                db.flush()
                existing.append(mapping)
                created_direct += 1
            parent_mappings[number] = mapping
        # Create or reuse inherited child proposals.
        for parent_number, child_numbers in CHILDREN.items():
            parent_mapping = parent_mappings[parent_number]
            for child_number in child_numbers:
                child = by_number[child_number]
                if child.parent_question_number != parent_number:
                    raise RuntimeError(
                        f"{child_number} does not reference "
                        f"{parent_number} as its parent."
                    )
                if find_mapping(child.id, parent_mapping.topic_id):
                    continue
                inherited = QuestionTopicMapping(
                    document_id=DOC_ID,
                    processing_run_id=RUN_ID,
                    extracted_question_id=child.id,
                    syllabus_version_id=VERSION_ID,
                    topic_id=parent_mapping.topic_id,
                    mapping_kind="inherited",
                    classification_method="parent_inheritance",
                    confidence=None,
                    evidence_text=(
                        f"Inherited from {parent_number}. "
                        "Review against the individual subpart."
                    ),
                    inherited_from_mapping_id=parent_mapping.id,
                    review_status="proposed",
                )
                db.add(inherited)
                db.flush()
                existing.append(inherited)
                created_inherited += 1
        db.commit()
        final_rows = db.query(QuestionTopicMapping).filter(
            QuestionTopicMapping.document_id == DOC_ID,
            QuestionTopicMapping.processing_run_id == RUN_ID,
            QuestionTopicMapping.syllabus_version_id == VERSION_ID,
        ).all()
        mapped_questions = {
            m.extracted_question_id for m in final_rows
        }
        print("\nADDITIONAL MATHEMATICS TOPIC PROPOSALS")
        print("=" * 60)
        print("New direct mappings:", created_direct)
        print("New inherited mappings:", created_inherited)
        print("Total mapping records:", len(final_rows))
        print("Mapped questions:", len(mapped_questions))
        print("Unmapped questions:", 84 - len(mapped_questions))
        print("\nAll existing review decisions preserved.")
        print("All new mappings have status proposed.")
        print("Active question run:", document.active_question_run_id)
        print("\nUPDATE COMPLETED.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()
