import sys
from pathlib import Path
# Add backend root to Python import path
BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import DocumentPage
db = SessionLocal()
try:
    pages = db.scalars(
        select(DocumentPage)
        .where(DocumentPage.document_id == 5)
        .order_by(DocumentPage.page_number)
    ).all()
    for page in pages:
        if page.page_number in [1, 2, 3, 4, 5]:
            print("\n" + "=" * 80)
            print(f"PAGE {page.page_number}")
            print("=" * 80)
            print(page.extracted_text)
finally:
    db.close()
