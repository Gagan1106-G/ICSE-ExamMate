import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
BASE = Path(__file__).resolve().parents[1]
PROPOSAL = BASE / "scripts" / "document_7_visual_table_proposal_v2.json"
with PROPOSAL.open("r", encoding="utf-8-sig") as f:
    data = json.load(f)
errors = []
print("\n===== PROPOSAL IDENTITY =====")
print("Document:", data["document_id"])
print("Source processing run:", data["source_processing_run_id"])
print("Question extraction run:", data["question_extraction_run_id"])
print("Associations:", len(data["associations"]))
print("Tables:", len(data["tables"]))
with engine.connect() as conn:
    print("\n===== ASSOCIATION VALIDATION =====")
    for item in data["associations"]:
        region = conn.execute(text("""
            SELECT id, document_id, processing_run_id, visual_asset_id,
                   page_number, x0, y0, x1, y1
            FROM document_regions
            WHERE id = :id
        """), {"id": item["region_id"]}).mappings().first()
        question = conn.execute(text("""
            SELECT id, document_id, processing_run_id, page_number,
                   question_number
            FROM extracted_questions
            WHERE id = :id
        """), {"id": item["question_id"]}).mappings().first()
        asset = conn.execute(text("""
            SELECT id, document_id, processing_run_id, page_number, file_path
            FROM document_visual_assets
            WHERE id = :id
        """), {"id": item["visual_asset_id"]}).mappings().first()
        crop_path = Path(item["crop_path"])
        crop_exists = crop_path.is_file()
        checks = {
            "region_exists": region is not None,
            "question_exists": question is not None,
            "asset_exists": asset is not None,
            "region_document": region and region["document_id"] == 7,
            "question_document": question and question["document_id"] == 7,
            "question_run": question and question["processing_run_id"] == 10,
            "question_number": question and question["question_number"] == item["question_number"],
            "page_match": question and question["page_number"] == item["page_number"],
            "region_page": region and region["page_number"] == item["page_number"],
            "asset_page": asset and asset["page_number"] == item["page_number"],
            "asset_match": region and region["visual_asset_id"] == item["visual_asset_id"],
            "crop_exists": crop_exists,
        }
        failed = [name for name, passed in checks.items() if not passed]
        print(
            f"Region {item['region_id']:>4} -> "
            f"{item['question_number']:<8} "
            f"crop={'YES' if crop_exists else 'NO'} "
            f"{'OK' if not failed else 'FAILED: ' + ', '.join(failed)}"
        )
        if failed:
            errors.append((item["region_id"], failed))
        if asset:
            print("       source asset:", asset["file_path"])
    print("\n===== TABLE SOURCE VALIDATION =====")
    for table in data["tables"]:
        question = conn.execute(text("""
            SELECT id, document_id, processing_run_id,
                   page_number, question_number
            FROM extracted_questions
            WHERE id = :id
        """), {"id": table["question_id"]}).mappings().first()
        valid = bool(
            question
            and question["document_id"] == 7
            and question["processing_run_id"] == 10
            and question["page_number"] == table["page_number"]
            and question["question_number"] == table["question_number"]
        )
        print(
            table["table_id"],
            "question:", table["question_number"],
            "rows:", len(table["rows"]),
            "columns:", len(table["columns"]),
            "question_match:", valid,
        )
        if not valid:
            errors.append((table["table_id"], ["question_match"]))
print("\n===== TABLE TEXT ENCODING =====")
for table in data["tables"]:
    print("\n", table["table_id"])
    for row in table["rows"][:2]:
        print([repr(cell) for cell in row])
print("\n===== RESULT =====")
if errors:
    print("VALIDATION FAILED")
    for error in errors:
        print(error)
    raise SystemExit(1)
print("ALL DATABASE REFERENCES AND CROP FILES VERIFIED")
print("READ-ONLY CHECK: DATABASE NOT MODIFIED")
