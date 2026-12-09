import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
with engine.connect() as conn:
    print("\n===== MAPPING 17 =====")
    rows = conn.execute(text("""
        SELECT
            m.id AS mapping_id,
            m.document_id,
            m.processing_run_id,
            m.extracted_question_id,
            m.syllabus_version_id,
            m.topic_id AS mapped_topic_id,
            m.review_status,
            q.question_number,
            q.question_text,
            q.question_type,
            q.marks,
            t.topic_number,
            t.title AS topic_title,
            c.title AS chapter_title,
            c.syllabus_version_id AS chapter_version_id
        FROM question_topic_mappings m
        JOIN extracted_questions q
            ON q.id = m.extracted_question_id
        JOIN topics t
            ON t.id = m.topic_id
        JOIN chapters c
            ON c.id = t.chapter_id
        WHERE m.id = 17
    """)).mappings().all()
    for row in rows:
        for key, value in row.items():
            if key == "question_text" and value:
                value = value[:300]
            print(f"{key}: {value}")
    print("\n===== SELECTION 1 =====")
    rows = conn.execute(text("""
        SELECT
            s.*,
            t.topic_number,
            t.title AS topic_title,
            c.title AS chapter_title
        FROM paper_learning_selections s
        JOIN topics t ON t.id = s.topic_id
        JOIN chapters c ON c.id = t.chapter_id
        WHERE s.id = 1
    """)).mappings().all()
    for row in rows:
        for key, value in row.items():
            print(f"{key}: {value}")
    print("\n===== PRACTICE QUESTION 337 =====")
    rows = conn.execute(text("""
        SELECT
            p.id,
            p.topic_id,
            p.subtopic_id,
            p.question,
            p.question_type,
            p.marks,
            p.solution_status,
            p.review_status,
            p.source_document_id,
            p.source_extracted_question_id,
            p.source_mapping_id,
            t.topic_number,
            t.title AS topic_title,
            c.title AS chapter_title
        FROM practice_questions p
        JOIN topics t ON t.id = p.topic_id
        JOIN chapters c ON c.id = t.chapter_id
        WHERE p.id = 337
    """)).mappings().all()
    for row in rows:
        for key, value in row.items():
            if key == "question" and value:
                value = value[:300]
            print(f"{key}: {value}")
    print("\n===== TOPIC ID LOOKUP =====")
    rows = conn.execute(text("""
        SELECT
            t.id AS topic_id,
            t.topic_number,
            t.title AS topic_title,
            c.title AS chapter_title
        FROM topics t
        JOIN chapters c ON c.id = t.chapter_id
        WHERE c.syllabus_version_id = 1
          AND (
              t.title ILIKE '%Matrices%'
              OR t.title ILIKE '%Goods and Services Tax%'
          )
        ORDER BY t.id
    """)).mappings().all()
    for row in rows:
        print(dict(row))
print("\nREAD-ONLY RELATIONSHIP CHECK COMPLETE")
