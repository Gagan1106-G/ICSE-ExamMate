import sys
import json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from app.database.connection import SessionLocal
from app.models.document_region import DocumentRegion
from app.models.document_visual_asset import DocumentVisualAsset
from app.models.extracted_question import ExtractedQuestion
DOCUMENT_ID = 7
SOURCE_RUN_ID = 7
QUESTION_RUN_ID = 10
TABLE_PAGES = [11, 12, 16]
db = SessionLocal()
def region_dict(region):
    return {
        "region_id": region.id,
        "page_number": region.page_number,
        "region_type": region.region_type,
        "source_type": region.source_type,
        "visual_asset_id": region.visual_asset_id,
        "bbox": [region.x0, region.y0, region.x1, region.y1],
        "page_size": [region.page_width, region.page_height],
        "text": region.extracted_text or "",
    }
def question_dict(q):
    return {
        "question_id": q.id,
        "question_number": q.question_number,
        "parent_question_number": q.parent_question_number,
        "question_type": q.question_type,
        "marks": q.marks,
        "text": q.question_text,
    }
def gap(a0, a1, b0, b1):
    return max(a0 - b1, b0 - a1, 0)
try:
    regions = list(db.scalars(
        select(DocumentRegion)
        .where(
            DocumentRegion.document_id == DOCUMENT_ID,
            DocumentRegion.processing_run_id == SOURCE_RUN_ID,
        )
        .order_by(DocumentRegion.page_number, DocumentRegion.id)
    ).all())
    questions = list(db.scalars(
        select(ExtractedQuestion)
        .where(
            ExtractedQuestion.document_id == DOCUMENT_ID,
            ExtractedQuestion.processing_run_id == QUESTION_RUN_ID,
        )
        .order_by(
            ExtractedQuestion.page_number,
            ExtractedQuestion.id,
        )
    ).all())
    page_questions = {}
    for q in questions:
        page_questions.setdefault(q.page_number, []).append(q)
    page_text_regions = {}
    for region in regions:
        if region.region_type == "text_block":
            page_text_regions.setdefault(region.page_number, []).append(region)
    visual_regions = [
        r for r in regions
        if r.region_type in (
            "embedded_image",
            "vector_drawing_region",
        )
    ]
    visual_reviews = []
    for visual in visual_regions:
        asset = (
            db.get(DocumentVisualAsset, visual.visual_asset_id)
            if visual.visual_asset_id is not None
            else None
        )
        nearby = []
        for text_region in page_text_regions.get(visual.page_number, []):
            x_gap = gap(
                visual.x0, visual.x1,
                text_region.x0, text_region.x1,
            )
            y_gap = gap(
                visual.y0, visual.y1,
                text_region.y0, text_region.y1,
            )
            nearby.append({
                "distance": round((x_gap ** 2 + y_gap ** 2) ** 0.5, 2),
                **region_dict(text_region),
            })
        nearby.sort(key=lambda item: item["distance"])
        visual_reviews.append({
            "visual_region": region_dict(visual),
            "page_asset": {
                "asset_id": asset.id,
                "asset_type": asset.asset_type,
                "file_path": asset.file_path,
                "width": asset.width,
                "height": asset.height,
            } if asset else None,
            "same_page_questions": [
                question_dict(q)
                for q in page_questions.get(visual.page_number, [])
            ],
            "nearest_text_regions": nearby[:6],
            "association_status": "pending_manual_review",
        })
    table_page_reviews = []
    for page_number in TABLE_PAGES:
        text_regions = page_text_regions.get(page_number, [])
        table_page_reviews.append({
            "page_number": page_number,
            "questions": [
                question_dict(q)
                for q in page_questions.get(page_number, [])
            ],
            "text_regions": [
                region_dict(r) for r in text_regions
            ],
            "status": "table_reconstruction_pending",
        })
    report = {
        "document_id": DOCUMENT_ID,
        "source_processing_run_id": SOURCE_RUN_ID,
        "question_extraction_run_id": QUESTION_RUN_ID,
        "report_version": "visual-association-review-v1",
        "visual_region_count": len(visual_reviews),
        "table_candidate_pages": TABLE_PAGES,
        "visual_candidates": visual_reviews,
        "table_page_reviews": table_page_reviews,
    }
    output = Path("scripts/document_7_visual_association_review_v1.json")
    output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print("\nVISUAL ASSOCIATION REVIEW")
    print("=" * 80)
    print("Visual regions:", len(visual_reviews))
    for item in visual_reviews:
        visual = item["visual_region"]
        print(
            f"\nPage {visual['page_number']} | "
            f"Region {visual['region_id']} | "
            f"{visual['region_type']}"
        )
        print("  Bounding box:", visual["bbox"])
        print("  Same-page questions:", [
            q["question_number"]
            for q in item["same_page_questions"]
        ])
        print("  Nearest text:")
        for text in item["nearest_text_regions"][:4]:
            print(
                f"    Region {text['region_id']} "
                f"(distance {text['distance']}): "
                f"{text['text'][:180]}"
            )
    print("\nTABLE CANDIDATE PAGE BLOCKS")
    print("=" * 80)
    for page in table_page_reviews:
        print(f"\nPAGE {page['page_number']}")
        print("Questions:", [
            q["question_number"] for q in page["questions"]
        ])
        for region in page["text_regions"]:
            print(
                f"  Region {region['region_id']} "
                f"bbox={region['bbox']}: "
                f"{region['text']}"
            )
    print("\nJSON report:", output.resolve())
    print("Database unchanged.")
finally:
    db.close()
