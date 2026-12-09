import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
query = text("""
    SELECT
        m.id AS mapping_id,
        q.question_number,
        q.parent_question_number,
        q.subpart,
        q.question_type,
        q.marks,
        t.topic_number,
        t.title AS topic_title,
        c.title AS chapter_title,
        m.mapping_kind,
        m.review_status,
        LEFT(q.question_text, 140) AS question_preview
    FROM question_topic_mappings m
    JOIN extracted_questions q
        ON q.id = m.extracted_question_id
    JOIN topics t
        ON t.id = m.topic_id
    JOIN chapters c
        ON c.id = t.chapter_id
    JOIN documents d
        ON d.id = m.document_id
    WHERE
        m.document_id = 7
        AND m.processing_run_id = d.active_question_run_id
        AND m.syllabus_version_id = 1
        AND c.syllabus_version_id = 1
    ORDER BY
        q.page_number,
        q.id,
        m.id
""")
with engine.connect() as conn:
    rows = conn.execute(query).mappings().all()
    print("\nDOCUMENT 7 — ACTIVE MAPPING CANDIDATES")
    print("=" * 100)
    print(f"Total mapping records: {len(rows)}")
    counts = {}
    for row in rows:
        counts[row["review_status"]] = (
            counts.get(row["review_status"], 0) + 1
        )
    print("Review status counts:", counts)
    for row in rows:
        print(
            f'\nMapping ID: {row["mapping_id"]}'
            f' | Q: {row["question_number"]}'
            f' | Type: {row["question_type"]}'
            f' | Marks: {row["marks"]}'
        )
        print(
            f'  Topic: {row["topic_number"]}. '
            f'{row["topic_title"]} ({row["chapter_title"]})'
        )
        print(
            f'  Kind: {row["mapping_kind"]}'
            f' | Status: {row["review_status"]}'
        )
        print(f'  Question: {row["question_preview"]}')
print("\nREAD-ONLY INSPECTION COMPLETE")
