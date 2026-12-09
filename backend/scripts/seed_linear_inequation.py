import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database.connection import SessionLocal, Base
from app.models.topic import Topic
from app.models.subtopic import Subtopic
from app.models.learning_content import LearningContent
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.learning_resource import LearningResource
TOPIC_ID = 4
LESSON_TITLE = "Linear Inequations: Solving and Representing Solutions"
LESSON_CONTENT = """
LINEAR INEQUATIONS IN ONE VARIABLE
1. Introduction
An inequality compares two quantities that may not be equal.
A linear inequation in one variable contains a variable whose
highest power is one.
Unlike an equation, an inequation generally represents a range
or set of possible values.
2. Symbols of Inequality
<  means less than.
>  means greater than.
<= means less than or equal to.
>= means greater than or equal to.
Examples:
x < 5 means x is less than 5.
x > 3 means x is greater than 3.
x <= 7 means x can be 7 or any smaller number.
x >= 2 means x can be 2 or any greater number.
3. Rules for Solving Linear Inequations
Rule 1: Adding the same number to both sides does not change
the inequality sign.
Rule 2: Subtracting the same number from both sides does not
change the inequality sign.
Rule 3: Multiplying both sides by a positive number does not
change the inequality sign.
Rule 4: Dividing both sides by a positive number does not
change the inequality sign.
Rule 5: Multiplying or dividing both sides by a negative number
requires reversing the inequality sign.
For example:
-2x > 6
Divide both sides by -2 and reverse the sign.
x < -3
4. Solving a Linear Inequation
Consider:
3x + 4 < 16
Subtract 4 from both sides.
3x < 12
Divide both sides by 3.
x < 4
Therefore, every real number less than 4 is a solution.
5. Solution Set
The solution set is the collection of all values that satisfy
the given inequation.
For x < 4, values such as 0, 2 and 3 are solutions.
The value 4 is not included.
For x <= 4, the value 4 is also included.
6. Representing Solutions on a Number Line
An open circle is used when the endpoint is not included.
A filled circle is used when the endpoint is included.
For x < 4:
Use an open circle at 4 and indicate values to its left.
For x >= 2:
Use a filled circle at 2 and indicate values to its right.
7. Problem-Solving Method
Step 1: Remove brackets if present.
Step 2: Collect variable terms on one side.
Step 3: Collect constant terms on the other side.
Step 4: Simplify both sides.
Step 5: Divide or multiply to isolate the variable.
Step 6: Reverse the inequality sign if multiplying or dividing
by a negative number.
Step 7: Express the solution set clearly.
8. Common Mistakes to Avoid
- Forgetting to reverse the sign when dividing by a negative number.
- Treating a strict inequality as an inclusive inequality.
- Making arithmetic mistakes while simplifying.
- Confusing the open and filled circles on a number line.
- Giving only one value instead of the complete solution set.
Always check whether the endpoint is included in the solution.
"""
EXAMPLES = [
    {
        "title": "Solving a Simple Linear Inequation",
        "question": "Solve: 3x + 4 < 16.",
        "solution": """
Given:
3x + 4 < 16
Step 1: Subtract 4 from both sides.
3x < 16 - 4
3x < 12
Step 2: Divide both sides by 3.
x < 12 / 3
x < 4
Answer: x < 4.
""",
        "difficulty": "easy",
        "display_order": 1,
    },
    {
        "title": "Inequation Involving a Negative Coefficient",
        "question": "Solve: -2x + 5 >= 11.",
        "solution": """
Given:
-2x + 5 >= 11
Step 1: Subtract 5 from both sides.
-2x >= 6
Step 2: Divide both sides by -2.
Remember to reverse the inequality sign.
x <= -3
Answer: x <= -3.
""",
        "difficulty": "medium",
        "display_order": 2,
    },
    {
        "title": "Solving an Inequation with Brackets",
        "question": "Solve: 2( x - 3 ) < 3x + 1.",
        "solution": """
Given:
2(x - 3) < 3x + 1
Step 1: Expand the brackets.
2x - 6 < 3x + 1
Step 2: Subtract 2x from both sides.
-6 < x + 1
Step 3: Subtract 1 from both sides.
-7 < x
Therefore:
x > -7
Answer: x > -7.
""",
        "difficulty": "medium",
        "display_order": 3,
    },
]
RESOURCE_TITLE = "Official CISCE Mathematics Syllabus 2027"
RESOURCE_URL = "https://cisce.org/wp-content/uploads/2025/02/9.-Mathematics.pdf"
def main():
    required_tables = [
        "topics",
        "subtopics",
        "learning_contents",
        "learning_examples",
        "practice_questions",
        "learning_resources",
    ]
    missing = [
        name for name in required_tables
        if name not in Base.metadata.tables
    ]
    if missing:
        raise RuntimeError(f"Missing model registrations: {missing}")
    db = SessionLocal()
    try:
        topic = db.query(Topic).filter(
            Topic.id == TOPIC_ID
        ).first()
        if topic is None or topic.title != "Linear Inequations":
            raise RuntimeError("Linear Inequation topic verification failed.")
        existing_lesson = (
            db.query(LearningContent)
            .filter(
                LearningContent.topic_id == TOPIC_ID,
                LearningContent.subtopic_id.is_(None),
                LearningContent.content_type == "lesson",
            )
            .first()
        )
        if existing_lesson is None:
            db.add(
                LearningContent(
                    topic_id=TOPIC_ID,
                    subtopic_id=None,
                    title=LESSON_TITLE,
                    content_type="lesson",
                    content=LESSON_CONTENT.strip(),
                    display_order=1,
                )
            )
            print("Prepared Linear Inequation lesson.")
        else:
            print("Lesson already exists; skipped.")
        for item in EXAMPLES:
            existing = (
                db.query(LearningExample)
                .filter(
                    LearningExample.topic_id == TOPIC_ID,
                    LearningExample.title == item["title"],
                )
                .first()
            )
            if existing is None:
                db.add(
                    LearningExample(
                        topic_id=TOPIC_ID,
                        subtopic_id=None,
                        title=item["title"],
                        question=item["question"],
                        solution=item["solution"].strip(),
                        difficulty=item["difficulty"],
                        display_order=item["display_order"],
                    )
                )
                print("Prepared example:", item["title"])
            else:
                print("Example already exists; skipped:", item["title"])
        existing_resource = (
            db.query(LearningResource)
            .filter(
                LearningResource.topic_id == TOPIC_ID,
                LearningResource.title == RESOURCE_TITLE,
            )
            .first()
        )
        if existing_resource is None:
            db.add(
                LearningResource(
                    topic_id=TOPIC_ID,
                    subtopic_id=None,
                    title=RESOURCE_TITLE,
                    resource_type="pdf",
                    url=RESOURCE_URL,
                    description=(
                        "Official CISCE Class X Mathematics syllabus "
                        "for examination year 2027."
                    ),
                    display_order=1,
                )
            )
            print("Prepared official syllabus resource.")
        else:
            print("Official syllabus resource already exists; skipped.")
        db.commit()
        print("\nLINEAR INEQUATION CONTENT SAVED SUCCESSFULLY")
        print(
            "Lessons:",
            db.query(LearningContent)
            .filter(LearningContent.topic_id == TOPIC_ID)
            .count(),
        )
        print(
            "Examples:",
            db.query(LearningExample)
            .filter(LearningExample.topic_id == TOPIC_ID)
            .count(),
        )
        print(
            "Resources:",
            db.query(LearningResource)
            .filter(LearningResource.topic_id == TOPIC_ID)
            .count(),
        )
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()

