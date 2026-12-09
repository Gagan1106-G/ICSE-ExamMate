import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app.models.document
import app.models.document_processing_run
import app.models.document_region
import app.models.document_visual_asset
import app.models.extracted_question
from app.database.connection import Base
required = [
    "documents",
    "document_processing_runs",
    "document_regions",
    "document_visual_assets",
    "extracted_questions",
    "document_visual_crops",
    "document_question_visuals",
    "document_extracted_tables",
    "document_table_cells",
]
print("MODEL METADATA REGISTRATION")
print("=" * 50)
for table in required:
    exists = table in Base.metadata.tables
    print(f"{table}: {'REGISTERED' if exists else 'MISSING'}")
missing = [name for name in required if name not in Base.metadata.tables]
if missing:
    raise SystemExit(f"\nMissing model registrations: {missing}")
print("\nAll required tables registered.")
