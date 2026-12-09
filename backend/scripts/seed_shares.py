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
TOPIC_ID = 3
LESSON_TITLE = "Shares and Dividends: Investment and Returns"
LESSON_CONTENT = """
SHARES AND DIVIDENDS
1. Introduction
A company may raise capital by issuing shares to investors.
A person who purchases shares becomes a shareholder of that
company.
A company may distribute a portion of its profits to shareholders
as a dividend. The dividend is generally expressed as a percentage
of the face value of a share.
2. Important Terms
Share:
A unit of ownership in a company.
Face Value:
The nominal value printed on a share.
Market Value:
The price at which a share is bought or sold in the market.
At Par:
When the market value equals the face value.
At Premium:
When the market value is greater than the face value.
At Discount:
When the market value is less than the face value.
Dividend:
The amount distributed by a company to its shareholders,
usually expressed as a percentage of face value.
Investment:
The total amount paid to purchase shares.
Annual Income:
The total dividend received by a shareholder in one year.
3. Calculating the Cost of Shares
Investment = Number of Shares x Market Value per Share
Remember that the market value, rather than the face value,
is used to calculate the purchase cost when shares are bought
at a premium or discount.
4. Calculating Dividend
Dividend per Share = Face Value x Dividend Rate / 100
Total Annual Dividend = Number of Shares x Dividend per Share
Important: Dividend is calculated on the face value, not the
market value, unless a question explicitly specifies otherwise.
5. Calculating Rate of Return
Rate of Return = Annual Dividend Income / Total Investment x 100
The rate of return compares the annual dividend income with
the amount invested.
6. Problem-Solving Method
Step 1: Identify the face value of each share.
Step 2: Identify the market value of each share.
Step 3: Calculate the total investment.
Step 4: Calculate the dividend per share.
Step 5: Calculate the total annual dividend.
Step 6: Calculate the rate of return if required.
7. Common Mistakes to Avoid
- Using market value instead of face value to calculate dividend.
- Using face value instead of market value to calculate investment.
- Confusing dividend per share with total annual dividend.
- Forgetting to multiply by the number of shares.
- Calculating the rate of return using the wrong investment amount.
Always identify whether the question asks for investment,
dividend income or rate of return.
"""
EXAMPLES = [
    {
        "title": "Finding the Dividend per Share",
        "question": (
            "A company declares a dividend of 12% on shares having "
            "a face value of Rs. 100 each. Find the dividend received "
            "per share."
        ),
        "solution": """
Given:
Face Value = Rs. 100
Dividend Rate = 12%
Formula:
Dividend per Share = Face Value x Dividend Rate / 100
Substitution:
= 100 x 12 / 100
= Rs. 12
Answer: The dividend received per share is Rs. 12.
""",
        "difficulty": "easy",
        "display_order": 1,
    },
    {
        "title": "Calculating Total Investment and Annual Dividend",
        "question": (
            "A person purchases 200 shares of face value Rs. 10 "
            "each at a market value of Rs. 15 per share. The company "
            "declares a dividend of 20%. Calculate the total "
            "investment and annual dividend income."
        ),
        "solution": """
Given:
Number of Shares = 200
Face Value = Rs. 10
Market Value = Rs. 15
Dividend Rate = 20%
Step 1: Calculate total investment.
Investment = Number of Shares x Market Value
= 200 x 15
= Rs. 3,000
Step 2: Calculate dividend per share.
Dividend per Share = 10 x 20 / 100
= Rs. 2
Step 3: Calculate total annual dividend.
Annual Dividend = 200 x 2
= Rs. 400
Answer:
Total Investment = Rs. 3,000
Annual Dividend Income = Rs. 400
""",
        "difficulty": "medium",
        "display_order": 2,
    },
    {
        "title": "Finding the Rate of Return",
        "question": (
            "An investor purchases 100 shares at Rs. 50 each. "
            "Each share has a face value of Rs. 40 and earns an "
            "annual dividend of 10%. Calculate the rate of return."
        ),
        "solution": """
Given:
Number of Shares = 100
Market Value = Rs. 50
Face Value = Rs. 40
Dividend Rate = 10%
Step 1: Calculate total investment.
Investment = 100 x 50
= Rs. 5,000
Step 2: Calculate dividend per share.
Dividend per Share = 40 x 10 / 100
= Rs. 4
Step 3: Calculate annual dividend income.
Annual Dividend = 100 x 4
= Rs. 400
Step 4: Calculate rate of return.
Rate of Return = Annual Dividend / Investment x 100
= 400 / 5,000 x 100
= 8%
Answer: The rate of return is 8%.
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
        if topic is None or topic.title != "Shares and Dividends":
            raise RuntimeError("Shares and Dividends topic verification failed.")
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
            print("Prepared Shares and Dividends lesson.")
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
        print("\nSHARES AND DIVIDENDS CONTENT SAVED SUCCESSFULLY")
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
