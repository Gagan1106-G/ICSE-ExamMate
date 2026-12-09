import sys
import json
import argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database.connection import engine
# Register all existing models referenced by foreign keys.
import app.models.document
import app.models.document_processing_run
import app.models.document_region
import app.models.document_visual_asset
import app.models.extracted_question
from app.models.document_visual_crop import DocumentVisualCrop
from app.models.document_question_visual import DocumentQuestionVisual
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell
BASE = Path(__file__).resolve().parents[1]
PROPOSAL_PATH = BASE / "scripts" / "document_7_visual_table_proposal_v2.json"
DOCUMENT_ID = 7
SOURCE_RUN_ID = 7
QUESTION_RUN_ID = 10
CROP_VERSION = "crop-v1"
# Region 1174 is an annotation component, not an independent crop.
NO_CROP_REGIONS = {1174}
TABLE_TYPES = {
    "doc7_q6ii_frequency": "frequency_distribution",
    "doc7_q7ii_weight_distribution": "weight_distribution",
    "doc7_q10ii_family_probability": "probability_distribution",
}
def load_proposal():
    with PROPOSAL_PATH.open("r", encoding="utf-8-sig") as f:
        data = json.load(f)
    assert data["document_id"] == DOCUMENT_ID
    assert data["source_processing_run_id"] == SOURCE_RUN_ID
    assert data["question_extraction_run_id"] == QUESTION_RUN_ID
    assert not data.get("errors"), data.get("errors")
    return data
def validate_database_references(session, data):
    errors = []
    run = session.execute(text("""
        SELECT id, document_id, status, config_json
        FROM document_processing_runs
        WHERE id = :id
    """), {"id": SOURCE_RUN_ID}).mappings().first()
    if not run or run["document_id"] != DOCUMENT_ID:
        errors.append("Source processing run 7 is missing or belongs to another document.")
    question_run = session.execute(text("""
        SELECT id, document_id, status, config_json
        FROM document_processing_runs
        WHERE id = :id
    """), {"id": QUESTION_RUN_ID}).mappings().first()
    if not question_run or question_run["document_id"] != DOCUMENT_ID:
        errors.append("Question extraction run 10 is missing or belongs to another document.")
    if run and run["status"] != "succeeded":
        errors.append("Source processing run 7 is not succeeded.")
    if question_run and question_run["status"] != "succeeded":
        errors.append("Question extraction run 10 is not succeeded.")
    for item in data["associations"]:
        region = session.execute(text("""
            SELECT id, document_id, visual_asset_id, page_number
            FROM document_regions
            WHERE id = :id
        """), {"id": item["region_id"]}).mappings().first()
        question = session.execute(text("""
            SELECT id, document_id, processing_run_id,
                   page_number, question_number
            FROM extracted_questions
            WHERE id = :id
        """), {"id": item["question_id"]}).mappings().first()
        asset = session.execute(text("""
            SELECT id, document_id, page_number
            FROM document_visual_assets
            WHERE id = :id
        """), {"id": item["visual_asset_id"]}).mappings().first()
        if not region or region["document_id"] != DOCUMENT_ID:
            errors.append(f"Invalid source region {item['region_id']}.")
        elif (
            region["page_number"] != item["page_number"]
            or region["visual_asset_id"] != item["visual_asset_id"]
        ):
            errors.append(f"Region metadata mismatch: {item['region_id']}.")
        if not question or (
            question["document_id"] != DOCUMENT_ID
            or question["processing_run_id"] != QUESTION_RUN_ID
            or question["page_number"] != item["page_number"]
            or question["question_number"] != item["question_number"]
        ):
            errors.append(f"Question mapping mismatch: {item['question_number']}.")
        if not asset or (
            asset["document_id"] != DOCUMENT_ID
            or asset["page_number"] != item["page_number"]
        ):
            errors.append(f"Visual asset mismatch: {item['visual_asset_id']}.")
        if item["region_id"] not in NO_CROP_REGIONS:
            path = Path(item["crop_path"])
            if not path.is_file():
                errors.append(f"Missing crop file: {path}")
    for table in data["tables"]:
        question = session.execute(text("""
            SELECT id, document_id, processing_run_id,
                   page_number, question_number
            FROM extracted_questions
            WHERE id = :id
        """), {"id": table["question_id"]}).mappings().first()
        if not question or (
            question["document_id"] != DOCUMENT_ID
            or question["processing_run_id"] != QUESTION_RUN_ID
            or question["page_number"] != table["page_number"]
            or question["question_number"] != table["question_number"]
        ):
            errors.append(f"Table question mapping mismatch: {table['table_id']}.")
        if table["table_id"] not in TABLE_TYPES:
            errors.append(f"Unknown table type: {table['table_id']}.")
        if not table["columns"]:
            errors.append(f"Table has no columns: {table['table_id']}.")
        if any(len(row) != len(table["columns"]) for row in table["rows"]):
            errors.append(f"Inconsistent row width: {table['table_id']}.")
        for region_id in table["source_region_ids"]:
            region = session.execute(text("""
                SELECT id, document_id, page_number
                FROM document_regions
                WHERE id = :id
            """), {"id": region_id}).mappings().first()
            if not region or (
                region["document_id"] != DOCUMENT_ID
                or region["page_number"] != table["page_number"]
            ):
                errors.append(
                    f"Invalid table source region {region_id} "
                    f"for {table['table_id']}."
                )
    if errors:
        raise RuntimeError(
            "Pre-import validation failed:\n- " + "\n- ".join(errors)
        )
