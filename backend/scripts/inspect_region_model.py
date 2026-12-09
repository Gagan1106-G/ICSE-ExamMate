import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.models.document_region import DocumentRegion
print("DOCUMENT REGION MODEL COLUMNS")
for column in DocumentRegion.__table__.columns:
    print(f"{column.name} : {column.type}")
