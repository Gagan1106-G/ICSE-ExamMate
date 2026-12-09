import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_region
import app.models.extracted_question
import app.models.document_extracted_table
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell
session = SessionLocal()
try:
    table = session.scalar(
        select(DocumentExtractedTable).where(
            DocumentExtractedTable.document_id == 7,
            DocumentExtractedTable.processing_run_id == 10,
            DocumentExtractedTable.table_key ==
                "doc7_q10ii_family_probability",
        )
    )
    if table is None:
        raise RuntimeError("Q10(ii) table not found.")
    if (
        table.page_number != 16
        or table.extracted_question_id != 624
        or 1290 not in table.source_region_ids
    ):
        raise RuntimeError("Table source metadata mismatch.")
    cell = session.scalar(
        select(DocumentTableCell).where(
            DocumentTableCell.extracted_table_id == table.id,
            DocumentTableCell.row_index == 0,
            DocumentTableCell.column_index == 0,
        )
    )
    if cell is None:
        raise RuntimeError("Header cell not found.")
    if cell.cell_text != "Number of girl children":
        raise RuntimeError(
            f"Unexpected current cell text: {cell.cell_text!r}"
        )
    if cell.source_region_ids != [1290] or not cell.is_header:
        raise RuntimeError("Cell provenance/header validation failed.")
    region = session.get(DocumentRegion, 1290)
    if region is None:
        raise RuntimeError("Source text region 1290 not found.")
    if "Number of girl child" not in region.extracted_text:
        raise RuntimeError("Original wording was not verified.")
    print("\nQ10(ii) HEADER CORRECTION")
    print("=" * 55)
    print("Table:", table.table_key)
    print("Cell ID:", cell.id)
    print("Current:", cell.cell_text)
    print("Corrected: Number of girl child")
    print("Source region:", cell.source_region_ids)
    print("Review status:", table.review_status)
    print("\nDRY RUN PASSED. No database changes made.")
finally:
    session.rollback()
    session.close()
