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
from app.services.question_extractor import extract_questions_from_pages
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
            raise RuntimeError(
                "The supplied run is not the active processing run."
            )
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
        proposed = extract_questions_from_pages(
            args.document_id,
            pages,
        )
        page_counts = Counter(
            item["page_number"] for item in proposed
        )
        type_counts = Counter(
            item["question_type"] for item in proposed
        )
        preview = {
            "document_id": args.document_id,
            "processing_run_id": args.run_id,
            "parser_version": "hierarchy-v2-preview",
            "existing_database_records": existing_count,
            "proposed_question_count": len(proposed),
            "page_distribution": dict(sorted(page_counts.items())),
            "type_distribution": dict(sorted(type_counts.items())),
            "questions": proposed,
        }
        output_path = (
            BACKEND_ROOT
            / "scripts"
            / f"question_extraction_v2_document_{args.document_id}_preview.json"
        )
        output_path.write_text(
            json.dumps(preview, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print("\nQUESTION EXTRACTION V2 — PREVIEW")
        print("=" * 75)
        print("Document ID:", args.document_id)
        print("Processing run:", args.run_id)
        print("Existing database records:", existing_count)
        print("Proposed corrected records:", len(proposed))
        print("Database modified: NO")
        print("\nQUESTION DISTRIBUTION BY PAGE")
        print("=" * 75)
        for page, count in sorted(page_counts.items()):
            print(f"Page {page:>2}: {count} records")
        print("\nQUESTION TYPE DISTRIBUTION")
        print("=" * 75)
        for question_type, count in sorted(type_counts.items()):
            print(f"{question_type}: {count}")
        print("\nFIRST 30 PROPOSED RECORDS")
        print("=" * 100)
        for item in proposed[:30]:
            print(
                f"\n{item['question_number']} | "
                f"Page {item['page_number']} | "
                f"Parent: {item['parent_question_number']} | "
                f"Type: {item['question_type']} | "
                f"Marks: {item['marks']}"
            )
            print("Text:", item["question_text"][:450])
        print("\nFIRST 3 MCQ RECORDS")
        print("=" * 100)
        mcqs = [
            item for item in proposed
            if item["question_type"] == "mcq"
        ]
        for item in mcqs[:3]:
            print(f"\n{item['question_number']}")
            print(item["question_text"])
        print("\nPREVIEW JSON")
        print("=" * 75)
        print(output_path)
        print("\nPREVIEW COMPLETED — DATABASE UNCHANGED")
    finally:
        db.close()
if __name__ == "__main__":
    main()
