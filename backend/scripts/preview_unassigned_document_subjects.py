from datetime import datetime, timezone
from pathlib import Path
import json
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document import Document
from app.services.subject_inference import (
    load_syllabus_profiles,
    load_document_texts,
    infer_subject_candidates,
)
def main():
    db = SessionLocal()
    try:
        documents = list(
            db.scalars(
                select(Document)
                .where(
                    Document.subject_id.is_(None),
                    Document.status == "processed",
                )
                .order_by(Document.id)
            ).all()
        )
        profiles = load_syllabus_profiles(db)
        extracted_texts = load_document_texts(db, documents)
        results = []
        for document in documents:
            extracted_text = extracted_texts.get(document.id, "")
            candidates = infer_subject_candidates(
                document,
                extracted_text,
                profiles,
            )
            ranked = sorted(
                candidates.values(),
                key=lambda item: float(item.get("score", 0)),
                reverse=True,
            )
            best = ranked[0] if ranked else None
            runner_up = ranked[1] if len(ranked) > 1 else None
            clear_margin = (
                best is not None
                and (
                    runner_up is None
                    or float(best.get("confidence", 0))
                    - float(runner_up.get("confidence", 0)) >= 0.08
                )
            )
            confidence = (
                float(best.get("confidence", 0))
                if best else None
            )
            if best and confidence >= 0.62 and clear_margin:
                decision = "proposed"
            elif ranked:
                decision = "needs_review"
            else:
                decision = "no_evidence"
            results.append({
                "document_id": document.id,
                "filename": document.original_filename,
                "current_subject_id": document.subject_id,
                "current_classification_source": document.subject_classification_source,
                "current_classification_status": document.subject_classification_status,
                "document_status": document.status,
                "page_count": document.page_count,
                "active_processing_run_id": document.active_processing_run_id,
                "extracted_text_characters": len(extracted_text),
                "decision": decision,
                "proposed_subject": (
                    {
                        "subject_id": int(best["subject_id"]),
                        "subject_code": best.get("subject_code"),
                        "subject_name": best.get("subject_name"),
                        "confidence": confidence,
                        "score": float(best.get("score", 0)),
                        "source": best.get("source"),
                        "matched_terms": list(best.get("matched_terms") or []),
                    }
                    if decision == "proposed" else None
                ),
                "top_candidates": [
                    {
                        "subject_id": int(item["subject_id"]),
                        "subject_code": item.get("subject_code"),
                        "subject_name": item.get("subject_name"),
                        "confidence": float(item.get("confidence", 0)),
                        "score": float(item.get("score", 0)),
                        "source": item.get("source"),
                        "matched_terms": list(item.get("matched_terms") or []),
                    }
                    for item in ranked[:3]
                ],
                "runner_up_confidence": (
                    float(runner_up.get("confidence", 0))
                    if runner_up else None
                ),
                "clear_margin": clear_margin,
            })
        summary = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "mode": "READ_ONLY_PREVIEW",
            "database_modified": False,
            "documents_checked": len(results),
            "proposed": sum(r["decision"] == "proposed" for r in results),
            "needs_review": sum(r["decision"] == "needs_review" for r in results),
            "no_evidence": sum(r["decision"] == "no_evidence" for r in results),
            "documents_without_extracted_text": sum(
                r["extracted_text_characters"] == 0 for r in results
            ),
            "results": results,
        }
        output_path = (
            Path(__file__).resolve().parent
            / "unassigned_subject_classification_preview.json"
        )
        output_path.write_text(
            json.dumps(summary, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        print("\nUNASSIGNED DOCUMENT SUBJECT CLASSIFICATION PREVIEW")
        print("=" * 58)
        print("MODE: READ ONLY")
        print("DATABASE MODIFIED: NO")
        print(f"Documents checked: {summary['documents_checked']}")
        print(f"Proposed: {summary['proposed']}")
        print(f"Needs review: {summary['needs_review']}")
        print(f"No evidence: {summary['no_evidence']}")
        print(
            "Without extracted text: "
            f"{summary['documents_without_extracted_text']}"
        )
        print("\nDOCUMENT RESULTS")
        print("-" * 58)
        for item in results:
            proposal = item["proposed_subject"]
            if proposal:
                subject = (
                    f"{proposal['subject_code']} - "
                    f"{proposal['subject_name']}"
                )
                confidence_text = f"{proposal['confidence']:.2f}"
            else:
                subject = "No confirmed proposal"
                confidence_text = "-"
            print(
                f"\nID {item['document_id']} | "
                f"{item['filename']}"
            )
            print(f"Decision: {item['decision']}")
            print(f"Proposed subject: {subject}")
            print(f"Confidence: {confidence_text}")
            print(
                f"Extracted characters: "
                f"{item['extracted_text_characters']}"
            )
            for candidate in item["top_candidates"]:
                print(
                    f"  Candidate: {candidate['subject_code']} | "
                    f"{candidate['subject_name']} | "
                    f"confidence={candidate['confidence']:.2f} | "
                    f"source={candidate['source']}"
                )
        print("\n" + "=" * 58)
        print("PREVIEW COMPLETE — NO DATABASE RECORDS WERE UPDATED.")
        print(f"Report: {output_path}")
    finally:
        db.close()
if __name__ == "__main__":
    main()