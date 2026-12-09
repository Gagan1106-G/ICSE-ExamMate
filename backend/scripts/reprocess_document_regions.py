import sys
from pathlib import Path
from collections import Counter, defaultdict
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.database.connection import SessionLocal
from app.models.document import Document
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.document_region import DocumentRegion
from app.services.document_region_extractor import extract_page_regions
document_id = int(sys.argv[1]) if len(sys.argv) > 1 else 5
db = SessionLocal()
try:
    doc = db.get(Document, document_id)
    if doc is None:
        raise SystemExit(f"Document {document_id} not found")
    pdf_path = Path(doc.storage_path)
    if not pdf_path.exists():
        raise SystemExit(f"PDF file not found: {pdf_path}")
    print(f"Reprocessing visual regions: {doc.original_filename}")
    extracted = extract_page_regions(pdf_path)
    vector_regions = [
        item for item in extracted
        if item["region_type"] == "vector_drawing_region"
    ]
    # Replace only this document's previously generated vector regions.
    db.query(DocumentRegion).filter(
        DocumentRegion.document_id == document_id,
        DocumentRegion.region_type == "vector_drawing_region"
    ).delete(synchronize_session=False)
    assets = db.query(DocumentVisualAsset).filter(
        DocumentVisualAsset.document_id == document_id
    ).all()
    asset_by_page = {asset.page_number: asset.id for asset in assets}
    for item in vector_regions:
        x0, y0, x1, y1 = item["bbox"]
        db.add(DocumentRegion(
            document_id=document_id,
            visual_asset_id=asset_by_page.get(item["page_number"]),
            page_number=item["page_number"],
            region_type=item["region_type"],
            source_type=item["source_type"],
            x0=x0,
            y0=y0,
            x1=x1,
            y1=y1,
            page_width=item["page_width"],
            page_height=item["page_height"],
            extracted_text=""
        ))
    db.commit()
    print("\nVECTOR REGION REPROCESSING COMPLETE")
    print("New vector regions:", len(vector_regions))
    counts = Counter(item["page_number"] for item in vector_regions)
    for page_number in range(1, doc.page_count + 1):
        print(f"Page {page_number}: {counts[page_number]} vector regions")
    print("\nExisting text and embedded-image regions were preserved.")
except Exception:
    db.rollback()
    raise
finally:
    db.close()
