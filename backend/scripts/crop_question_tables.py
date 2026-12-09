from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "storage" / "documents" / "4" / "visual_assets" / "5"
OUTPUT = ROOT / "scripts" / "table_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)
# region_id: (page_number, x0, y0, x1, y1)
REGIONS = {
    764: (7, 109.80, 103.80, 501.96, 185.88),
    765: (8, 185.28, 103.80, 426.72, 251.40),
    766: (10, 206.52, 136.44, 405.24, 345.60),
    767: (11, 210.84, 429.60, 409.56, 609.24),
}
SCALE = 1.5
PADDING = 15
print("EXTRACTING TABLE IMAGE REGIONS")
print("=" * 55)
for region_id, (page, x0, y0, x1, y1) in REGIONS.items():
    source = BASE / f"page_{page:04d}.png"
    if not source.exists():
        print(f"Region {region_id}: SOURCE NOT FOUND: {source}")
        continue
    with Image.open(source) as image:
        image = image.convert("RGB")
        left = max(0, int(x0 * SCALE) - PADDING)
        top = max(0, int(y0 * SCALE) - PADDING)
        right = min(image.width, int(x1 * SCALE) + PADDING)
        bottom = min(image.height, int(y1 * SCALE) + PADDING)
        crop = image.crop((left, top, right, bottom))
        # Enlarge for easier reading.
        crop = crop.resize(
            (crop.width * 2, crop.height * 2),
            Image.Resampling.LANCZOS
        )
        destination = OUTPUT / f"region_{region_id}_page_{page}.png"
        crop.save(destination)
        print(f"Region {region_id} | Page {page}")
        print(f"  Size: {crop.width} x {crop.height}")
        print(f"  Saved: {destination}")
print("\nCROPPING COMPLETE")
