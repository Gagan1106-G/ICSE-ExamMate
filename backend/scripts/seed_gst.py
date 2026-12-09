from app.database.connection import SessionLocal, Base
# Import every related model before using the ORM.
from app.models.topic import Topic
from app.models.subtopic import Subtopic
from app.models.learning_content import LearningContent
from app.models.learning_example import LearningExample
from app.models.practice_question import PracticeQuestion
from app.models.learning_resource import LearningResource
TOPIC_ID = 1
LESSON_TITLE = "GST: Concepts, Calculations and Applications"
LESSON_CONTENT = """
GOODS AND SERVICES TAX (GST)
1. What is GST?
Goods and Services Tax (GST) is an indirect tax charged on the
supply of goods and services. In GST mathematics problems, the
taxable value and applicable tax rate are generally provided or
must be calculated from the information in the question.
2. Important Terms
List Price: The displayed or listed price of an item before discount.
Discount: A reduction given on the list price.
Taxable Value: The value on which GST is calculated after applying
the relevant discount.
GST Rate: The percentage of GST applicable to an item or service.
CGST: Central Goods and Services Tax.
SGST: State Goods and Services Tax.
3. Discount Calculations
Discount = List Price x Discount Rate / 100
Price after Discount = List Price - Discount
Alternatively:
Price after Discount = List Price x (100 - Discount Rate) / 100
4. GST Calculations
GST Amount = Taxable Value x GST Rate / 100
Price Including GST = Taxable Value + GST Amount
Price Including GST = Taxable Value x (100 + GST Rate) / 100
Remember: Apply the discount before calculating GST when the
question specifies that GST is charged on the discounted price.
5. CGST and SGST
For an intra-state transaction where the total GST is divided
equally:
CGST Rate = Total GST Rate / 2
SGST Rate = Total GST Rate / 2
CGST Amount = Taxable Value x CGST Rate / 100
SGST Amount = Taxable Value x SGST Rate / 100
The consumer's total payment includes the taxable value,
CGST and SGST.
6. Reverse GST Calculations
When the price including GST is known:
Taxable Value = Price Including GST x 100 / (100 + GST Rate)
GST Amount = Price Including GST - Taxable Value
7. Finding the Original List Price
When the discounted price is known:
List Price = Discounted Price x 100 / (100 - Discount Rate)
8. Profit and Loss Connection
Profit = Selling Price - Cost Price
Loss = Cost Price - Selling Price
Profit Percentage = Profit / Cost Price x 100
Loss Percentage = Loss / Cost Price x 100
When a question combines profit or loss, discount and GST,
identify the correct price at each stage. GST collected from
the consumer is a tax component, not the seller's profit.
9. Problem-Solving Method
Step 1: Identify the list price or cost price.
Step 2: Calculate the discount, if applicable.
Step 3: Find the taxable value.
Step 4: Calculate GST using the rate given in the question.
Step 5: Separate CGST and SGST when required.
Step 6: Calculate the final amount payable.
10. Common Mistakes to Avoid
- Calculating GST on the original list price when a discount applies.
- Adding the GST rate directly to the discount rate.
- Forgetting to divide the total GST rate when equal CGST and SGST
  rates are required.
- Confusing cost price, list price and taxable value.
- Using a GST rate that was not supplied in the question.
Always use the GST rate stated in the problem.
"""
EXAMPLES = [
    {
        "title": "GST after a Discount",
        "question": (
            "An item has a list price of Rs. 2,500. A discount of 10% "
            "is offered. GST is charged at 12% on the discounted price. "
            "Find the final amount payable."
        ),
        "solution": """
Step 1: Calculate the discount.
Discount = 2,500 x 10 / 100 = Rs. 250
Step 2: Calculate the taxable value.
Taxable Value = 2,500 - 250 = Rs. 2,250
Step 3: Calculate GST.
GST = 2,250 x 12 / 100 = Rs. 270
Step 4: Calculate the final amount.
Final Amount = 2,250 + 270 = Rs. 2,520
Answer: Rs. 2,520.
""",
        "difficulty": "easy",
        "display_order": 1,
    },
    {
        "title": "Splitting GST into CGST and SGST",
        "question": (
            "The taxable value of an item is Rs. 4,000. The total GST "
            "rate is 18%. If the transaction is intra-state and GST is "
            "divided equally, calculate CGST, SGST and the final amount."
        ),
        "solution": """
Step 1: Find the CGST and SGST rates.
CGST Rate = 18 / 2 = 9%
SGST Rate = 18 / 2 = 9%
Step 2: Calculate CGST.
CGST = 4,000 x 9 / 100 = Rs. 360
Step 3: Calculate SGST.
SGST = 4,000 x 9 / 100 = Rs. 360
Step 4: Calculate the final amount.
Final Amount = 4,000 + 360 + 360 = Rs. 4,720
Answer:
CGST = Rs. 360
SGST = Rs. 360
Final Amount = Rs. 4,720
""",
        "difficulty": "medium",
        "display_order": 2,
    },
    {
        "title": "Finding the Price Before GST",
        "question": (
            "An item costs Rs. 1,180 including GST at 18%. "
            "Find its taxable value and the GST amount."
        ),
        "solution": """
Step 1: Identify the given values.
Price including GST = Rs. 1,180
GST Rate = 18%
Step 2: Calculate the taxable value.
Taxable Value = 1,180 x 100 / (100 + 18)
Taxable Value = 1,180 x 100 / 118
Taxable Value = Rs. 1,000
Step 3: Calculate GST.
GST = 1,180 - 1,000 = Rs. 180
Answer:
Taxable Value = Rs. 1,000
GST Amount = Rs. 180
""",
        "difficulty": "medium",
        "display_order": 3,
    },
]
RESOURCE_TITLE = "Official CISCE Mathematics Syllabus 2027"
RESOURCE_URL = "https://cisce.org/wp-content/uploads/2025/02/9.-Mathematics.pdf"
def main():
    missing_tables = [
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
    if missing_tables:
        raise RuntimeError(
            f"Models are not registered: {', '.join(missing_tables)}"
        )
    db = SessionLocal()
    try:
        topic = db.query(Topic).filter(Topic.id == TOPIC_ID).first()
        if topic is None:
            raise RuntimeError(f"Topic ID {TOPIC_ID} was not found.")
        lesson = (
            db.query(LearningContent)
            .filter(
                LearningContent.topic_id == TOPIC_ID,
                LearningContent.subtopic_id.is_(None),
                LearningContent.content_type == "lesson",
            )
            .first()
        )
        if lesson is None:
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
            print("Prepared GST lesson.")
        else:
            print("GST lesson already exists; skipped.")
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
                print(f"Prepared example: {item['title']}")
            else:
                print(f"Example already exists; skipped: {item['title']}")
        resource = (
            db.query(LearningResource)
            .filter(
                LearningResource.topic_id == TOPIC_ID,
                LearningResource.title == RESOURCE_TITLE,
            )
            .first()
        )
        if resource is None:
            db.add(
                LearningResource(
                    topic_id=TOPIC_ID,
                    subtopic_id=None,
                    title=RESOURCE_TITLE,
                    resource_type="pdf",
                    url=RESOURCE_URL,
                    description=(
                        "Official CISCE Class X Mathematics syllabus "
                        "for examination year 2027. Refer to the "
                        "Commercial Mathematics and GST sections."
                    ),
                    display_order=1,
                )
            )
            print("Prepared official syllabus resource.")
        else:
            print("Official syllabus resource already exists; skipped.")
        db.commit()
        print("\nGST content committed successfully.")
        print("\nVERIFICATION")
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
