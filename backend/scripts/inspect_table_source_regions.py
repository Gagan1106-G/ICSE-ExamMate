import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from app.database.connection import engine
proposal_path = Path("scripts/document_7_visual_table_proposal_v2.json")
with proposal_path.open("r", encoding="utf-8-sig") as f:
    proposal = json.load(f)
print("\nTABLE SOURCE REGION INSPECTION")
print("=" * 75)
with engine.connect() as conn:
    for table in proposal["tables"]:
        print(f"\nTABLE: {table['table_id']}")
        print(f"QUESTION: {table['question_number']}")
        print(f"PAGE: {table['page_number']}")
        print("COLUMNS:", table["columns"])
        print("ROWS:")
        for row in table["rows"]:
            print(" ", row)
        print("\nSOURCE REGIONS:")
        for region_id in table["source_region_ids"]:
            region = conn.execute(text("""
                SELECT id, page_number, region_type, source_type,
                       x0, y0, x1, y1, extracted_text
                FROM document_regions
                WHERE id = :region_id
                  AND document_id = 7
            """), {"region_id": region_id}).mappings().first()
            if region is None:
                print(f"  MISSING REGION: {region_id}")
                continue
            print(
                f"\n  REGION {region['id']} | "
                f"TYPE={region['region_type']} | "
                f"SOURCE={region['source_type']}"
            )
            print(
                f"  BBOX=({region['x0']:.1f}, {region['y0']:.1f}, "
                f"{region['x1']:.1f}, {region['y1']:.1f})"
            )
            print(f"  TEXT: {region['extracted_text']!r}")
print("\nINSPECTION COMPLETE.")
