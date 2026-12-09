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
db = SessionLocal()
try:
    table = db.scalar(
        select(DocumentExtractedTable).where(
            DocumentExtractedTable.document_id == 7,
            DocumentExtractedTable.processing_run_id == 10,
            DocumentExtractedTable.table_key ==
                "doc7_q10ii_family_probability",
        ).with_for_update()
    )
    if table is None or table.extracted_question_id != 624:
        raise RuntimeError("Q10(ii) table validation failed.")
    if table.review_status != "proposed":
        raise RuntimeError("Table is not in proposed review status.")
    cell = db.scalar(
        select(DocumentTableCell).where(
            DocumentTableCell.extracted_table_id == table.id,
            DocumentTableCell.row_index == 0,
            DocumentTableCell.column_index == 0,
        ).with_for_update()
    )
    if cell is None:
        raise RuntimeError("Header cell missing.")
    if cell.cell_text == "Number of girl child":
        print("Correction already applied. No changes needed.")
        raise SystemExit(0)
    if cell.cell_text != "Number of girl children":
        raise RuntimeError(f"Unexpected cell text: {cell.cell_text!r}")
    if cell.source_region_ids != [1290] or not cell.is_header:
        raise RuntimeError("Cell provenance validation failed.")
    region = db.get(DocumentRegion, 1290)
    if (
        region is None
        or region.document_id != 7
        or region.page_number != 16
        or "Number of girl child" not in region.extracted_text
    ):
        raise RuntimeError("Original source wording validation failed.")
    cell.cell_text = "Number of girl child"
    db.commit()
    db.refresh(cell)
    print("\nQ10(ii) HEADER CORRECTION COMMITTED")
    print("Table:", table.table_key)
    print("Cell ID:", cell.id)
    print("Corrected text:", cell.cell_text)
    print("Source region:", cell.source_region_ids)
    print("Table review status:", table.review_status)
except Exception:
    db.rollback()
    raise
finally:
    db.close()
