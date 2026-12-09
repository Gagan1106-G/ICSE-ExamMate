
import json
from pathlib import Path

from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models.subject import Subject
from app.models.exam_year import ExamYear
from app.models.syllabus_version import SyllabusVersion
from app.models.chapter import Chapter
from app.models.topic import Topic
from app.models.subtopic import Subtopic


DATA_FILE = (
    Path(__file__).parent
    / "syllabus_data"
    / "icse_syllabus.json"
)


def load_syllabus_data():
    """Load the central ICSE syllabus JSON file."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Syllabus file not found: {DATA_FILE}"
        )

    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if data.get("board") != "ICSE":
        raise ValueError("Invalid board. Expected ICSE.")

    if not isinstance(data.get("syllabus"), list):
        raise ValueError("'syllabus' must be a list.")

    return data


def validate_syllabus(data):
    """Validate the complete syllabus before importing anything."""

    seen_years = set()

    for year_data in data["syllabus"]:

        year = year_data.get("year")

        if type(year) is not int or year in seen_years:
            raise ValueError(
                f"Invalid or duplicate examination year: {year}"
            )

        seen_years.add(year)

        subjects = year_data.get("subjects", [])

        if not isinstance(subjects, list):
            raise ValueError(
                f"Subjects must be a list for year {year}."
            )

        seen_subjects = set()

        for subject_data in subjects:

            code = subject_data.get("code")

            if not code or code in seen_subjects:
                raise ValueError(
                    f"Missing or duplicate subject code "
                    f"in year {year}: {code}"
                )

            seen_subjects.add(code)

            chapters = subject_data.get("chapters", [])

            if not isinstance(chapters, list):
                raise ValueError(
                    f"Chapters must be a list for {code}, {year}."
                )

            chapter_numbers = set()

            for chapter_data in chapters:

                number = chapter_data.get("number")
                title = chapter_data.get("title")

                if type(number) is not int or number < 1:
                    raise ValueError(
                        f"Invalid chapter number in {code}, {year}."
                    )

                if number in chapter_numbers:
                    raise ValueError(
                        f"Duplicate chapter number {number} "
                        f"in {code}, {year}."
                    )

                chapter_numbers.add(number)

                if not isinstance(title, str) or not title.strip():
                    raise ValueError(
                        f"Every chapter needs a valid title: "
                        f"{code}, chapter {number}."
                    )

                topics = chapter_data.get("topics", [])

                if not isinstance(topics, list):
                    raise ValueError(
                        f"Topics must be a list in "
                        f"{code}, chapter {number}."
                    )

                topic_numbers = set()

                for topic_data in topics:

                    topic_number = topic_data.get("number")
                    topic_title = topic_data.get("title")

                    if (
                        type(topic_number) is not int
                        or topic_number < 1
                    ):
                        raise ValueError(
                            f"Invalid topic number in "
                            f"{code}, chapter {number}."
                        )

                    if topic_number in topic_numbers:
                        raise ValueError(
                            f"Duplicate topic number {topic_number} "
                            f"in {code}, chapter {number}."
                        )

                    topic_numbers.add(topic_number)

                    if (
                        not isinstance(topic_title, str)
                        or not topic_title.strip()
                    ):
                        raise ValueError(
                            "Every topic needs a valid title."
                        )

                    subtopics = topic_data.get("subtopics", [])

                    if not isinstance(subtopics, list):
                        raise ValueError(
                            f"Subtopics must be a list in "
                            f"{code}, chapter {number}, "
                            f"topic {topic_number}."
                        )

                    subtopic_numbers = set()

                    for subtopic_data in subtopics:

                        subtopic_number = subtopic_data.get("number")
                        subtopic_title = subtopic_data.get("title")

                        if (
                            type(subtopic_number) is not int
                            or subtopic_number < 1
                        ):
                            raise ValueError(
                                f"Invalid subtopic number in "
                                f"{code}, chapter {number}, "
                                f"topic {topic_number}."
                            )

                        if subtopic_number in subtopic_numbers:
                            raise ValueError(
                                f"Duplicate subtopic number "
                                f"{subtopic_number} in "
                                f"{code}, chapter {number}, "
                                f"topic {topic_number}."
                            )

                        subtopic_numbers.add(subtopic_number)

                        if (
                            not isinstance(subtopic_title, str)
                            or not subtopic_title.strip()
                        ):
                            raise ValueError(
                                "Every subtopic needs a valid title."
                            )


def import_syllabus():
    """Import chapters, topics and subtopics into the database."""

    data = load_syllabus_data()
    validate_syllabus(data)

    db = SessionLocal()

    created_chapters = 0
    updated_chapters = 0

    created_topics = 0
    updated_topics = 0

    created_subtopics = 0
    updated_subtopics = 0

    try:

        for year_data in data["syllabus"]:

            year_record = db.scalar(
                select(ExamYear).where(
                    ExamYear.year == year_data["year"]
                )
            )

            if not year_record:
                raise ValueError(
                    f"Examination year {year_data['year']} "
                    "does not exist in the database."
                )

            for subject_data in year_data.get("subjects", []):

                subject = db.scalar(
                    select(Subject).where(
                        Subject.code == subject_data["code"]
                    )
                )

                if not subject:
                    raise ValueError(
                        f"Subject {subject_data['code']} "
                        "does not exist in the database."
                    )

                version_number = subject_data.get("version", 1)

                syllabus_version = db.scalar(
                    select(SyllabusVersion).where(
                        SyllabusVersion.subject_id == subject.id,
                        SyllabusVersion.exam_year_id == year_record.id,
                        SyllabusVersion.version_number == version_number
                    )
                )

                if not syllabus_version:
                    raise ValueError(
                        f"Syllabus version not found for "
                        f"{subject.code}, {year_data['year']}."
                    )

                # Update source information when provided.
                source = subject_data.get("source") or {}

                if source.get("title"):
                    syllabus_version.source_title = source["title"]

                if source.get("url"):
                    syllabus_version.source_url = source["url"]

                # ------------------------------------------------
                # CHAPTER IMPORT
                # ------------------------------------------------

                for chapter_data in subject_data.get("chapters", []):

                    chapter = db.scalar(
                        select(Chapter).where(
                            Chapter.syllabus_version_id
                            == syllabus_version.id,
                            Chapter.chapter_number
                            == chapter_data["number"]
                        )
                    )

                    if chapter:

                        chapter.title = chapter_data["title"]

                        if "description" in chapter_data:
                            chapter.description = (
                                chapter_data["description"]
                            )

                        updated_chapters += 1

                    else:

                        chapter = Chapter(
                            syllabus_version_id=syllabus_version.id,
                            chapter_number=chapter_data["number"],
                            title=chapter_data["title"],
                            description=chapter_data.get("description")
                        )

                        db.add(chapter)
                        db.flush()

                        created_chapters += 1

                    # --------------------------------------------
                    # TOPIC IMPORT
                    # --------------------------------------------

                    for topic_data in chapter_data.get("topics", []):

                        topic = db.scalar(
                            select(Topic).where(
                                Topic.chapter_id == chapter.id,
                                Topic.topic_number == topic_data["number"]
                            )
                        )

                        if topic:

                            topic.title = topic_data["title"]

                            if "description" in topic_data:
                                topic.description = (
                                    topic_data["description"]
                                )

                            updated_topics += 1

                        else:

                            topic = Topic(
                                chapter_id=chapter.id,
                                topic_number=topic_data["number"],
                                title=topic_data["title"],
                                description=topic_data.get("description")
                            )

                            db.add(topic)
                            db.flush()

                            created_topics += 1

                        # ----------------------------------------
                        # SUBTOPIC IMPORT
                        # ----------------------------------------

                        for subtopic_data in topic_data.get(
                            "subtopics", []
                        ):

                            subtopic = db.scalar(
                                select(Subtopic).where(
                                    Subtopic.topic_id == topic.id,
                                    Subtopic.subtopic_number
                                    == subtopic_data["number"]
                                )
                            )

                            if subtopic:

                                subtopic.title = (
                                    subtopic_data["title"]
                                )

                                if "description" in subtopic_data:
                                    subtopic.description = (
                                        subtopic_data["description"]
                                    )

                                updated_subtopics += 1

                            else:

                                db.add(
                                    Subtopic(
                                        topic_id=topic.id,
                                        subtopic_number=(
                                            subtopic_data["number"]
                                        ),
                                        title=subtopic_data["title"],
                                        description=(
                                            subtopic_data.get("description")
                                        )
                                    )
                                )

                                created_subtopics += 1

        db.commit()

        print("\nICSE syllabus import completed successfully.")
        print("----------------------------------------------")
        print(f"Created chapters:    {created_chapters}")
        print(f"Updated chapters:    {updated_chapters}")
        print(f"Created topics:      {created_topics}")
        print(f"Updated topics:      {updated_topics}")
        print(f"Created subtopics:   {created_subtopics}")
        print(f"Updated subtopics:   {updated_subtopics}")
        print("----------------------------------------------")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    import_syllabus()
