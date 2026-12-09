import argparse
import json
import sys
from pathlib import Path
from collections import Counter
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
CONTENT_DIR = Path(__file__).resolve().parent / "physics_2027"
EXPECTED_EXAMPLES = 2
EXPECTED_QUESTIONS = 5
def load_batches():
    files = sorted(CONTENT_DIR.glob("batch_*.json"))
    if not files:
        raise RuntimeError("No Physics batch_*.json files found.")
    examples, questions = [], []
    for file in files:
        data = json.loads(file.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError(f"{file.name}: root must be an object.")
        batch_examples = data.get("examples")
        batch_questions = data.get("questions")
        if not isinstance(batch_examples, list):
            raise ValueError(f"{file.name}: examples must be a list.")
        if not isinstance(batch_questions, list):
            raise ValueError(f"{file.name}: questions must be a list.")
        for item in batch_examples:
            item["_source"] = file.name
            examples.append(item)
        for item in batch_questions:
            item["_source"] = file.name
            questions.append(item)
    return files, examples, questions
def validate_content(examples, questions, valid_topics, valid_subtopics):
    errors = []
    ec, qc = Counter(), Counter()
    for item in examples:
        sid = item.get("subtopic_id")
        tid = item.get("topic_id")
        ec[sid] += 1
        if sid not in valid_subtopics:
            errors.append(f"Example has invalid Physics 2027 subtopic ID: {sid}")
        elif valid_subtopics[sid] != tid:
            errors.append(f"Example topic mismatch for subtopic {sid}: got {tid}")
        for field in ("title", "question", "solution", "difficulty"):
            if not item.get(field):
                errors.append(f"Example {sid}: missing {field}")
        if item.get("difficulty") not in {"easy", "medium", "hard"}:
            errors.append(f"Example {sid}: invalid difficulty")
    for item in questions:
        sid = item.get("subtopic_id")
        tid = item.get("topic_id")
        qc[sid] += 1
        if sid not in valid_subtopics:
            errors.append(f"Question has invalid Physics 2027 subtopic ID: {sid}")
        elif valid_subtopics[sid] != tid:
            errors.append(f"Question topic mismatch for subtopic {sid}: got {tid}")
        for field in (
            "question", "question_type", "options",
            "correct_answer", "explanation", "difficulty", "marks"
        ):
            if field not in item or item[field] is None or item[field] == "":
                errors.append(f"Question {sid}: missing {field}")
        if item.get("difficulty") not in {"easy", "medium", "hard"}:
            errors.append(f"Question {sid}: invalid difficulty")
        options = item.get("options")
        if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
            errors.append(f"Question {sid}: options must be A, B, C, D")
        elif item.get("correct_answer") not in options:
            errors.append(f"Question {sid}: invalid answer key")
        if item.get("question_type") != "multiple_choice":
            errors.append(f"Question {sid}: expected multiple_choice")
    for sid in valid_subtopics:
        if ec[sid] != EXPECTED_EXAMPLES:
            errors.append(f"Subtopic {sid}: expected 2 examples, found {ec[sid]}")
        if qc[sid] != EXPECTED_QUESTIONS:
            errors.append(f"Subtopic {sid}: expected 5 questions, found {qc[sid]}")
    return errors
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    files, examples, questions = load_batches()
    db = SessionLocal()
    try:
        rows = db.execute(
            select(Subtopic.id, Topic.id)
            .join(Topic, Subtopic.topic_id == Topic.id)
            .join(Chapter, Topic.chapter_id == Chapter.id)
            .join(SyllabusVersion, Chapter.syllabus_version_id == SyllabusVersion.id)
            .join(Subject, SyllabusVersion.subject_id == Subject.id)
            .where(Subject.id == 2, SyllabusVersion.id == 2)
        ).all()
        valid_subtopics = {sid: tid for sid, tid in rows}
        valid_topics = set(valid_subtopics.values())
        errors = validate_content(
            examples, questions, valid_topics, valid_subtopics
        )
        if len(valid_subtopics) != 72:
            errors.append(
                f"Expected 72 Physics 2027 subtopics in database; found {len(valid_subtopics)}"
            )
        if errors:
            print("\nPHYSICS 2027 CONTENT VALIDATION FAILED")
            for error in errors:
                print(" -", error)
            raise SystemExit(1)
        print("\nPHYSICS 2027 CONTENT VALIDATION PASSED")
        print("Batch files:", len(files))
        print("Subtopics covered:", len(valid_subtopics))
        print("Worked examples:", len(examples))
        print("Practice questions:", len(questions))
        existing_examples = {
            (r.subtopic_id, r.title)
            for r in db.scalars(
                select(LearningExample).where(
                    LearningExample.subtopic_id.in_(valid_subtopics.keys())
                )
            ).all()
        }
        existing_questions = {
            (r.subtopic_id, r.question)
            for r in db.scalars(
                select(PracticeQuestion).where(
                    PracticeQuestion.subtopic_id.in_(valid_subtopics.keys())
                )
            ).all()
        }
        new_examples = [
            x for x in examples
            if (x["subtopic_id"], x["title"]) not in existing_examples
        ]
        new_questions = [
            x for x in questions
            if (x["subtopic_id"], x["question"]) not in existing_questions
        ]
        print("New examples to insert:", len(new_examples))
        print("New questions to insert:", len(new_questions))
        if not args.apply:
            print("\nPREVIEW ONLY — database was not modified.")
            print("After reviewing, run with --apply.")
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
        print("\nPHYSICS 2027 CONTENT INSERTED")
        print("Examples inserted:", len(new_examples))
        print("Questions inserted:", len(new_questions))
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()
