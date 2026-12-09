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
TOPIC_ID = 2
LESSON_TITLE = "Banking: Recurring Deposits and Interest"
LESSON_CONTENT = """
BANKING – RECURRING DEPOSIT ACCOUNTS
1. Introduction
A bank provides different types of accounts to help people save
money. A Recurring Deposit (RD) account allows a customer to deposit
a fixed amount every month for a selected period.
The bank pays interest on the deposits according to the applicable
rate and period.
2. Important Terms
Recurring Deposit:
An account in which a fixed amount is deposited every month.
Monthly Instalment:
The fixed amount deposited by the account holder every month.
Principal:
The total amount deposited during the entire period.
Rate of Interest:
The annual interest rate offered by the bank, expressed as a
percentage.
Maturity Value:
The total amount received when the recurring deposit reaches
maturity. It includes the total deposits and interest.
3. Total Amount Deposited
Total Deposits = Monthly Instalment x Number of Months
If a person deposits Rs. 1,000 every month for 12 months:
Total Deposits = 1,000 x 12 = Rs. 12,000
4. Interest on a Recurring Deposit
For the standard school-level recurring deposit formula:
Interest = P x n(n + 1) x r / 2400
Where:
P = Monthly instalment
n = Number of months
r = Annual rate of interest in percent
Use the formula when the question provides a monthly instalment,
number of months and annual rate of interest.
5. Maturity Value
Maturity Value = Total Deposits + Interest
Or:
Maturity Value = (P x n) + Interest
6. Problem-Solving Method
Step 1: Identify the monthly instalment.
Step 2: Identify the number of months.
Step 3: Identify the annual rate of interest.
Step 4: Calculate interest using the recurring deposit formula.
Step 5: Calculate total deposits.
Step 6: Add interest to total deposits to find maturity value.
7. Important Points
- Convert the deposit period into months when necessary.
- Use the annual rate of interest in the formula.
- Do not confuse the monthly instalment with the total deposit.
- Maturity value includes both deposits and interest.
- Follow the formula and conventions specified in the question.
Always check the values and units before substituting them.
"""
EXAMPLES = [
    {
        "title": "Calculating Interest on a Recurring Deposit",
        "question": (
            "A person deposits Rs. 500 every month in a recurring "
            "deposit account for 12 months. If the annual rate of "
            "interest is 8%, calculate the interest earned."
        ),
        "solution": """
Given:
P = Rs. 500
n = 12 months
r = 8%
Formula:
Interest = P x n(n + 1) x r / 2400
Substitution:
Interest = 500 x 12 x 13 x 8 / 2400
Interest = Rs. 260
Answer: The interest earned is Rs. 260.
""",
        "difficulty": "easy",
        "display_order": 1,
    },
    {
        "title": "Finding the Maturity Value",
        "question": (
            "A customer deposits Rs. 800 every month for 15 months "
            "at an annual interest rate of 8%. Find the maturity value."
        ),
        "solution": """
Given:
P = Rs. 800
n = 15 months
r = 8%
Step 1: Calculate interest.
Interest = P x n(n + 1) x r / 2400
Interest = 800 x 15 x 16 x 8 / 2400
Interest = Rs. 640
Step 2: Calculate total deposits.
Total Deposits = 800 x 15
Total Deposits = Rs. 12,000
Step 3: Calculate maturity value.
Maturity Value = Total Deposits + Interest
= 12,000 + 640
= Rs. 12,640
Answer: The maturity value is Rs. 12,640.
""",
        "difficulty": "medium",
        "display_order": 2,
    },
    {
        "title": "Finding the Monthly Instalment",
        "question": (
            "A person deposits an equal amount every month for "
            "12 months. The total amount deposited, excluding "
            "interest, is Rs. 18,000. Find the monthly instalment."
        ),
        "solution": """
Given:
Total Deposits = Rs. 18,000
Number of Months = 12
Formula:
Total Deposits = Monthly Instalment x Number of Months
Therefore:
Monthly Instalment = Total Deposits / Number of Months
= 18,000 / 12
= Rs. 1,500
Answer: The monthly instalment is Rs. 1,500.
""",
        "difficulty": "easy",
        "display_order": 3,
    },
]
RESOURCE_TITLE = "Official CISCE Mathematics Syllabus 2027"
RESOURCE_URL = "https://cisce.org/wp-content/uploads/2025/02/9.-Mathematics.pdf"
def main():
    missing = [
        name for name in [
            "topics",
            "subtopics",
            "learning_contents",
            "learning_examples",
            "practice_questions",
            "learning_resources",
        ]
        if name not in Base.metadata.tables
    ]
    if missing:
        raise RuntimeError(f"Missing model registrations: {missing}")
    db = SessionLocal()
    try:
        topic = db.query(Topic).filter(Topic.id == TOPIC_ID).first()
        if topic is None or topic.title != "Banking":
            raise RuntimeError("Banking topic ID verification failed.")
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
            print("Prepared Banking lesson.")
        else:
            print("Banking lesson already exists; skipped.")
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
        print("\nBANKING CONTENT SAVED SUCCESSFULLY")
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
