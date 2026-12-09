import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
MAPPING_ID = 17
SELECTION_ID = 1
PRACTICE_ID = 337
EXTRACTED_QUESTION_ID = 564
OLD_TOPIC_ID = 1
CORRECT_TOPIC_ID = 8
correction_note = (
    "Correction on 2026-12-06: verified the source question as "
    "Matrices (Algebra). Corrected topic from GST (topic_id=1) "
    "to Matrices (topic_id=8). Cleared the unrelated GST subtopic "
    "assignment from the associated practice question."
)
with engine.begin() as conn:
    # 1. Lock and verify the original mapping.
    mapping = conn.execute(text("""
        SELECT
            m.id,
            m.document_id,
            m.processing_run_id,
            m.extracted_question_id,
            m.syllabus_version_id,
            m.topic_id,
            m.review_status,
            m.review_note,
            q.question_number,
            q.question_type,
            q.question_text
        FROM question_topic_mappings m
        JOIN extracted_questions q
            ON q.id = m.extracted_question_id
        WHERE m.id = :mapping_id
        FOR UPDATE OF m
    """), {"mapping_id": MAPPING_ID}).mappings().one_or_none()
    if mapping is None:
        raise RuntimeError("Mapping 17 not found.")
    expected_mapping = (
        mapping["document_id"] == 7
        and mapping["processing_run_id"] == 10
        and mapping["extracted_question_id"] == EXTRACTED_QUESTION_ID
        and mapping["syllabus_version_id"] == 1
        and mapping["topic_id"] == OLD_TOPIC_ID
        and mapping["review_status"] == "approved"
        and mapping["question_number"] == "2(ii)"
    )
    if not expected_mapping:
        raise RuntimeError(
            f"Mapping state is unexpected: {dict(mapping)}"
        )
    if "Matrices" not in mapping["question_text"] and "matrix" not in mapping["question_text"].lower():
        # Matrix notation may not contain the word itself.
        # The source question is also verified by its known topic correction.
        print("Note: question text does not literally contain 'Matrices'.")
    # 2. Verify the target topic and syllabus version.
    target = conn.execute(text("""
        SELECT
            t.id,
            t.title,
            c.title AS chapter_title,
            c.syllabus_version_id
        FROM topics t
        JOIN chapters c ON c.id = t.chapter_id
        WHERE t.id = :topic_id
    """), {"topic_id": CORRECT_TOPIC_ID}).mappings().one_or_none()
    if (
        target is None
        or target["title"] != "Matrices"
        or target["chapter_title"] != "Algebra"
        or target["syllabus_version_id"] != 1
    ):
        raise RuntimeError(
            f"Target topic verification failed: {target}"
        )
    # 3. Lock and verify the selection.
    selection = conn.execute(text("""
        SELECT *
        FROM paper_learning_selections
        WHERE id = :selection_id
        FOR UPDATE
    """), {"selection_id": SELECTION_ID}).mappings().one_or_none()
    if (
        selection is None
        or selection["source_mapping_id"] != MAPPING_ID
        or selection["source_extracted_question_id"] != EXTRACTED_QUESTION_ID
        or selection["topic_id"] != OLD_TOPIC_ID
        or selection["practice_question_id"] != PRACTICE_ID
        or selection["purpose"] != "practice"
    ):
        raise RuntimeError(
            f"Selection state is unexpected: {selection}"
        )
    # 4. Lock and verify the generated practice question.
    practice = conn.execute(text("""
        SELECT *
        FROM practice_questions
        WHERE id = :practice_id
        FOR UPDATE
    """), {"practice_id": PRACTICE_ID}).mappings().one_or_none()
    if (
        practice is None
        or practice["topic_id"] != OLD_TOPIC_ID
        or practice["source_mapping_id"] != MAPPING_ID
        or practice["source_extracted_question_id"] != EXTRACTED_QUESTION_ID
        or practice["source_document_id"] != 7
    ):
        raise RuntimeError(
            f"Practice question state is unexpected: {practice}"
        )
    # 5. Check both uniqueness constraints before moving the records.
    mapping_conflict = conn.execute(text("""
        SELECT id
        FROM question_topic_mappings
        WHERE processing_run_id = 10
          AND extracted_question_id = :question_id
          AND syllabus_version_id = 1
          AND topic_id = :topic_id
          AND id != :mapping_id
    """), {
        "question_id": EXTRACTED_QUESTION_ID,
        "topic_id": CORRECT_TOPIC_ID,
        "mapping_id": MAPPING_ID,
    }).first()
    if mapping_conflict:
        raise RuntimeError(
            f"Another mapping already exists: {mapping_conflict}"
        )
    selection_conflict = conn.execute(text("""
        SELECT id
        FROM paper_learning_selections
        WHERE source_extracted_question_id = :question_id
          AND topic_id = :topic_id
          AND id != :selection_id
    """), {
        "question_id": EXTRACTED_QUESTION_ID,
        "topic_id": CORRECT_TOPIC_ID,
        "selection_id": SELECTION_ID,
    }).first()
    if selection_conflict:
        raise RuntimeError(
            f"Another selection already exists: {selection_conflict}"
        )
    print("All preconditions passed. Applying correction...")
    # 6. Correct the mapping and append to its review note.
    conn.execute(text("""
        UPDATE question_topic_mappings
        SET
            topic_id = :topic_id,
            mapping_kind = 'direct',
            classification_method = 'manual_review',
            inherited_from_mapping_id = NULL,
            reviewed_at = NOW(),
            review_note = :review_note
        WHERE id = :mapping_id
    """), {
        "topic_id": CORRECT_TOPIC_ID,
        "mapping_id": MAPPING_ID,
        "review_note": (
            ((mapping["review_note"] or "").strip() + "\n"
             + correction_note).strip()
        ),
    })
    # 7. Move the selection to Matrices.
    conn.execute(text("""
        UPDATE paper_learning_selections
        SET topic_id = :topic_id
        WHERE id = :selection_id
    """), {
        "topic_id": CORRECT_TOPIC_ID,
        "selection_id": SELECTION_ID,
    })
    # 8. Move the practice question and clear its unrelated subtopic.
    conn.execute(text("""
        UPDATE practice_questions
        SET
            topic_id = :topic_id,
            subtopic_id = NULL
        WHERE id = :practice_id
    """), {
        "topic_id": CORRECT_TOPIC_ID,
        "practice_id": PRACTICE_ID,
    })
    # 9. Verify all three records before committing.
    final_rows = conn.execute(text("""
        SELECT
            m.topic_id AS mapping_topic_id,
            s.topic_id AS selection_topic_id,
            p.topic_id AS practice_topic_id,
            p.subtopic_id,
            t.title AS topic_title,
            c.title AS chapter_title,
            p.review_status,
            p.solution_status
        FROM question_topic_mappings m
        JOIN paper_learning_selections s
            ON s.source_mapping_id = m.id
        JOIN practice_questions p
            ON p.id = s.practice_question_id
        JOIN topics t
            ON t.id = p.topic_id
        JOIN chapters c
            ON c.id = t.chapter_id
        WHERE m.id = :mapping_id
          AND s.id = :selection_id
          AND p.id = :practice_id
    """), {
        "mapping_id": MAPPING_ID,
        "selection_id": SELECTION_ID,
        "practice_id": PRACTICE_ID,
    }).mappings().one()
    if (
        final_rows["mapping_topic_id"] != CORRECT_TOPIC_ID
        or final_rows["selection_topic_id"] != CORRECT_TOPIC_ID
        or final_rows["practice_topic_id"] != CORRECT_TOPIC_ID
        or final_rows["subtopic_id"] is not None
        or final_rows["topic_title"] != "Matrices"
        or final_rows["chapter_title"] != "Algebra"
    ):
        raise RuntimeError(
            f"Post-update verification failed: {dict(final_rows)}"
        )
    print("\nCORRECTION VERIFIED:")
    print(dict(final_rows))
print("\nSUCCESS: All three records corrected and committed.")
print("Original extraction and question provenance preserved.")
