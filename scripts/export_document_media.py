"""从作品集 PDF 提取原始截图与图表，配置在 contents/document-media.json。"""
import argparse
import hashlib
import io
import json
import shutil
from pathlib import Path

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / 'contents/document-media.json').read_text())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / MANIFEST['source']['public_path'])
    args = parser.parse_args()
    source = args.source.resolve()
    with source.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest != MANIFEST['source']['sha256']:
        raise SystemExit('PDF 校验失败，请先同步最新文档的提取配置。')
    public = ROOT / MANIFEST['source']['public_path']
    public.parent.mkdir(parents=True, exist_ok=True)
    if source != public:
        shutil.copy2(source, public)
    document = fitz.open(source)
    for item in MANIFEST['items']:
        page = document[item['page'] - 1]
        if 'image_index' in item:
            info = page.get_image_info(xrefs=True)[item['image_index']]
            image = Image.open(io.BytesIO(document.extract_image(info['xref'])['image'])).convert('RGB')
        else:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), clip=fitz.Rect(item['clip']), colorspace=fitz.csRGB, alpha=False)
            image = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
        image.thumbnail((1800, 1800))
        folder = ROOT / f'static/assets/works/202608/{item["topic"]}'
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / f'{item["name"]}.webp', quality=88)
        print(f'{item["topic"]}/{item["name"]}: page {item["page"]}, {image.width}×{image.height}')


if __name__ == '__main__':
    main()
