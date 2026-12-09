import sys
import re
import argparse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Register the referenced models.
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
import app.models.extracted_question
import app.models.document_visual_crop
import app.models.document_question_visual
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell
DOCUMENT_ID = 7
QUESTION_RUN_ID = 10
# Explicit mappings based on the inspected source-region text.
MAPPINGS = {}
# Q6(ii): 7 rows x 2 columns.
q6 = {
    (0, 0): [1196, 1197],
    (0, 1): [1199],
}
for row_index in range(1, 7):
    q6[(row_index, 0)] = [1198]
    q6[(row_index, 1)] = [1199]
MAPPINGS["doc7_q6ii_frequency"] = {
    "page": 11,
    "row_count": 7,
    "column_count": 2,
    "cells": q6,
}
# Q7(ii): 9 rows x 2 columns.
q7 = {
    (0, 0): [1217],
    (0, 1): [1217],
}
for row_index in range(1, 9):
    source_region_id = 1217 + row_index
    q7[(row_index, 0)] = [source_region_id]
    q7[(row_index, 1)] = [source_region_id]
MAPPINGS["doc7_q7ii_weight_distribution"] = {
    "page": 12,
    "row_count": 9,
    "column_count": 2,
    "cells": q7,
}
# Q10(ii): 2 rows x 5 columns.
q10 = {}
for column_index in range(5):
    q10[(0, column_index)] = [1290]
    q10[(1, column_index)] = [1291]
MAPPINGS["doc7_q10ii_family_probability"] = {
    "page": 16,
    "row_count": 2,
    "column_count": 5,
    "cells": q10,
}
# The proposal expands "Number of girl child" to
# "Number of girl children". This known wording difference
# is allowed for provenance validation only.
TEXT_MATCH_OVERRIDES = {
    (
        "doc7_q7ii_weight_distribution",
        0,
        0,
    ): ("weight(kg)", "weight(inkg)"),
    (
        "doc7_q10ii_family_probability",
        0,
        0,
    ): ("numberofgirlchildren", "numberofgirlchild"),
}
def normalize(value):
    value = str(value).lower()
    value = value.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", "", value)
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--commit",
        action="store_true",
        help="Persist the cell provenance updates.",
    )
    args = parser.parse_args()
    session = SessionLocal()
    try:
        print("\nDOCUMENT 7 TABLE CELL PROVENANCE REPAIR")
        print("=" * 65)
        print("Document:", DOCUMENT_ID)
        print("Question run:", QUESTION_RUN_ID)
        print("Mode:", "COMMIT" if args.commit else "DRY RUN")
        tables = session.query(DocumentExtractedTable).filter_by(
            document_id=DOCUMENT_ID,
            processing_run_id=QUESTION_RUN_ID,
        ).all()
        table_by_key = {table.table_key: table for table in tables}
        if set(table_by_key) != set(MAPPINGS):
            raise RuntimeError(
                "Unexpected table keys. "
                f"Found={sorted(table_by_key)}, "
                f"expected={sorted(MAPPINGS)}"
            )
        region_cache = {}
        total_cells = 0
        updated_cells = 0
        for table_key, spec in MAPPINGS.items():
            table = table_by_key[table_key]
            if (
                table.page_number != spec["page"]
                or table.row_count != spec["row_count"]
                or table.column_count != spec["column_count"]
            ):
                raise RuntimeError(
                    f"Table metadata mismatch: {table_key}"
                )
            cells = session.query(DocumentTableCell).filter_by(
                extracted_table_id=table.id
            ).order_by(
                DocumentTableCell.row_index,
                DocumentTableCell.column_index,
            ).all()
            expected_coordinates = {
                (r, c)
                for r in range(spec["row_count"])
                for c in range(spec["column_count"])
            }
            actual_coordinates = {
                (cell.row_index, cell.column_index)
                for cell in cells
            }
            if (
                len(cells) != len(expected_coordinates)
                or actual_coordinates != expected_coordinates
            ):
                raise RuntimeError(
                    f"Cell coordinate/count mismatch: {table_key}"
                )
            cell_map = {
                (cell.row_index, cell.column_index): cell
                for cell in cells
            }
            print(f"\nTABLE: {table_key}")
            print(f"Page: {table.page_number}")
            print(f"Cells: {len(cells)}")
            for coordinate, source_ids in sorted(
                spec["cells"].items()
            ):
                cell = cell_map[coordinate]
                desired = list(source_ids)
                if not desired:
                    raise RuntimeError(
                        f"Empty provenance mapping: "
                        f"{table_key} {coordinate}"
                    )
                # Do not overwrite an existing different mapping.
                existing = list(cell.source_region_ids or [])
                if existing and existing != desired:
                    raise RuntimeError(
                        f"Conflicting existing provenance: "
                        f"{table_key} {coordinate}: {existing}"
                    )
                source_text_parts = []
                for region_id in desired:
                    region = region_cache.get(region_id)
                    if region is None:
                        region = session.get(
                            DocumentRegion,
                            region_id,
                        )
                        region_cache[region_id] = region
                    if region is None:
                        raise RuntimeError(
                            f"Source region not found: {region_id}"
                        )
                    if (
                        region.document_id != DOCUMENT_ID
                        or region.page_number != table.page_number
                    ):
                        raise RuntimeError(
                            f"Source region document/page mismatch: "
                            f"{region_id}"
                        )
                    source_text_parts.append(
                        region.extracted_text or ""
                    )
                source_text = normalize(
                    " ".join(source_text_parts)
                )
                cell_text = normalize(cell.cell_text)
                override = TEXT_MATCH_OVERRIDES.get(
                    (table_key, coordinate[0], coordinate[1])
                )
                if override:
                    expected_text, source_variant = override
                    if (
                        cell_text != expected_text
                        or source_variant not in source_text
                    ):
                        raise RuntimeError(
                            f"Known wording variation check failed: "
                            f"{table_key} {coordinate}"
                        )
                elif cell_text not in source_text:
                    raise RuntimeError(
                        f"Cell text not found in mapped source region(s): "
                        f"{table_key} {coordinate}; "
                        f"cell={cell.cell_text!r}; "
                        f"regions={desired}"
                    )
                if existing != desired:
                    cell.source_region_ids = desired
                    updated_cells += 1
                total_cells += 1
                print(
                    f"  row={coordinate[0]}, col={coordinate[1]}: "
                    f"{cell.cell_text!r} <- {desired}"
                )
        if total_cells != 42:
            raise RuntimeError(
                f"Expected 42 cells, inspected {total_cells}"
            )
        if args.commit:
            session.commit()
            print("\nPROVENANCE COMMITTED.")
        else:
            session.rollback()
            print("\nDRY RUN PASSED. No records changed.")
        print("Cells inspected:", total_cells)
        print("Cells requiring updates:", updated_cells)
        print("Unique source text regions:", len(region_cache))
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
if __name__ == "__main__":
    main()

