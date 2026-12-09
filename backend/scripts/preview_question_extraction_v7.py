import sys
import json
import argparse
from pathlib import Path
from collections import Counter
BACKEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_ROOT))
from sqlalchemy import select, func
from app.database.connection import SessionLocal
from app.models.document import Document, DocumentPage
from app.models.extracted_question import ExtractedQuestion
from app.services.question_extractor_v7 import extract_questions_from_pages_v7
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--document-id", type=int, required=True)
    parser.add_argument("--run-id", type=int, required=True)
    args = parser.parse_args()
    db = SessionLocal()
    try:
        document = db.get(Document, args.document_id)
        if document is None:
            raise RuntimeError("Document not found.")
        if document.active_processing_run_id != args.run_id:
            raise RuntimeError("The supplied run is not the active processing run.")
        pages = list(
            db.scalars(
                select(DocumentPage)
                .where(
                    DocumentPage.document_id == args.document_id,
                    DocumentPage.processing_run_id == args.run_id,
                )
                .order_by(DocumentPage.page_number)
            ).all()
        )
        if not pages:
            raise RuntimeError("No pages found for this processing run.")
        existing_count = db.scalar(
            select(func.count())
            .select_from(ExtractedQuestion)
            .where(
                ExtractedQuestion.document_id == args.document_id,
                ExtractedQuestion.processing_run_id == args.run_id,
            )
        )
        proposed = extract_questions_from_pages_v7(args.document_id, pages)
        page_counts = Counter(q["page_number"] for q in proposed)
        type_counts = Counter(q["question_type"] for q in proposed)
        payload = {
            "document_id": args.document_id,
            "source_processing_run_id": args.run_id,
            "parser_version": "question-extractor-v7-preview",
            "existing_database_records": existing_count,
            "proposed_question_count": len(proposed),
            "page_distribution": dict(sorted(page_counts.items())),
            "type_distribution": dict(sorted(type_counts.items())),
            "records_with_marks": sum(q["marks"] is not None for q in proposed),
            "average_confidence": (
                round(sum(q["confidence"] for q in proposed) / len(proposed), 3)
                if proposed else None
            ),
            "questions": proposed,
        }
        output = (
            BACKEND_ROOT / "scripts" /
            f"question_extraction_v7_document_{args.document_id}_preview.json"
        )
        output.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print("\nQUESTION EXTRACTION V7 — PREVIEW ONLY")
        print("=" * 72)
        print("Document:", args.document_id)
        print("Source processing run:", args.run_id)
        print("Existing database records:", existing_count)
        print("Proposed records:", len(proposed))
        print("Records with marks:", payload["records_with_marks"])
        print("Average provisional confidence:", payload["average_confidence"])
        print("Database modified: NO")
        print("\nTYPE DISTRIBUTION")
        for kind, count in sorted(type_counts.items()):
            print(f"{kind:<22} {count}")
        print("\nQUESTION RECORDS")
        print("=" * 100)
        for q in proposed:
            print(
                f"{q['question_number']:<12} | "
                f"{q['question_type']:<18} | "
                f"marks={str(q['marks']):<4} | "
                f"page={q['page_number']:>2} | "
                f"confidence={q['confidence']:.2f}"
            )
            print("  ", q["question_text"][:220])
        print("\nPreview JSON:", output)
        print("PREVIEW COMPLETE — DATABASE UNCHANGED")
    finally:
        db.close()
if __name__ == "__main__":
    main()
