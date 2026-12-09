"""Create the ICSE 2027 Kannada subject/version/tree without touching other subjects.

Run from backend/. Default mode is a dry run. Use --apply to commit the
idempotent KAN-only catalogue setup. Conflicting existing Kannada rows cause
an abort rather than being overwritten.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import func, select  # noqa: E402

from app.database.connection import SessionLocal  # noqa: E402
from app.models.chapter import Chapter  # noqa: E402
from app.models.exam_year import ExamYear  # noqa: E402
from app.models.subject import Subject  # noqa: E402
from app.models.syllabus_version import SyllabusVersion  # noqa: E402
from app.models.subtopic import Subtopic  # noqa: E402
from app.models.topic import Topic  # noqa: E402

SOURCE_TITLE = "CISCE ICSE Second Language Kannada — Examination Year 2027"
SOURCE_URL = "https://cisce.org/wp-content/uploads/2026/04/34.-Appendix-I-List-of-Prescribed-Books.pdf"

TREE = [
    {
        "number": 1,
        "title": "Language",
        "description": "Section A of the ICSE Kannada Second Language paper. The compulsory language section carries 40 marks.",
        "topics": [
            {"number": 1, "title": "Composition", "description": "Write a composition in Kannada. Tasks may include short explanations, directions, descriptions or narratives."},
            {"number": 2, "title": "Letter Writing", "description": "Write a letter in Kannada using the appropriate layout, address, introduction, body and conclusion."},
            {"number": 3, "title": "Comprehension", "description": "Read an unseen passage of about 250 words and answer questions in Kannada to demonstrate understanding."},
            {"number": 4, "title": "Grammar and Language Usage", "description": "Practise vocabulary, syntax, idioms, synthesis in sentence construction and forming correct sentences using given words or forms."},
        ],
    },
    {
        "number": 2,
        "title": "Prescribed Texts",
        "description": "Section B carries 40 marks. Candidates answer four questions from only two prescribed textbooks. Confirm which two books the school has selected; the tree lists the official Class X options.",
        "topics": [
            {
                "number": 1,
                "title": "Sahitya Sangama — Short Stories",
                "description": "The five Class X short stories listed for the Kannada anthology.",
                "subtopics": [
                    {"number": 1, "title": "Stainless Steel Patregalu", "description": "Class X short story by Vasudhendra."},
                    {"number": 2, "title": "Kalavida", "description": "Class X short story by T. A. Ra. Subha Rao."},
                    {"number": 3, "title": "Tollu Gatti", "description": "Class X short story by Kailasam."},
                    {"number": 4, "title": "Kathegaara Manjanna", "description": "Class X short story by Kuvempu."},
                    {"number": 5, "title": "Sevaashramada Linganna", "description": "Class X short story by Belagere Krishna Shastri."},
                ],
            },
            {
                "number": 2,
                "title": "Sahitya Sangama — Poems",
                "description": "The five Class X poems listed for the Kannada anthology.",
                "subtopics": [
                    {"number": 1, "title": "Aaru Hitavaru Ninage", "description": "Class X poem by Purandara Dasaru."},
                    {"number": 2, "title": "Vashistha Vishwamitra Vivada", "description": "Class X poem by Raghavaanka."},
                    {"number": 3, "title": "Keladi Arasara Kathe", "description": "Class X poem by Lavani."},
                    {"number": 4, "title": "Mankuthimmana Kagga", "description": "Class X poem by D. V. Gundappa."},
                    {"number": 5, "title": "Mithile", "description": "Class X poem by S. R. Yekkundi."},
                ],
            },
            {
                "number": 3,
                "title": "Natya Mayuri — Novel",
                "description": "The prescribed Class X portion covers Chapters 6 to 10.",
                "subtopics": [
                    {"number": n, "title": f"Natya Mayuri — Chapter {n}", "description": "Prescribed Class X novel portion."}
                    for n in range(6, 11)
                ],
            },
            {
                "number": 4,
                "title": "Hoovi — Drama",
                "description": "The prescribed Class X portion covers Scenes 8 to 14.",
                "subtopics": [
                    {"number": n, "title": f"Hoovi — Scene {n}", "description": "Prescribed Class X drama portion."}
                    for n in range(8, 15)
                ],
            },
        ],
    },
]


def _get_or_create(db, model, filters: dict, values: dict, label: str, apply: bool):
    row = db.scalar(select(model).filter_by(**filters))
    if row is not None:
        for field, expected in values.items():
            actual = getattr(row, field)
            if field in {"title", "name", "code"} and actual != expected:
                raise ValueError(
                    f"Existing {label} conflicts at {filters}: {field} is {actual!r}, expected {expected!r}. "
                    "No changes were committed. Review that Kannada row manually."
                )
        print(f"EXISTS  {label}")
        return row, False
    row = model(**filters, **values)
    db.add(row)
    db.flush()
    print(f"CREATE  {label}")
    return row, True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Commit the Kannada-only catalogue changes. Without this option the script is a dry run.")
    args = parser.parse_args()

    db = SessionLocal()
    created = {"subject": 0, "syllabus_version": 0, "chapters": 0, "topics": 0, "subtopics": 0}
    try:
        exam_year = db.scalar(select(ExamYear).where(ExamYear.year == 2027))
        if exam_year is None:
            exam_year = ExamYear(year=2027, name="ICSE Examination 2027", is_active=True)
            db.add(exam_year)
            db.flush()
            print("CREATE  Exam year 2027")
        else:
            print("EXISTS  Exam year 2027")

        subject = db.scalar(select(Subject).where(Subject.code == "KAN"))
        conflicting_name = db.scalar(select(Subject).where(func.lower(Subject.name) == "kannada"))
        if subject is not None and subject.name.casefold() != "kannada":
            raise ValueError(f"Subject code KAN is already used by {subject.name!r}; no changes committed.")
        if conflicting_name is not None and conflicting_name.code != "KAN":
            raise ValueError(f"Kannada name is already assigned to subject code {conflicting_name.code!r}; no changes committed.")
        if subject is None:
            max_order = db.scalar(select(func.max(Subject.display_order))) or 0
            subject = Subject(code="KAN", name="Kannada", description="ICSE Class X Second Language. The 2027 syllabus lists a language section and prescribed-text options.", display_order=int(max_order) + 1, is_active=True)
            db.add(subject)
            db.flush()
            created["subject"] += 1
            print("CREATE  Subject KAN / Kannada")
        else:
            if not subject.is_active:
                print("UPDATE  Activate existing KAN / Kannada subject")
                if args.apply:
                    subject.is_active = True
            print("EXISTS  Subject KAN / Kannada")

        syllabus = db.scalar(select(SyllabusVersion).where(
            SyllabusVersion.subject_id == subject.id,
            SyllabusVersion.exam_year_id == exam_year.id,
            SyllabusVersion.version_number == 1,
        ))
        if syllabus is None:
            syllabus = SyllabusVersion(
                subject_id=subject.id,
                exam_year_id=exam_year.id,
                version_number=1,
                version_label="2027",
                status="published",
                source_title=SOURCE_TITLE,
                source_url=SOURCE_URL,
            )
            db.add(syllabus)
            db.flush()
            created["syllabus_version"] += 1
            print("CREATE  KAN syllabus version 2027 (published)")
        else:
            print("EXISTS  KAN syllabus version 2027")
            if syllabus.status != "published":
                print(f"UPDATE  Publish existing KAN version (was {syllabus.status!r})")
                if args.apply:
                    syllabus.status = "published"
            if args.apply:
                syllabus.source_title = SOURCE_TITLE
                syllabus.source_url = SOURCE_URL

        # Validate all existing KAN tree labels before creating any missing nodes.
        for chapter_data in TREE:
            chapter = db.scalar(select(Chapter).where(
                Chapter.syllabus_version_id == syllabus.id,
                Chapter.chapter_number == chapter_data["number"],
            ))
            if chapter and chapter.title != chapter_data["title"]:
                raise ValueError(f"KAN chapter {chapter_data['number']} conflicts: {chapter.title!r}.")
            for topic_data in chapter_data.get("topics", []):
                if chapter:
                    topic = db.scalar(select(Topic).where(
                        Topic.chapter_id == chapter.id,
                        Topic.topic_number == topic_data["number"],
                    ))
                    if topic and topic.title != topic_data["title"]:
                        raise ValueError(f"KAN topic {chapter_data['number']}.{topic_data['number']} conflicts: {topic.title!r}.")
                    if topic:
                        for subtopic_data in topic_data.get("subtopics", []):
                            subtopic = db.scalar(select(Subtopic).where(
                                Subtopic.topic_id == topic.id,
                                Subtopic.subtopic_number == subtopic_data["number"],
                            ))
                            if subtopic and subtopic.title != subtopic_data["title"]:
                                raise ValueError(f"KAN subtopic {chapter_data['number']}.{topic_data['number']}.{subtopic_data['number']} conflicts: {subtopic.title!r}.")

        # Create missing rows only. Existing matching Kannada titles/descriptions are preserved.
        for chapter_data in TREE:
            chapter = db.scalar(select(Chapter).where(
                Chapter.syllabus_version_id == syllabus.id,
                Chapter.chapter_number == chapter_data["number"],
            ))
            if chapter is None:
                chapter = Chapter(
                    syllabus_version_id=syllabus.id,
                    chapter_number=chapter_data["number"],
                    title=chapter_data["title"],
                    description=chapter_data.get("description"),
                )
                db.add(chapter)
                db.flush()
                created["chapters"] += 1
            for topic_data in chapter_data.get("topics", []):
                topic = db.scalar(select(Topic).where(
                    Topic.chapter_id == chapter.id,
                    Topic.topic_number == topic_data["number"],
                ))
                if topic is None:
                    topic = Topic(
                        chapter_id=chapter.id,
                        topic_number=topic_data["number"],
                        title=topic_data["title"],
                        description=topic_data.get("description"),
                    )
                    db.add(topic)
                    db.flush()
                    created["topics"] += 1
                for subtopic_data in topic_data.get("subtopics", []):
                    subtopic = db.scalar(select(Subtopic).where(
                        Subtopic.topic_id == topic.id,
                        Subtopic.subtopic_number == subtopic_data["number"],
                    ))
                    if subtopic is None:
                        db.add(Subtopic(
                            topic_id=topic.id,
                            subtopic_number=subtopic_data["number"],
                            title=subtopic_data["title"],
                            description=subtopic_data.get("description"),
                        ))
                        created["subtopics"] += 1

        if args.apply:
            db.commit()
            print("\nKANNADA SYLLABUS SETUP COMMITTED")
        else:
            db.rollback()
            print("\nDRY RUN ONLY — no database changes were committed.")
            print("Run again with --apply after reviewing this plan.")
        print("Created:", created)
        print("Scope: KAN subject, 2027 version, two chapters, only their topics/subtopics.")
        print("No existing student uploads, extracted questions, mappings, or other subjects are changed.")
        return 0
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