def expected_counts(data):
    crop_count = sum(
        1 for item in data["associations"]
        if item["region_id"] not in NO_CROP_REGIONS
    )
    association_count = len(data["associations"])
    table_count = len(data["tables"])
    cell_count = sum(
        len(table["columns"]) * (len(table["rows"]) + 1)
        for table in data["tables"]
    )
    return crop_count, association_count, table_count, cell_count
def check_existing_data(session, data):
    expected = expected_counts(data)
    crop_count = session.query(DocumentVisualCrop).filter_by(
        document_id=DOCUMENT_ID,
        processing_run_id=SOURCE_RUN_ID,
        crop_version=CROP_VERSION,
    ).count()
    association_count = session.query(DocumentQuestionVisual).filter_by(
        document_id=DOCUMENT_ID,
        processing_run_id=QUESTION_RUN_ID,
    ).count()
    table_count = session.query(DocumentExtractedTable).filter_by(
        document_id=DOCUMENT_ID,
        processing_run_id=QUESTION_RUN_ID,
    ).count()
    cell_count = session.query(DocumentTableCell).join(
        DocumentExtractedTable,
        DocumentTableCell.extracted_table_id == DocumentExtractedTable.id,
    ).filter(
        DocumentExtractedTable.document_id == DOCUMENT_ID,
        DocumentExtractedTable.processing_run_id == QUESTION_RUN_ID,
    ).count()
    actual = (crop_count, association_count, table_count, cell_count)
    if actual == (0, 0, 0, 0):
        return "empty"
    if actual != expected:
        raise RuntimeError(
            "Partial or conflicting import already exists. "
            f"Expected counts {expected}; found {actual}. "
            "No records were changed. Inspect the existing rows before proceeding."
        )
    # Verify keys and important values before treating a repeat run as complete.
    existing_crops = {
        row.source_region_id: row
        for row in session.query(DocumentVisualCrop).filter_by(
            document_id=DOCUMENT_ID,
            processing_run_id=SOURCE_RUN_ID,
            crop_version=CROP_VERSION,
        ).all()
    }
    for item in data["associations"]:
        region_id = item["region_id"]
        if region_id in NO_CROP_REGIONS:
            continue
        crop = existing_crops.get(region_id)
        if not crop:
            raise RuntimeError(f"Existing crop missing for region {region_id}.")
        if (
            crop.page_number != item["page_number"]
            or crop.width != item["crop_width"]
            or crop.height != item["crop_height"]
            or Path(crop.file_path) != Path(item["crop_path"])
        ):
            raise RuntimeError(f"Existing crop conflicts for region {region_id}.")
    existing_associations = {
        (row.extracted_question_id, row.source_region_id): row
        for row in session.query(DocumentQuestionVisual).filter_by(
            document_id=DOCUMENT_ID,
            processing_run_id=QUESTION_RUN_ID,
        ).all()
    }
    if len(existing_associations) != len(data["associations"]):
        raise RuntimeError("Existing association keys are incomplete or duplicated.")
    for item in data["associations"]:
        row = existing_associations.get(
            (item["question_id"], item["region_id"])
        )
        expected_role = (
            "graph_annotation"
            if item["region_id"] in NO_CROP_REGIONS
            else item["role"]
        )
        if not row or row.role != expected_role:
            raise RuntimeError(
                f"Existing association conflicts for region {item['region_id']}."
            )
    existing_tables = {
        row.table_key: row
        for row in session.query(DocumentExtractedTable).filter_by(
            document_id=DOCUMENT_ID,
            processing_run_id=QUESTION_RUN_ID,
        ).all()
    }
    for item in data["tables"]:
        table = existing_tables.get(item["table_id"])
        if not table:
            raise RuntimeError(f"Existing table missing: {item['table_id']}.")
        if (
            table.extracted_question_id != item["question_id"]
            or table.row_count != len(item["rows"]) + 1
            or table.column_count != len(item["columns"])
        ):
            raise RuntimeError(f"Existing table conflicts: {item['table_id']}.")
    return "complete"
