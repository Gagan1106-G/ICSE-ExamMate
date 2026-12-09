from pathlib import Path
from PIL import Image
source = Path(r"storage/documents/4/visual_assets/5/page_0010.png")
output_dir = Path("scripts/page_context_previews")
output_dir.mkdir(parents=True, exist_ok=True)
if not source.exists():
    raise FileNotFoundError(f"Page image not found: {source.resolve()}")
img = Image.open(source).convert("RGB")
print("Original size:", img.size)
preview = img.resize((img.width * 2, img.height * 2))
output = output_dir / "page_0010_zoom.png"
preview.save(output)
print("Preview created:", output.resolve())
