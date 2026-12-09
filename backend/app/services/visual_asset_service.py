from pathlib import Path
import shutil
import fitz
from PIL import Image
MAX_RENDER_DIMENSION = 5000
PDF_RENDER_SCALE = 1.5
def _image_dimensions(path: Path):
    try:
        with Image.open(path) as image:
            return image.width, image.height
    except Exception:
        return None, None
def generate_visual_assets(
    source_path: Path,
    file_type: str,
    student_dir: Path,
    document_id: int
):
    """
    Create page-level visual assets.
    PDFs: render each page as PNG, retaining diagrams, graphs and layout.
    Images: preserve the uploaded image as the page visual.
    Other formats: return no visual assets in this first implementation.
    """
    source_path = Path(source_path)
    student_dir = Path(student_dir)
    output_dir = student_dir / "visual_assets" / str(document_id)
    output_dir.mkdir(parents=True, exist_ok=True)
    assets = []
    file_type = file_type.lower().lstrip(".")
    if file_type == "pdf":
        with fitz.open(source_path) as pdf:
            for index, page in enumerate(pdf):
                page_number = index + 1
                output_path = output_dir / f"page_{page_number:04d}.png"
                try:
                    pixmap = page.get_pixmap(
                        matrix=fitz.Matrix(PDF_RENDER_SCALE, PDF_RENDER_SCALE),
                        alpha=False
                    )
                    if max(pixmap.width, pixmap.height) > MAX_RENDER_DIMENSION:
                        scale = MAX_RENDER_DIMENSION / max(
                            pixmap.width, pixmap.height
                        )
                        pixmap = page.get_pixmap(
                            matrix=fitz.Matrix(
                                PDF_RENDER_SCALE * scale,
                                PDF_RENDER_SCALE * scale
                            ),
                            alpha=False
                        )
                    pixmap.save(str(output_path))
                    assets.append({
                        "page_number": page_number,
                        "asset_type": "rendered_page",
                        "file_path": str(output_path),
                        "mime_type": "image/png",
                        "width": pixmap.width,
                        "height": pixmap.height
                    })
                except Exception as exc:
                    print(
                        f"Visual rendering skipped for page {page_number}: {exc}"
                    )
    elif file_type in {"png", "jpg", "jpeg"}:
        extension = "jpg" if file_type in {"jpg", "jpeg"} else "png"
        output_path = output_dir / f"page_0001.{extension}"
        try:
            shutil.copy2(source_path, output_path)
            width, height = _image_dimensions(output_path)
            assets.append({
                "page_number": 1,
                "asset_type": "original_page_image",
                "file_path": str(output_path),
                "mime_type": "image/jpeg" if extension == "jpg" else "image/png",
                "width": width,
                "height": height
            })
        except Exception as exc:
            print(f"Visual image preservation skipped: {exc}")
    return assets
