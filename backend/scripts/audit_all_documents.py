import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.extracted_question import ExtractedQuestion
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
db = SessionLocal()
try:
    documents = db.query(Document).order_by(Document.id).all()
    print("ICSE EXAMMATE — DATABASE-WIDE DOCUMENT AUDIT")
    print("=" * 75)
    print("Total uploaded documents:", len(documents))
    for doc in documents:
        question_count = db.query(ExtractedQuestion).filter(
            ExtractedQuestion.document_id == doc.id
        ).count()
        visual_count = db.query(DocumentVisualAsset).filter(
            DocumentVisualAsset.document_id == doc.id
        ).count()
        region_count = db.query(DocumentRegion).filter(
            DocumentRegion.document_id == doc.id
        ).count()
        print("\nDocument ID:", doc.id)
        print("Filename:", doc.original_filename)
        print("Type:", doc.file_type)
        print("Document classification:", doc.document_type)
        print("Status:", doc.status)
        print("Pages:", doc.page_count)
        print("Extracted questions:", question_count)
        print("Visual assets:", visual_count)
        print("Document regions:", region_count)
    print("\nDATABASE AUDIT COMPLETE")
    print("Read-only: No database records modified.")
finally:
    db.close()
