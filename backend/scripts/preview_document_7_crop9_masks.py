from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math
ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "storage" / "documents" / "4"
    / "visual_assets" / "7" / "page_0012.png"
)
OUTPUT = ROOT / "scripts" / "document_7_crop9_mask_previews"
OUTPUT.mkdir(parents=True, exist_ok=True)
# Original source region, in PDF points.
X0, Y0, X1, Y1 = (
    283.1499938964844,
    199.39898681640625,
    444.0989990234375,
    352.5469970703125,
)
SCALE = 1.5
# Original crop convention: L/T/R/B padding.
LEFT, TOP, RIGHT, BOTTOM = 10, 5, 10, 10
# Candidate triangular white corner masks in crop pixels.
MASKS = [
    ("M1", 145, 58),
    ("M2", 165, 68),
    ("M3", 180, 78),
]
with Image.open(SOURCE) as opened:
    page = opened.convert("RGB")
left = max(0, math.floor((X0 - LEFT) * SCALE))
top = max(0, math.floor((Y0 - TOP) * SCALE))
right = min(page.width, math.ceil((X1 + RIGHT) * SCALE))
bottom = min(page.height, math.ceil((Y1 + BOTTOM) * SCALE))
base_crop = page.crop((left, top, right, bottom))
print("\nCROP 9 CUSTOM MASK PREVIEWS")
print("=" * 60)
print("Base crop:", base_crop.size)
print("Source page:", page.size)
candidates = []
for name, mask_width, mask_height in MASKS:
    crop = base_crop.copy()
    draw = ImageDraw.Draw(crop)
    # Mask only the upper-left corner of this derived crop.
    draw.polygon(
        [
            (0, 0),
            (mask_width, 0),
            (0, mask_height),
        ],
        fill=(255, 255, 255),
    )
    path = OUTPUT / f"crop9_{name}.png"
    crop.save(path)
    candidates.append((name, crop))
    print(f"{name}: {crop.size} | {path.name}")
# Build a comparison sheet.
font_path = Path(r"C:\Windows\Fonts\arial.ttf")
font_bold = Path(r"C:\Windows\Fonts\arialbd.ttf")
font = (
    ImageFont.truetype(str(font_path), 19)
    if font_path.exists()
    else ImageFont.load_default()
)
bold = (
    ImageFont.truetype(str(font_bold), 24)
    if font_bold.exists()
    else ImageFont.load_default()
)
sheet = Image.new(
    "RGB",
    (1150, 3 * 360 + 70),
    (242, 244, 247),
)
draw = ImageDraw.Draw(sheet)
draw.text(
    (20, 15),
    "Crop #9 — Custom Corner Mask Review",
    font=bold,
    fill=(30, 35, 45),
)
for index, (name, crop) in enumerate(candidates):
    y = 70 + index * 360
    draw.rectangle(
        (10, y, 1140, y + 345),
        fill=(255, 255, 255),
        outline=(205, 210, 220),
        width=2,
    )
    draw.text(
        (25, y + 15),
        name,
        font=bold,
        fill=(30, 90, 155),
    )
    draw.text(
        (25, y + 50),
        "Upper-left white triangular mask",
        font=font,
        fill=(80, 85, 95),
    )
    preview = crop.copy()
    preview.thumbnail((1050, 260), Image.Resampling.LANCZOS)
    x = 25 + (1050 - preview.width) // 2
    py = y + 78 + (260 - preview.height) // 2
    sheet.paste(preview, (x, py))
sheet_path = OUTPUT / "crop9_mask_comparison.png"
sheet.save(sheet_path)
print("\nComparison sheet:", sheet_path)
print("Preview generation complete. No database changes.")
