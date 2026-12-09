import sys
import json
from pathlib import Path
from copy import deepcopy
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
from app.models.document_visual_asset import DocumentVisualAsset
QUESTIONS_FILE = ROOT / "scripts" / "question_extraction_v25_document_5_preview.json"
OUTPUT_FILE = ROOT / "scripts" / "question_extraction_v26_document_5_preview.json"
# Provisional matches based on the page content and diagram review.
# Region 669 is deliberately left unmatched pending page 8 verification.
MATCHES = {
    504: "1(iii)",
    529: "1(vi)",
    584: "2(iii)",
    619: "4(iii)",
    640: "5(iii)",
    691: "7(iii)",
    763: "9(iii)"
}
UNMATCHED = [669]
questions = deepcopy(
    json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
)
question_map = {q["question_number"]: q for q in questions}
db = SessionLocal()
try:
    linked_count = 0
    pending_assets = []
    print("BUILDING V2.6 VISUAL REFERENCES")
    print("=" * 65)
    for region_id, question_number in MATCHES.items():
        question = question_map.get(question_number)
        if question is None:
            raise ValueError(
                f"Question {question_number} not found. "
                "No output has been written."
            )
        region = db.get(DocumentRegion, region_id)
        if region is None or region.document_id != 5:
            raise ValueError(f"Invalid document region: {region_id}")
        asset = db.get(DocumentVisualAsset, region.visual_asset_id)
        if asset is None:
            raise ValueError(f"Visual asset missing for region {region_id}")
        if region.page_number != asset.page_number:
            raise ValueError(f"Page mismatch for region {region_id}")
        visual_reference = {
            "visual_region_id": region.id,
            "visual_asset_id": region.visual_asset_id,
            "page_number": region.page_number,
            "region_type": region.region_type,
            "source_type": region.source_type,
            "source_file": asset.file_path,
            "match_status": "provisional_question_match"
        }
        question.setdefault("visual_assets", []).append(visual_reference)
        linked_count += 1
        print(
            f"{question_number}: region {region.id} "
            f"| page {region.page_number} "
            f"| asset {region.visual_asset_id}"
        )
    for region_id in UNMATCHED:
        region = db.get(DocumentRegion, region_id)
        if region is None or region.document_id != 5:
            raise ValueError(f"Invalid unmatched region: {region_id}")
        asset = db.get(DocumentVisualAsset, region.visual_asset_id)
        pending_assets.append({
            "visual_region_id": region.id,
            "visual_asset_id": region.visual_asset_id,
            "page_number": region.page_number,
            "region_type": region.region_type,
            "source_file": asset.file_path if asset else None,
            "match_status": "awaiting_question_match"
        })
    # Print all page 8 question records to identify region 669 correctly.
    print("\nPAGE 8 QUESTION MATCH REVIEW")
    print("=" * 65)
    page8_questions = [
        q for q in questions
        if q.get("page_number") == 8
    ]
    for q in page8_questions:
        print("\nQUESTION:", q["question_number"])
        print(q.get("question_text", ""))
    result = {
        "document_id": 5,
        "version": "2.6",
        "questions": questions,
        "unmatched_visual_assets": pending_assets
    }
    OUTPUT_FILE.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    print("\nV2.6 BUILD COMPLETE")
    print("=" * 65)
    print("Question records:", len(questions))
    print("Existing linked tables:", sum(
        1 for q in questions if q.get("table_data")
    ))
    print("Diagram references linked:", linked_count)
    print("Unmatched visual assets:", len(pending_assets))
    print("Saved:", OUTPUT_FILE)
    print("DATABASE UNCHANGED")
finally:
    db.close()
