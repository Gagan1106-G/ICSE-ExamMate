import sys
import json
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.database.connection import SessionLocal
from app.models.extracted_question import ExtractedQuestion
from app.models.document_region import DocumentRegion
from app.models.document_visual_asset import DocumentVisualAsset
SOURCE = ROOT / "scripts" / "question_extraction_v28_audit.json"
OUTPUT = ROOT / "scripts" / "question_extraction_v210_migration_preview.json"
data = json.loads(SOURCE.read_text(encoding="utf-8"))
questions = data["questions"]
visuals = data["visual_asset_audit"]
db = SessionLocal()
try:
    original_count = (
        db.query(ExtractedQuestion)
        .filter(ExtractedQuestion.document_id == 5)
        .count()
    )
    regions = {
        r.id: r
        for r in db.query(DocumentRegion)
        .filter(DocumentRegion.document_id == 5).all()
    }
    assets = {
        a.id: a
        for a in db.query(DocumentVisualAsset)
        .filter(DocumentVisualAsset.document_id == 5).all()
    }
    errors = []
    question_numbers = [q["question_number"] for q in questions]
    if len(questions) != 75:
        errors.append("Expected exactly 75 questions")
    duplicates = [
        n for n, count in Counter(question_numbers).items()
        if count > 1
    ]
    if duplicates:
        errors.append(f"Duplicate question numbers: {duplicates}")
    question_set = set(question_numbers)
    for q in questions:
        if not q.get("question_number"):
            errors.append("Question with missing number")
        if not q.get("page_number"):
            errors.append(f"Missing page: {q.get('question_number')}")
        if not q.get("question_text", "").strip():
            errors.append(f"Missing text: {q.get('question_number')}")
        table = q.get("table_data")
        if table:
            source = table.get("source", {})
            rid = source.get("visual_region_id")
            region = regions.get(rid)
            if not region:
                errors.append(
                    f"Missing table source region {rid} for {q['question_number']}"
                )
            elif region.page_number != source.get("page_number"):
                errors.append(
                    f"Table page mismatch for {q['question_number']}"
                )
    matched = 0
    unmatched = 0
    for v in visuals:
        rid = v["region_id"]
        region = regions.get(rid)
        asset = assets.get(v["asset_id"])
        if not region:
            errors.append(f"Missing visual region {rid}")
            continue
        if not asset:
            errors.append(f"Missing visual asset {v['asset_id']}")
            continue
        if region.visual_asset_id != asset.id:
            errors.append(f"Region/asset mismatch for region {rid}")
        if region.page_number != v["page_number"]:
            errors.append(f"Visual page mismatch for region {rid}")
        if v["question_number"] is None:
            unmatched += 1
            if v["review_status"] != "unmatched_pending_review":
                errors.append(f"Unexpected unmatched status for {rid}")
        else:
            matched += 1
            if v["question_number"] not in question_set:
                errors.append(
                    f"Visual {rid} points to missing question "
                    f"{v['question_number']}"
                )
    if original_count != 119:
        errors.append(
            f"Original record count changed: {original_count}"
        )
    preview = {
        "version": "V2.10",
        "document_id": 5,
        "operation": "preview_only",
        "database_modified": False,
        "original_records_preserved": original_count,
        "proposed_question_count": len(questions),
        "table_count": sum(
            bool(q.get("table_data")) for q in questions
        ),
        "matched_visual_count": matched,
        "unmatched_visual_count": unmatched,
        "database_region_count": len(regions),
        "database_visual_asset_count": len(assets),
        "validation_errors": errors,
        "migration_allowed": len(errors) == 0
    }
    OUTPUT.write_text(
        json.dumps(preview, indent=2),
        encoding="utf-8"
    )
    print("V2.10 MIGRATION PREVIEW")
    print("=" * 60)
    print(json.dumps(preview, indent=2))
    print("\nSaved:", OUTPUT)
finally:
    db.close()
