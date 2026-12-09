import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database.connection import SessionLocal
from app.models.topic import Topic
from app.models.subtopic import Subtopic
from app.models.practice_question import PracticeQuestion
db = SessionLocal()
try:
    topic = db.get(Topic, 5)
    if not topic or topic.title != "Quadratic Equations":
        raise RuntimeError("Expected Quadratic Equations topic with ID 5 was not found.")
    question_text = "Which pair gives the roots of x² - 5x + 6 = 0?"
    existing = db.query(PracticeQuestion).filter(
        PracticeQuestion.topic_id == topic.id,
        PracticeQuestion.question == question_text
    ).first()
    if existing:
        print("Test question already exists. ID:", existing.id)
    else:
        question = PracticeQuestion(
            topic_id=topic.id,
            subtopic_id=None,
            question=question_text,
            question_type="multiple_choice",
            options={
                "A": "1 and 6",
                "B": "2 and 3",
                "C": "-2 and -3",
                "D": "-1 and -6"
            },
            correct_answer="B",
            explanation="Factor the expression: x² - 5x + 6 = (x - 2)(x - 3). Therefore, the roots are 2 and 3.",
            difficulty="easy",
            marks=1
        )
        db.add(question)
        db.commit()
        db.refresh(question)
        print("Test question inserted successfully. ID:", question.id)
finally:
    db.close()

