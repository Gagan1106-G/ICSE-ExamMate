import argparse
import json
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
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
CONTENT_DIR = Path(__file__).resolve().parent / "mathematics_2027"
EXPECTED_EXAMPLES = 2
EXPECTED_QUESTIONS = 5
def load_batches():
    files = sorted(CONTENT_DIR.glob("batch_*.json"))
    if not files:
        raise RuntimeError("No batch_*.json content files found.")
    examples = []
    questions = []
    covered_subtopics = set()
    for file in files:
        data = json.loads(file.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError(f"{file.name}: root must be a JSON object.")
        batch_examples = data.get("examples", [])
        batch_questions = data.get("questions", [])
        if not isinstance(batch_examples, list):
            raise ValueError(f"{file.name}: examples must be a list.")
        if not isinstance(batch_questions, list):
            raise ValueError(f"{file.name}: questions must be a list.")
        for item in batch_examples:
            item["_source"] = file.name
            examples.append(item)
            covered_subtopics.add(item.get("subtopic_id"))
        for item in batch_questions:
            item["_source"] = file.name
            questions.append(item)
            covered_subtopics.add(item.get("subtopic_id"))
    return examples, questions, covered_subtopics
def validate_content(examples, questions, subtopics):
    errors = []
    example_counts = {}
    question_counts = {}
    for item in examples:
        sid = item.get("subtopic_id")
        example_counts[sid] = example_counts.get(sid, 0) + 1
        required = ["title", "question", "solution", "difficulty"]
        for field in required:
            if not item.get(field):
                errors.append(f"Example for subtopic {sid}: missing {field}.")
        if item.get("difficulty") not in {"easy", "medium", "hard"}:
            errors.append(f"Example for subtopic {sid}: invalid difficulty.")
    for item in questions:
        sid = item.get("subtopic_id")
        question_counts[sid] = question_counts.get(sid, 0) + 1
        required = [
            "question", "question_type", "options",
            "correct_answer", "explanation", "difficulty", "marks"
        ]
        for field in required:
            if field not in item or item[field] is None or item[field] == "":
                errors.append(f"Question for subtopic {sid}: missing {field}.")
        if item.get("difficulty") not in {"easy", "medium", "hard"}:
            errors.append(f"Question for subtopic {sid}: invalid difficulty.")
        if item.get("question_type") == "multiple_choice":
            options = item.get("options")
            if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
                errors.append(
                    f"Question for subtopic {sid}: MCQ must have A, B, C, D options."
                )
            elif item.get("correct_answer") not in options:
                errors.append(
                    f"Question for subtopic {sid}: correct_answer must be A, B, C, or D."
                )
    for sid in subtopics:
        if sid is None:
            errors.append("A content item has no subtopic_id.")
            continue
        if example_counts.get(sid, 0) != EXPECTED_EXAMPLES:
            errors.append(
                f"Subtopic {sid}: expected 2 examples, found {example_counts.get(sid, 0)}."
            )
        if question_counts.get(sid, 0) != EXPECTED_QUESTIONS:
            errors.append(
                f"Subtopic {sid}: expected 5 questions, found {question_counts.get(sid, 0)}."
            )
    return errors
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Insert validated content into the database."
    )
    args = parser.parse_args()
    examples, questions, covered = load_batches()
    db = SessionLocal()
    try:
        subtopic_rows = db.execute(
            select(Subtopic.id)
            .join(Topic, Subtopic.topic_id == Topic.id)
            .join(Chapter, Topic.chapter_id == Chapter.id)
            .join(SyllabusVersion, Chapter.syllabus_version_id == SyllabusVersion.id)
            .join(Subject, SyllabusVersion.subject_id == Subject.id)
            .where(
                Subject.name == "Mathematics",
                SyllabusVersion.id == 1
            )
        ).scalars().all()
        valid_ids = set(subtopic_rows)
        errors = validate_content(examples, questions, covered)
        for sid in covered:
            if sid not in valid_ids:
                errors.append(f"Subtopic ID {sid} does not belong to Mathematics 2027.")
        if errors:
            print("\nCONTENT VALIDATION FAILED")
            for error in errors:
                print(" -", error)
            raise SystemExit(1)
        print("\nCONTENT VALIDATION PASSED")
        print("Subtopics covered:", len(covered))
        print("Worked examples:", len(examples))
        print("Practice questions:", len(questions))
        existing_example_keys = {
            (row.subtopic_id, row.title)
            for row in db.scalars(
                select(LearningExample).where(
                    LearningExample.subtopic_id.in_(covered)
                )
            ).all()
        }
        existing_question_keys = {
            (row.subtopic_id, row.question)
            for row in db.scalars(
                select(PracticeQuestion).where(
                    PracticeQuestion.subtopic_id.in_(covered)
                )
            ).all()
        }
        new_examples = [
            item for item in examples
            if (item["subtopic_id"], item["title"]) not in existing_example_keys
        ]
        new_questions = [
            item for item in questions
            if (item["subtopic_id"], item["question"]) not in existing_question_keys
        ]
        print("New examples to insert:", len(new_examples))
        print("New questions to insert:", len(new_questions))
        if not args.apply:
            print("\nPREVIEW ONLY — database was not modified.")
            print("Run with --apply after reviewing the validated batches.")
            return
        for item in new_examples:
            db.add(LearningExample(
                topic_id=item["topic_id"],
                subtopic_id=item["subtopic_id"],
                title=item["title"],
                question=item["question"],
                solution=item["solution"],
                difficulty=item["difficulty"],
                display_order=item.get("display_order", 1)
            ))
        for item in new_questions:
            db.add(PracticeQuestion(
                topic_id=item["topic_id"],
                subtopic_id=item["subtopic_id"],
                question=item["question"],
                question_type=item["question_type"],
                options=item["options"],
                correct_answer=item["correct_answer"],
                explanation=item["explanation"],
                difficulty=item["difficulty"],
                marks=item["marks"]
            ))
        db.commit()
        print("\nMATHEMATICS 2027 CONTENT INSERTED")
        print("Examples inserted:", len(new_examples))
        print("Questions inserted:", len(new_questions))
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()

