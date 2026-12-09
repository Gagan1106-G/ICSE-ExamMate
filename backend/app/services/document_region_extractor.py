from pathlib import Path
from math import hypot
import pymupdf
MAX_REGIONS_PER_PAGE = 300
VECTOR_GAP = 14.0
def _clean_text(value):
    return " ".join((value or "").split()).strip()
def _valid_bbox(bbox, page_rect):
    try:
        rect = pymupdf.Rect(bbox) & page_rect
        if rect.is_empty or rect.is_infinite:
            return None
        if rect.width <= 0 or rect.height <= 0:
            return None
        return rect
    except Exception:
        return None
def _rect_gap(a, b):
    dx = max(a.x0 - b.x1, b.x0 - a.x1, 0)
    dy = max(a.y0 - b.y1, b.y0 - a.y1, 0)
    return hypot(dx, dy)
def _group_drawings(page):
    drawing_items = []
    for drawing in page.get_drawings():
        rect = _valid_bbox(drawing.get("rect"), page.rect)
        if rect is None:
            continue
        # Ignore tiny isolated strokes. They may still join a larger group.
        if rect.width < 1 and rect.height < 1:
            continue
        drawing_items.append({
            "rect": rect,
            "item_count": len(drawing.get("items", [])),
        })
    count = len(drawing_items)
    if not count:
        return []
    # Connected-component grouping using geometric proximity.
    parent = list(range(count))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    for i in range(count):
        for j in range(i + 1, count):
            if _rect_gap(
                drawing_items[i]["rect"],
                drawing_items[j]["rect"]
            ) <= VECTOR_GAP:
                union(i, j)
    groups = {}
    for index, item in enumerate(drawing_items):
        groups.setdefault(find(index), []).append(item)
    regions = []
    for group in groups.values():
        x0 = min(item["rect"].x0 for item in group)
        y0 = min(item["rect"].y0 for item in group)
        x1 = max(item["rect"].x1 for item in group)
        y1 = max(item["rect"].y1 for item in group)
        width = x1 - x0
        height = y1 - y0
        area = width * height
        total_items = sum(item["item_count"] for item in group)
        # Retain substantial single paths (e.g. a circle) and grouped paths.
        if width < 8 or height < 8 or area < 100:
            continue
        if len(group) == 1 and total_items < 3 and area < 200:
            continue
        regions.append({
            "region_type": "vector_drawing_region",
            "source_type": "pdf_vector_drawing",
            "bbox": (x0, y0, x1, y1),
            "page_width": float(page.rect.width),
            "page_height": float(page.rect.height),
            "extracted_text": "",
        })
    return regions
def extract_page_regions(pdf_path: Path):
    results = []
    with pymupdf.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf):
            page_number = page_index + 1
            page_width = float(page.rect.width)
            page_height = float(page.rect.height)
            page_regions = []
            try:
                layout = page.get_text("dict")
                for block in layout.get("blocks", []):
                    block_type = block.get("type")
                    bbox = _valid_bbox(block.get("bbox"), page.rect)
                    if bbox is None:
                        continue
                    if block_type == 0:
                        lines = []
                        for line in block.get("lines", []):
                            spans = line.get("spans", [])
                            line_text = "".join(
                                span.get("text", "") for span in spans
                            ).strip()
                            if line_text:
                                lines.append(line_text)
                        text = _clean_text(" ".join(lines))
                        if not text:
                            continue
                        region_type = "text_block"
                        source_type = "pdf_text_layer"
                    elif block_type == 1:
                        text = ""
                        region_type = "embedded_image"
                        source_type = "pdf_image_object"
                    else:
                        continue
                    page_regions.append({
                        "page_number": page_number,
                        "region_type": region_type,
                        "source_type": source_type,
                        "bbox": (
                            bbox.x0, bbox.y0, bbox.x1, bbox.y1
                        ),
                        "page_width": page_width,
                        "page_height": page_height,
                        "extracted_text": text,
                    })
            except Exception as exc:
                print(f"Page {page_number}: text/image extraction warning: {exc}")
            try:
                for region in _group_drawings(page):
                    region["page_number"] = page_number
                    page_regions.append(region)
            except Exception as exc:
                print(f"Page {page_number}: vector extraction warning: {exc}")
            results.extend(page_regions[:MAX_REGIONS_PER_PAGE])
    return results