def build_import(session, data):
    crop_by_region = {}
    # 1. Create crops first, so associations can reference their IDs.
    for item in data["associations"]:
        if item["region_id"] in NO_CROP_REGIONS:
            continue
        crop = DocumentVisualCrop(
            document_id=DOCUMENT_ID,
            processing_run_id=SOURCE_RUN_ID,
            source_region_id=item["region_id"],
            source_visual_asset_id=item["visual_asset_id"],
            page_number=item["page_number"],
            crop_type=item["role"],
            crop_bbox_json=item["source_bbox"],
            file_path=str(Path(item["crop_path"]).resolve()),
            mime_type="image/png",
            width=item["crop_width"],
            height=item["crop_height"],
            crop_version=CROP_VERSION,
            review_status="proposed",
        )
        session.add(crop)
        session.flush()
        crop_by_region[item["region_id"]] = crop
    # 2. Create question-to-visual associations.
    for item in data["associations"]:
        is_annotation = item["region_id"] in NO_CROP_REGIONS
        association = DocumentQuestionVisual(
            document_id=DOCUMENT_ID,
            processing_run_id=QUESTION_RUN_ID,
            extracted_question_id=item["question_id"],
            source_region_id=item["region_id"],
            visual_crop_id=(
                None if is_annotation
                else crop_by_region[item["region_id"]].id
            ),
            page_number=item["page_number"],
            role="graph_annotation" if is_annotation else item["role"],
            association_method="proposal_import",
            confidence=None,
            review_status="proposed",
        )
        session.add(association)
    # 3. Create structured tables and their cells.
    for item in data["tables"]:
        columns = item["columns"]
        rows = item["rows"]
        table = DocumentExtractedTable(
            document_id=DOCUMENT_ID,
            processing_run_id=QUESTION_RUN_ID,
            extracted_question_id=item["question_id"],
            page_number=item["page_number"],
            table_key=item["table_id"],
            table_type=TABLE_TYPES[item["table_id"]],
            title=item.get("context"),
            row_count=len(rows) + 1,
            column_count=len(columns),
            source_region_ids=item["source_region_ids"],
            confidence=None,
            review_status="proposed",
        )
        session.add(table)
        session.flush()
        # Header cells occupy row zero.
        for column_index, cell_text in enumerate(columns):
            session.add(DocumentTableCell(
                extracted_table_id=table.id,
                row_index=0,
                column_index=column_index,
                cell_text=str(cell_text),
                is_header=True,
                source_region_ids=[],
                confidence=None,
            ))
        # Data rows begin at row one.
        for row_index, values in enumerate(rows, start=1):
            for column_index, cell_text in enumerate(values):
                session.add(DocumentTableCell(
                    extracted_table_id=table.id,
                    row_index=row_index,
                    column_index=column_index,
                    cell_text=str(cell_text),
                    is_header=False,
                    source_region_ids=[],
                    confidence=None,
                ))
    session.flush()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Actually insert records. Without this flag, only dry-run.",
    )
    args = parser.parse_args()
    data = load_proposal()
    expected = expected_counts(data)
    print("\nDOCUMENT 7 VISUAL/TABLE IMPORT")
    print("=" * 55)
    print("Proposal:", PROPOSAL_PATH)
    print("Source processing run:", SOURCE_RUN_ID)
    print("Question extraction run:", QUESTION_RUN_ID)
    print("Expected visual crops:", expected[0])
    print("Expected question associations:", expected[1])
    print("Expected structured tables:", expected[2])
    print("Expected table cells:", expected[3])
    print("Annotation regions without crops:", sorted(NO_CROP_REGIONS))
    with Session(engine) as session:
        with session.begin():
            validate_database_references(session, data)
            state = check_existing_data(session, data)
            if state == "complete":
                print("\nIMPORT ALREADY EXISTS AND KEY CHECKS PASSED.")
                print("No changes made.")
                return
            if not args.commit:
                print("\nDRY RUN PASSED.")
                print("All source references, question mappings, and files are valid.")
                print("No database records were inserted.")
                print("\nTo commit, run:")
                print("python .\\scripts\\import_document_7_visual_tables.py --commit")
                return
            build_import(session, data)
            # Verify the inserted totals inside the same transaction.
            actual = (
                session.query(DocumentVisualCrop).filter_by(
                    document_id=DOCUMENT_ID,
                    processing_run_id=SOURCE_RUN_ID,
                    crop_version=CROP_VERSION,
                ).count(),
                session.query(DocumentQuestionVisual).filter_by(
                    document_id=DOCUMENT_ID,
                    processing_run_id=QUESTION_RUN_ID,
                ).count(),
                session.query(DocumentExtractedTable).filter_by(
                    document_id=DOCUMENT_ID,
                    processing_run_id=QUESTION_RUN_ID,
                ).count(),
                session.query(DocumentTableCell).join(
                    DocumentExtractedTable,
                    DocumentTableCell.extracted_table_id
                    == DocumentExtractedTable.id,
                ).filter(
                    DocumentExtractedTable.document_id == DOCUMENT_ID,
                    DocumentExtractedTable.processing_run_id == QUESTION_RUN_ID,
                ).count(),
            )
            if actual != expected:
                raise RuntimeError(
                    f"Post-insert count mismatch. Expected {expected}, got {actual}."
                )
            print("\nINSERTED AND VERIFIED INSIDE TRANSACTION:")
            print("Visual crops:", actual[0])
            print("Question associations:", actual[1])
            print("Structured tables:", actual[2])
            print("Table cells:", actual[3])
    print("\nTRANSACTION COMMITTED SUCCESSFULLY.")
if __name__ == "__main__":
    main()


