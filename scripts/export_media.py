"""Extract only the author's displayed work from portfolio.pdf; no reference images.

Optional regeneration: python scripts/export_media.py (requires PyMuPDF and Pillow).
Render the image rectangle to preserve PDF soft masks and original colors.
"""
import io
import json
from pathlib import Path

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
projects = json.loads((ROOT / "contents/projects.json").read_text())
document = fitz.open(ROOT / "static/assets/portfolio.pdf")
destination = ROOT / "static/assets/works"
destination.mkdir(exist_ok=True)
manifest = {}
for project in projects:
    for source in project["images"]:
        page = document[source["page"] - 1]
        info = next(item for item in page.get_image_info(xrefs=True) if item["xref"] == source["xref"])
        rectangle = fitz.Rect(info["bbox"])
        scale = min(info["width"], 1600) / rectangle.width
        pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=rectangle, alpha=False)
        picture = Image.open(io.BytesIO(pixmap.tobytes("png"))).convert("RGB")
        picture.save(destination / f'{source["name"]}.webp', "WEBP", quality=88, method=6)
        manifest[source["name"]] = {"width": picture.width, "height": picture.height, "page": source["page"], "xref": source["xref"]}
        if source is project["images"][0]:
            picture.thumbnail((800, 800))
            picture.save(destination / f'{source["name"]}-thumb.webp', "WEBP", quality=84, method=6)
(ROOT / "contents/media.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
for original, name, dimensions in [
    ('photo.png', 'avatar.webp', (160, 160)),
    ('background.jpeg', 'background.webp', (2560, 2560)),
]:
    picture = Image.open(ROOT / 'static/assets/img' / original).convert('RGB')
    picture.thumbnail(dimensions)
    picture.save(ROOT / 'static/assets/img' / name, 'WEBP', quality=88, method=6)
print(f"Exported {len(manifest)} original work images and {len(projects)} thumbnails.")
