"""仅重新提取既有 PDF 的作品图；不会生成或覆盖 AI 占位图。

来源：contents/projects.json → media[].source。需要 PyMuPDF 与 Pillow。
新增自己的图片或视频直接修改 media 路径，不需要运行本脚本。
"""
import io
import json
from pathlib import Path

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
projects = json.loads((ROOT / 'contents/projects.json').read_text())['projects']
manifest = {}
documents = {}
for project in projects:
    for item in project['media']:
        source = item.get('source')
        if not source or not source.get('pdf'):
            continue
        if source['pdf'] not in documents:
            documents[source['pdf']] = fitz.open(ROOT / source['pdf'])
        page = documents[source['pdf']][source['page'] - 1]
        info = next(image for image in page.get_image_info(xrefs=True) if image['xref'] == source['xref'])
        rectangle = fitz.Rect(info['bbox'])
        scale = min(info['width'], 1600) / rectangle.width
        pixmap = page.get_pixmap(matrix=fitz.Matrix(scale, scale), clip=rectangle, alpha=False)
        picture = Image.open(io.BytesIO(pixmap.tobytes('png'))).convert('RGB')
        path = ROOT / item['src']
        path.parent.mkdir(parents=True, exist_ok=True)
        picture.save(path, 'WEBP', quality=88, method=6)
        manifest[path.stem] = {'width': picture.width, 'height': picture.height, 'page': source['page'], 'xref': source['xref']}
        if Path(project['cover']).stem == path.stem + '-thumb':
            picture.thumbnail((800, 800))
            picture.save(ROOT / project['cover'], 'WEBP', quality=84, method=6)

# 原头像、顶部背景的网页副本；保留原文件，不做内容改绘。
for original, name, dimensions in [('photo.png', 'avatar.webp', (160, 160)), ('background.jpeg', 'background.webp', (2560, 2560))]:
    picture = Image.open(ROOT / 'static/assets/img' / original).convert('RGB')
    picture.thumbnail(dimensions)
    picture.save(ROOT / 'static/assets/img' / name, 'WEBP', quality=88, method=6)
(ROOT / 'contents/media.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
print(f'Exported {len(manifest)} original work images. AI placeholders were left unchanged.')
