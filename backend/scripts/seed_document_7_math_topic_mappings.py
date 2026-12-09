import sys
from pathlib import Path
from collections import defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.extracted_question
import app.models.subject
import app.models.exam_year
import app.models.syllabus_version
import app.models.chapter
import app.models.topic
import app.models.question_topic_mapping
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_processing_run import DocumentProcessingRun
from app.models.extracted_question import ExtractedQuestion
from app.models.subject import Subject
from app.models.exam_year import ExamYear
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.question_topic_mapping import QuestionTopicMapping
DOCUMENT_ID = 7
RUN_ID = 10
SYLLABUS_VERSION_ID = 1
DIRECT = {
    "1(i)": (6, "Ratio and proportion."),
    "1(ii)": (1, "GST rate calculation."),
    "1(iii)": (16, "Mode of a data set."),
    "1(iv)": (2, "Recurring deposit and bank interest."),
    "1(v)": (235, "Equation of a line and y-intercept."),
    "1(vi)": (3, "Shares, dividend and investment return."),
    "1(vii)": (13, "Surface area of sphere and hemisphere."),
    "1(viii)": (12, "Cyclic quadrilateral and circle angles."),
    "1(ix)": (5, "Nature of roots of a quadratic equation."),
    "1(x)": (18, "Probability and outcomes of a die."),
    "1(xi)": (10, "Similar triangles and corresponding altitudes."),
    "1(xii)": (7, "Polynomial remainder and divisibility."),
    "1(xiii)": (235, "Coordinates and equidistant point."),
    "1(xiv)": (8, "Matrix product and matrix order."),
    "1(xv)": (9, "Geometric progression and its ninth term."),
    "2(i)": (9, "Arithmetic progression."),
    "2(ii)": (8, "Matrix multiplication."),
    "2(iii)": (12, "Circle and tangent properties."),
    "3(i)": (7, "Polynomial remainder theorem."),
    "3(ii)": (13, "Composite solid: hemisphere, cylinder and cone."),
    "3(iii)": (236, "Ruler-and-compass construction."),
    "4(i)": (14, "Trigonometric identity proof."),
    "4(ii)": (1, "Marked price, discount and GST."),
    "4(iii)": (10, "Similarity and proportional sides."),
    "5(i)": (17, "Histogram interpretation."),
    "5(ii)": (235, "Coordinate geometry and line intersection."),
    "5(iii)": (5, "Quadratic equation."),
    "6(i)": (3, "Shares and premium."),
    "6(ii)": (16, "Mean of a frequency distribution."),
    "6(iii)": (5, "Reciprocal-number problem leading to a quadratic."),
    "7(i)": (15, "Heights and distances."),
    "7(ii)": (17, "Ogive and grouped frequency distribution."),
    "8(i)": (2, "Recurring deposit and interest."),
    "8(ii)": (9, "Geometric progression."),
    "8(iii)": (235, "Coordinate graphing and reflection."),
    "9(i)": (4, "Linear inequation."),
    "9(iii)": (13, "Composite solid: cone, cylinder and sphere."),
    "10(ii)": (18, "Probability from a family survey."),
    "10(iii)": (12, "Circle, tangent and angle properties."),
}
def main():
    db = SessionLocal()
    try:
        document = db.get(Document, DOCUMENT_ID)
        if document is None or document.active_question_run_id != RUN_ID:
            raise RuntimeError("Document 7 active question run is not run 10.")
        run = db.get(DocumentProcessingRun, RUN_ID)
        if run is None or run.status != "succeeded":
            raise RuntimeError("Question extraction run 10 is not successful.")
        version = db.get(SyllabusVersion, SYLLABUS_VERSION_ID)
        if version is None:
            raise RuntimeError("Syllabus version 1 was not found.")
        subject = db.get(Subject, version.subject_id)
        year = db.get(ExamYear, version.exam_year_id)
        if (
            subject is None or subject.code != "MAT"
            or year is None or year.year != 2027
        ):
            raise RuntimeError("Version 1 is not Mathematics 2027.")
        questions = db.query(ExtractedQuestion).filter(
            ExtractedQuestion.document_id == DOCUMENT_ID,
            ExtractedQuestion.processing_run_id == RUN_ID,
        ).order_by(ExtractedQuestion.id).all()
        if len(questions) != 84:
            raise RuntimeError(f"Expected 84 questions, found {len(questions)}.")
        by_number = {}
        by_id = {q.id: q for q in questions}
        for q in questions:
            if q.question_number in by_number:
                raise RuntimeError(
                    f"Duplicate question number: {q.question_number}"
                )
            by_number[q.question_number] = q
        missing = set(DIRECT) - set(by_number)
        if missing:
            raise RuntimeError(f"Missing questions: {sorted(missing)}")
        # Validate the topic IDs against the exact syllabus version.
        topic_map = {}
        for topic_id in {value[0] for value in DIRECT.values()}:
            topic = db.get(Topic, topic_id)
            chapter = db.get(Chapter, topic.chapter_id) if topic else None
            if chapter is None or chapter.syllabus_version_id != version.id:
                raise RuntimeError(
                    f"Topic {topic_id} does not belong to syllabus version 1."
                )
            topic_map[topic_id] = topic
        existing = db.query(QuestionTopicMapping).filter(
            QuestionTopicMapping.document_id == DOCUMENT_ID,
            QuestionTopicMapping.processing_run_id == RUN_ID,
            QuestionTopicMapping.syllabus_version_id == SYLLABUS_VERSION_ID,
        ).all()
        existing_keys = {
            (m.extracted_question_id, m.topic_id) for m in existing
        }
        by_question_number = defaultdict(list)
        for m in existing:
            q = by_id.get(m.extracted_question_id)
            if q:
                by_question_number[q.question_number].append(m)
        direct_created = 0
        inherited_created = 0
        # Create direct proposals.
        for number, (topic_id, evidence) in DIRECT.items():
            q = by_number[number]
            key = (q.id, topic_id)
            if key in existing_keys:
                continue
            m = QuestionTopicMapping(
                document_id=DOCUMENT_ID,
                processing_run_id=RUN_ID,
                extracted_question_id=q.id,
                syllabus_version_id=SYLLABUS_VERSION_ID,
                topic_id=topic_id,
                mapping_kind="direct",
                classification_method="curated_proposal",
                confidence=None,
                evidence_text=evidence,
                review_status="proposed",
            )
            db.add(m)
            db.flush()
            by_question_number[number].append(m)
            existing_keys.add(key)
            direct_created += 1
        # Inherit parent topics for subparts, preserving provenance.
        for q in sorted(
            questions,
            key=lambda item: (
                len(item.question_number),
                item.page_number,
                item.id,
            ),
        ):
            if q.question_number in DIRECT:
                continue
            if by_question_number.get(q.question_number):
                continue
            if not q.parent_question_number:
                continue
            parent_mappings = by_question_number.get(
                q.parent_question_number, []
            )
            for parent in parent_mappings:
                if parent.review_status == "rejected":
                    continue
                key = (q.id, parent.topic_id)
                if key in existing_keys:
                    continue
                inherited = QuestionTopicMapping(
                    document_id=DOCUMENT_ID,
                    processing_run_id=RUN_ID,
                    extracted_question_id=q.id,
                    syllabus_version_id=SYLLABUS_VERSION_ID,
                    topic_id=parent.topic_id,
                    mapping_kind="inherited",
                    classification_method="parent_inheritance",
                    confidence=None,
                    evidence_text=(
                        f"Inherited from question {q.parent_question_number}; "
                        "review whether this subpart tests the same topic."
                    ),
                    inherited_from_mapping_id=parent.id,
                    review_status="proposed",
                )
                db.add(inherited)
                db.flush()
                by_question_number[q.question_number].append(inherited)
                existing_keys.add(key)
                inherited_created += 1
        db.commit()
        final_rows = db.query(QuestionTopicMapping).filter(
            QuestionTopicMapping.document_id == DOCUMENT_ID,
            QuestionTopicMapping.processing_run_id == RUN_ID,
            QuestionTopicMapping.syllabus_version_id == SYLLABUS_VERSION_ID,
        ).all()
        mapped_ids = {m.extracted_question_id for m in final_rows}
        print("\nMATHEMATICS 2027 TOPIC SEED")
        print("=" * 60)
        print("Direct candidates:", len(DIRECT))
        print("New direct mappings:", direct_created)
        print("New inherited mappings:", inherited_created)
        print("Total mapping records:", len(final_rows))
        print("Mapped questions:", len(mapped_ids))
        print("Unmapped questions:", 84 - len(mapped_ids))
        print("\nUNCLASSIFIED QUESTIONS")
        for q in questions:
            if q.id not in mapped_ids:
                print(
                    f"{q.question_number} | {q.question_type} | "
                    f"page {q.page_number}"
                )
        print("\nAll new mappings are proposed, not approved.")
        print("Active question run remains:", document.active_question_run_id)
        print("SEED COMPLETED.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()
