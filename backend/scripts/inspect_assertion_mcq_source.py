import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
db = SessionLocal()
try:
    pages = db.scalars(
        select(DocumentPage)
        .where(
            DocumentPage.document_id == 7,
            DocumentPage.processing_run_id == 7,
            DocumentPage.page_number.in_([5, 7]),
        )
        .order_by(DocumentPage.page_number)
    ).all()
    for page in pages:
        print(f"\n{'=' * 75}")
        print(f"ORIGINAL EXTRACTED TEXT — PAGE {page.page_number}")
        print("=" * 75)
        for number, line in enumerate(page.extracted_text.splitlines(), 1):
            print(f"{number:03}: {line}")
finally:
    db.close()
