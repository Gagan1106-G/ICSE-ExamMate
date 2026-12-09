import sys
import re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
# Register referenced models.
import app.models.student
import app.models.document
import app.models.document_processing_run
import app.models.document_visual_asset
import app.models.document_region
import app.models.extracted_question
import app.models.document_visual_crop
import app.models.document_question_visual
import app.models.document_extracted_table
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
from app.models.document_extracted_table import DocumentExtractedTable
from app.models.document_table_cell import DocumentTableCell
EXPECTED = {
    "doc7_q6ii_frequency": {
        "rows": 7, "cols": 2,
        "cells": {
            (0, 0): [1196, 1197],
            (0, 1): [1199],
            **{
                (r, 0): [1198] for r in range(1, 7)
            },
            **{
                (r, 1): [1199] for r in range(1, 7)
            },
        },
    },
    "doc7_q7ii_weight_distribution": {
        "rows": 9, "cols": 2,
        "cells": {
            (0, 0): [1217],
            (0, 1): [1217],
            **{
                (r, 0): [1217 + r] for r in range(1, 9)
            },
            **{
                (r, 1): [1217 + r] for r in range(1, 9)
            },
        },
    },
    "doc7_q10ii_family_probability": {
        "rows": 2, "cols": 5,
        "cells": {
            **{
                (0, c): [1290] for c in range(5)
            },
            **{
                (1, c): [1291] for c in range(5)
            },
        },
    },
}
OVERRIDES = {
    ("doc7_q7ii_weight_distribution", 0, 0):
        ("weight(kg)", "weight(inkg)"),

}
def normalize(value):
    value = str(value).lower()
    value = value.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", "", value)
errors = []
total_cells = 0
total_traced = 0
all_source_regions = set()
session = SessionLocal()
try:
    print("\nDOCUMENT 7 TABLE CELL PROVENANCE AUDIT")
    print("=" * 65)
    tables = session.query(DocumentExtractedTable).filter_by(
        document_id=7,
        processing_run_id=10,
    ).all()
    table_map = {t.table_key: t for t in tables}
    if set(table_map) != set(EXPECTED):
        errors.append(
            f"Unexpected table keys: {sorted(table_map)}"
        )
    for key, spec in EXPECTED.items():
        table = table_map.get(key)
        if table is None:
            errors.append(f"Missing table: {key}")
            continue
        print(f"\nTABLE: {key}")
        if (
            table.row_count != spec["rows"]
            or table.column_count != spec["cols"]
        ):
            errors.append(f"Table dimensions mismatch: {key}")
        cells = session.query(DocumentTableCell).filter_by(
            extracted_table_id=table.id
        ).all()
        cell_map = {
            (c.row_index, c.column_index): c
            for c in cells
        }
        if len(cells) != spec["rows"] * spec["cols"]:
            errors.append(f"Incorrect cell count: {key}")
        if set(cell_map) != set(spec["cells"]):
            errors.append(f"Incorrect cell coordinates: {key}")
        table_regions = set(table.source_region_ids or [])
        table_cell_regions = set()
        for coordinate, expected_ids in spec["cells"].items():
            cell = cell_map.get(coordinate)
            if cell is None:
                continue
            total_cells += 1
            actual_ids = list(cell.source_region_ids or [])
            if actual_ids != expected_ids:
                errors.append(
                    f"{key} {coordinate}: expected regions "
                    f"{expected_ids}, found {actual_ids}"
                )
                continue
            if not actual_ids:
                errors.append(
                    f"{key} {coordinate}: missing provenance"
                )
                continue
            total_traced += 1
            table_cell_regions.update(actual_ids)
            all_source_regions.update(actual_ids)
            source_parts = []
            for region_id in actual_ids:
                if region_id not in table_regions:
                    errors.append(
                        f"{key} {coordinate}: region {region_id} "
                        "not present in table-level provenance"
                    )
                    continue
                region = session.get(DocumentRegion, region_id)
                if (
                    region is None
                    or region.document_id != 7
                    or region.page_number != table.page_number
                ):
                    errors.append(
                        f"{key} {coordinate}: invalid source region "
                        f"{region_id}"
                    )
                    continue
                source_parts.append(region.extracted_text or "")
            source_text = normalize(" ".join(source_parts))
            cell_text = normalize(cell.cell_text)
            override = OVERRIDES.get(
                (key, coordinate[0], coordinate[1])
            )
            if override:
                expected_text, source_variant = override
                valid = (
                    cell_text == expected_text
                    and source_variant in source_text
                )
            else:
                valid = cell_text in source_text
            if not valid:
                errors.append(
                    f"{key} {coordinate}: source-text validation failed"
                )
        print("Cells:", len(cells))
        print("Mapped cells:", sum(
            bool(c.source_region_ids) for c in cells
        ))
        print("Distinct cell source regions:", len(table_cell_regions))
    print("\n" + "=" * 65)
    print("Total cells:", total_cells)
    print("Cells with provenance:", total_traced)
    print("Unique source text regions:", len(all_source_regions))
    if total_cells != 42:
        errors.append(f"Expected 42 cells; found {total_cells}")
    if total_traced != 42:
        errors.append(f"Expected 42 traced cells; found {total_traced}")
    if len(all_source_regions) != 15:
        errors.append(
            f"Expected 15 unique source regions; "
            f"found {len(all_source_regions)}"
        )
    if errors:
        print("\nAUDIT FAILED:")
        for error in errors:
            print(" -", error)
        raise SystemExit(1)
    print("\nPROVENANCE AUDIT PASSED.")
    print("All 42 cells have verified source-region mappings.")
finally:
    session.close()

