from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "storage" / "documents" / "4" / "visual_assets" / "5"
OUTPUT = ROOT / "scripts" / "diagram_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)
# region_id: (page, x0, y0, x1, y1)
REGIONS = {
    504: (2, 292.5, 225.5, 492.7, 326.5),
    529: (3, 226.9, 82.0, 468.8, 203.2),
    584: (5, 300.1, 403.9, 465.0, 573.6),
    619: (6, 261.1, 584.3, 492.3, 715.8),
    640: (7, 179.6, 456.9, 401.1, 580.3),
    669: (8, 140.2, 465.0, 471.5, 720.3),
    691: (9, 241.1, 505.6, 353.0, 649.4),
    763: (11, 168.3, 149.0, 433.6, 301.9),
}
SCALE = 1.5
PADDING = 20
print("REMAINING DIAGRAM CROPS")
print("=" * 60)
for region_id, (page, x0, y0, x1, y1) in REGIONS.items():
    source = BASE / f"page_{page:04d}.png"
    if not source.exists():
        print(f"Region {region_id}: SOURCE NOT FOUND")
        continue
    with Image.open(source) as image:
        image = image.convert("RGB")
        left = max(0, int(x0 * SCALE) - PADDING)
        top = max(0, int(y0 * SCALE) - PADDING)
        right = min(image.width, int(x1 * SCALE) + PADDING)
        bottom = min(image.height, int(y1 * SCALE) + PADDING)
        crop = image.crop((left, top, right, bottom))
        crop = crop.resize(
            (crop.width * 2, crop.height * 2),
            Image.Resampling.LANCZOS
        )
        destination = OUTPUT / f"region_{region_id}_page_{page}.png"
        crop.save(destination)
        print(f"Region {region_id} | Page {page} | Saved: {destination.name}")
print("\nCOMPLETE")
