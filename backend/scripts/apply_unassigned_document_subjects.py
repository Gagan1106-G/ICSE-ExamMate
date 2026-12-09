import argparse
import json
import sys
from pathlib import Path
from app.database.connection import SessionLocal
from app.models.student import Student
from app.models.document import Document
from app.models.subject import Subject
PREVIEW_PATH = Path(__file__).resolve().parent / "unassigned_subject_classification_preview.json"
EXPECTED_DOCUMENTS = 18
MIN_CONFIDENCE = 0.98
def validate_preview(preview):
    if preview.get("mode") != "READ_ONLY_PREVIEW":
        raise ValueError("Preview mode is not READ_ONLY_PREVIEW.")
    if preview.get("database_modified") is not False:
        raise ValueError("Preview does not confirm database_modified=False.")
    results = preview.get("results")
    if not isinstance(results, list) or len(results) != EXPECTED_DOCUMENTS:
        raise ValueError(f"Expected exactly {EXPECTED_DOCUMENTS} results.")
    if preview.get("documents_checked") != EXPECTED_DOCUMENTS:
        raise ValueError("documents_checked does not match expected count.")
    if preview.get("proposed") != EXPECTED_DOCUMENTS:
        raise ValueError("Not all documents have proposed assignments.")
    if preview.get("needs_review") != 0 or preview.get("no_evidence") != 0:
        raise ValueError("Preview contains documents requiring review.")
    seen_ids = set()
    for item in results:
        document_id = item.get("document_id")
        proposal = item.get("proposed_subject")
        if not isinstance(document_id, int) or document_id in seen_ids:
            raise ValueError(f"Invalid or duplicate document ID: {document_id}")
        seen_ids.add(document_id)
        if item.get("decision") != "proposed" or not isinstance(proposal, dict):
            raise ValueError(f"Document {document_id} has no valid proposal.")
        if proposal.get("source") != "paper_code_inference":
            raise ValueError(f"Unexpected inference source for document {document_id}.")
        if float(proposal.get("confidence", 0)) < MIN_CONFIDENCE:
            raise ValueError(f"Confidence too low for document {document_id}.")
        if not proposal.get("subject_code") or not proposal.get("subject_name"):
            raise ValueError(f"Missing subject identity for document {document_id}.")
    return results
def main():
    parser = argparse.ArgumentParser(
        description="Safely apply validated document subject classifications."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Commit validated assignments to the database."
    )
    args = parser.parse_args()
    if not PREVIEW_PATH.exists():
        raise FileNotFoundError(f"Preview file not found: {PREVIEW_PATH}")
    preview = json.loads(PREVIEW_PATH.read_text(encoding="utf-8"))
    results = validate_preview(preview)
    db = SessionLocal()
    try:
        updates = []
        print("\nDOCUMENT SUBJECT CLASSIFICATION")
        print("=" * 60)
        print("Mode:", "APPLY" if args.apply else "VALIDATION ONLY")
        print("Preview generated:", preview.get("generated_at"))
        print("Documents:", len(results))
        for item in results:
            document_id = item["document_id"]
            proposal = item["proposed_subject"]
            document = db.query(Document).filter(
                Document.id == document_id
            ).one_or_none()
            if document is None:
                raise ValueError(f"Document {document_id} no longer exists.")
            if document.subject_id is not None:
                raise ValueError(
                    f"Document {document_id} already has subject_id={document.subject_id}."
                )
            if document.subject_classification_source != "unclassified":
                raise ValueError(
                    f"Document {document_id} classification source changed."
                )
            if document.subject_classification_status != "pending_review":
                raise ValueError(
                    f"Document {document_id} classification status changed."
                )
            if document.status != item.get("document_status"):
                raise ValueError(
                    f"Document {document_id} processing status changed."
                )
            if document.original_filename != item.get("filename"):
                raise ValueError(
                    f"Document {document_id} filename no longer matches preview."
                )
            if document.active_processing_run_id != item.get("active_processing_run_id"):
                raise ValueError(
                    f"Document {document_id} active processing run changed."
                )
            subject = db.query(Subject).filter(
                Subject.code == proposal["subject_code"],
                Subject.is_active.is_(True)
            ).one_or_none()
            if subject is None:
                raise ValueError(
                    f"Active subject not found: {proposal['subject_code']}."
                )
            if subject.id != proposal["subject_id"]:
                raise ValueError(
                    f"Subject ID mismatch for {proposal['subject_code']}."
                )
            if subject.name != proposal["subject_name"]:
                raise ValueError(
                    f"Subject name mismatch for {proposal['subject_code']}."
                )
            updates.append((document, subject, proposal, item))
            print(
                f"VALIDATED | Document {document_id} | "
                f"{proposal['subject_code']} - {proposal['subject_name']} | "
                f"Confidence {proposal['confidence']}"
            )
        if len(updates) != EXPECTED_DOCUMENTS:
            raise ValueError("Validated update count does not equal 18.")
        if not args.apply:
            db.rollback()
            print("\nVALIDATION PASSED.")
            print("Database modified: NO")
            print("Run with --apply to commit these assignments.")
            return
        for document, subject, proposal, item in updates:
            document.subject_id = subject.id
            document.subject_classification_source = proposal["source"]
            document.subject_classification_status = "confirmed"
            document.subject_confidence = float(proposal["confidence"])
            document.subject_evidence = {
                "method": proposal["source"],
                "subject_code": proposal["subject_code"],
                "subject_name": proposal["subject_name"],
                "confidence": proposal["confidence"],
                "score": proposal.get("score"),
                "matched_terms": proposal.get("matched_terms", []),
                "preview_generated_at": preview.get("generated_at"),
                "preview_document_id": item["document_id"],
            }
        db.flush()
        for document, subject, proposal, item in updates:
            db.refresh(document)
            if (
                document.subject_id != subject.id
                or document.subject_classification_status != "confirmed"
            ):
                raise ValueError(
                    f"Post-update verification failed for document {document.id}."
                )
        db.commit()
        print("\nSUCCESS: ALL 18 DOCUMENT ASSIGNMENTS COMMITTED.")
        print("Database modified: YES")
        print("Existing question, visual, table and topic-mapping records were not targeted.")
    except Exception:
        db.rollback()
        print("\nERROR: Operation stopped. Transaction rolled back.")
        raise
    finally:
        db.close()
if __name__ == "__main__":
    main()

